/* Shared helpers for host tests (header-only). */
#ifndef TUTTI_TEST_HELPERS_H
#define TUTTI_TEST_HELPERS_H

#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "sha256.h"

static inline void th_write(const char *path, const char *data) {
    FILE *f = fopen(path, "wb");
    if (!f) { perror(path); abort(); }
    fputs(data, f);
    fclose(f);
}

static inline int th_exists(const char *path) { return access(path, F_OK) == 0; }

static inline void th_path(char *out, size_t n, const char *dir, const char *name) {
    snprintf(out, n, "%s/%s", dir, name);
}

/* Recursively removes a test directory (only plain files and dirs). */
static inline void th_rmtree(const char *dir) {
    DIR *d = opendir(dir);
    struct dirent *e;
    char p[512];
    struct stat st;
    if (!d) return;
    while ((e = readdir(d))) {
        if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, "..")) continue;
        if (snprintf(p, sizeof p, "%s/%s", dir, e->d_name) >= (int)sizeof p) continue;
        if (stat(p, &st) == 0 && S_ISDIR(st.st_mode)) th_rmtree(p);
        else remove(p);
    }
    closedir(d);
    rmdir(dir);
}

/* Hex SHA-256 of a string. */
static inline void th_hash(const char *s, char out[65]) { sha256_hex(s, strlen(s), out); }

#endif
