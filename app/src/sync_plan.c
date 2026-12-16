#include "sync_plan.h"
#include "sha256.h"
#include "util.h"

#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const char *manifest_hash_of(const Manifest *m, int page_id) {
    int b, j, p;
    for (b = 0; b < m->n_books; b++)
        for (j = 0; j < m->books[b].n_marches; j++) {
            const March *mr = &m->books[b].marches[j];
            for (p = 0; p < mr->n_pages; p++)
                if (mr->page_ids[p] == page_id) return mr->hashes[p];
        }
    return NULL;
}

static int contains(const int *a, int n, int v) {
    int i;
    for (i = 0; i < n; i++) if (a[i] == v) return 1;
    return 0;
}

/* "<id>.png" with canonical decimal id (no leading zero) -> id, else -1. */
static int page_id_of(const char *name) {
    size_t len = strlen(name);
    if (len < 5 || strcmp(name + len - 4, ".png") != 0 || name[0] == '0') return -1;
    return parse_pos_int(name, len - 4, 0x7fffffff);
}

int sync_plan_build(const Manifest *remote, const char *dir, SyncPlan *plan) {
    int total = manifest_page_count(remote), b, j, p, cap_remove = 16;
    DIR *d;
    struct dirent *e;
    char path[512], hash[65];

    memset(plan, 0, sizeof *plan);
    plan->download = malloc(sizeof(int) * (size_t)(total > 0 ? total : 1));
    plan->remove = malloc(sizeof(int) * (size_t)cap_remove);
    if (!plan->download || !plan->remove) { sync_plan_free(plan); return -1; }

    /* Clean up aborted downloads, collect page files that are not listed. */
    d = opendir(dir);
    while (d && (e = readdir(d)) != NULL) {
        int id;
        if (str_ends_with(e->d_name, ".part")) {
            if (snprintf(path, sizeof path, "%s/%s", dir, e->d_name) < (int)sizeof path) remove(path);
            continue;
        }
        id = page_id_of(e->d_name);
        if (id < 0 || manifest_hash_of(remote, id)) continue;
        if (plan->n_remove == cap_remove) {
            int *nr = realloc(plan->remove, sizeof(int) * (size_t)(cap_remove *= 2));
            if (!nr) { closedir(d); sync_plan_free(plan); return -1; }
            plan->remove = nr;
        }
        plan->remove[plan->n_remove++] = id;
    }
    if (d) closedir(d);

    for (b = 0; b < remote->n_books; b++)
        for (j = 0; j < remote->books[b].n_marches; j++) {
            const March *mr = &remote->books[b].marches[j];
            for (p = 0; p < mr->n_pages; p++) {
                int id = mr->page_ids[p];
                if (contains(plan->download, plan->n_download, id)) continue;
                if (page_path_in(dir, id, path, sizeof path) == 0 &&
                    sha256_file_hex(path, hash) == 0 && strcmp(hash, mr->hashes[p]) == 0) {
                    /* count each id once even if listed twice */
                    plan->n_unchanged++;
                    continue;
                }
                plan->download[plan->n_download++] = id;
            }
        }
    return 0;
}

void sync_plan_free(SyncPlan *plan) {
    free(plan->download);
    free(plan->remove);
    memset(plan, 0, sizeof *plan);
}
