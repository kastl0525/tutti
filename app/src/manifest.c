#include "manifest.h"
#include "catalog.h"
#include "instruments.h"
#include "config.h"
#include "util.h"

#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "cJSON.h"

/* Positive integer that fits an int, else -1. */
static int json_id(const cJSON *obj) {
    const cJSON *v = cJSON_GetObjectItemCaseSensitive(obj, "id");
    double d;
    if (!cJSON_IsNumber(v)) return -1;
    d = v->valuedouble;
    if (d < 1 || d > INT_MAX || d != (double)(int)d) return -1;
    return (int)d;
}

static const char *json_str(const cJSON *obj, const char *key) {
    const cJSON *v = cJSON_GetObjectItemCaseSensitive(obj, key);
    return cJSON_IsString(v) ? v->valuestring : NULL;
}

/* 64 hex digits -> lower case into out[65]. 0 on success. */
static int norm_hash(const char *h, char out[65]) {
    int i;
    if (!h || strlen(h) != 64) return -1;
    for (i = 0; i < 64; i++) {
        char c = h[i];
        if (c >= 'A' && c <= 'F') c = (char)(c - 'A' + 'a');
        if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return -1;
        out[i] = c;
    }
    out[64] = '\0';
    return 0;
}

static void parse_pages(const cJSON *arr, March *mr, Manifest *m) {
    const cJSON *p;
    cJSON_ArrayForEach(p, arr) {
        int id = cJSON_IsObject(p) ? json_id(p) : -1;
        char hash[65];
        if (mr->n_pages >= MAX_PAGES) { m->dropped++; continue; }  /* before any write */
        if (id < 0 || norm_hash(json_str(p, "hash"), hash) != 0) {
            m->dropped++;
            continue;
        }
        memcpy(mr->hashes[mr->n_pages], hash, sizeof hash);
        mr->page_ids[mr->n_pages++] = id;
    }
}

static void parse_marches(const cJSON *arr, Book *b, Manifest *m) {
    const cJSON *j;
    cJSON_ArrayForEach(j, arr) {
        March *mr;
        int id = cJSON_IsObject(j) ? json_id(j) : -1;
        if (id < 0) { m->dropped++; continue; }
        if (b->n_marches >= MAX_MARCHES) { m->dropped++; continue; }
        mr = &b->marches[b->n_marches++];
        memset(mr, 0, sizeof *mr);
        mr->id = id;
        str_copy(mr->name, sizeof mr->name, json_str(j, "name"));
        str_copy(mr->label, sizeof mr->label, json_str(j, "label"));
        parse_pages(cJSON_GetObjectItemCaseSensitive(j, "pages"), mr, m);
    }
}

int manifest_parse(const char *json, Manifest *m) {
    cJSON *root;
    const cJSON *books, *jb;

    m->n_books = 0;
    m->dropped = 0;
    m->generated_at[0] = '\0';
    if (!json) return -1;
    root = cJSON_Parse(json);
    if (!cJSON_IsObject(root)) { cJSON_Delete(root); return -1; }
    books = cJSON_GetObjectItemCaseSensitive(root, "books");
    if (!cJSON_IsArray(books)) { cJSON_Delete(root); return -1; }

    str_copy(m->generated_at, sizeof m->generated_at, json_str(root, "generated_at"));
    cJSON_ArrayForEach(jb, books) {
        Book *b;
        int id = cJSON_IsObject(jb) ? json_id(jb) : -1;
        if (id < 0) { m->dropped++; continue; }
        if (m->n_books >= MAX_BOOKS) { m->dropped++; continue; }
        b = &m->books[m->n_books++];
        b->id = id;
        b->n_marches = 0;
        str_copy(b->name, sizeof b->name, json_str(jb, "name"));
        parse_marches(cJSON_GetObjectItemCaseSensitive(jb, "marches"), b, m);
    }
    cJSON_Delete(root);
    return 0;
}

int manifest_load(const char *path, Manifest *m) {
    char *json = read_file(path, MANIFEST_MAX_BYTES, NULL);
    int r = manifest_parse(json, m);
    free(json);
    return r;
}

int manifest_page_count(const Manifest *m) {
    int b, j, n = 0;
    for (b = 0; b < m->n_books; b++)
        for (j = 0; j < m->books[b].n_marches; j++) n += m->books[b].marches[j].n_pages;
    return n;
}

static int fmt_path(char *out, size_t n, int ok, const char *fmt, const char *a, const char *b) {
    int r;
    if (n > 0) out[0] = '\0';
    if (!ok || n == 0) return -1;
    r = snprintf(out, n, fmt, a, b);
    if (r < 0 || (size_t)r >= n) { out[0] = '\0'; return -1; }
    return 0;
}

int instrument_dir(const char *base, const char *instr, char *out, size_t n) {
    return fmt_path(out, n, instrument_id_valid(instr), "%s/%s", base, instr);
}

int pages_dir(const char *base, const char *instr, char *out, size_t n) {
    return fmt_path(out, n, instrument_id_valid(instr), "%s/%s/pages", base, instr);
}

int manifest_path(const char *base, const char *instr, char *out, size_t n) {
    return fmt_path(out, n, instrument_id_valid(instr), "%s/%s/manifest.json", base, instr);
}

int page_path_in(const char *dir, int page_id, char *out, size_t n) {
    char id[16];
    snprintf(id, sizeof id, "%d", page_id);
    return fmt_path(out, n, page_id > 0, "%s/%s.png", dir, id);
}

int page_path(const char *instr, int page_id, char *out, size_t n) {
    char dir[96];
    if (pages_dir(TUTTI_DIR, instr, dir, sizeof dir) != 0) { if (n) out[0] = '\0'; return -1; }
    return page_path_in(dir, page_id, out, n);
}
