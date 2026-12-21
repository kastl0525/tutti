#include "util.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

int str_copy(char *dst, size_t n, const char *src) {
    size_t len;
    if (n == 0) return 1;
    if (!src) { dst[0] = '\0'; return 0; }
    len = strlen(src);
    if (len < n) {
        memcpy(dst, src, len + 1);
        return 0;
    }
    len = n - 1;
    /* Step back over UTF-8 continuation bytes (10xxxxxx) so the cut does not
     * land inside a character; then drop the lead byte of that character. */
    while (len > 0 && ((unsigned char)src[len] & 0xC0) == 0x80) len--;
    memcpy(dst, src, len);
    dst[len] = '\0';
    return 1;
}

int str_ends_with(const char *s, const char *suffix) {
    size_t a = strlen(s), b = strlen(suffix);
    return a > b && memcmp(s + a - b, suffix, b) == 0;
}

int parse_pos_int(const char *s, size_t len, int max) {
    long v = 0;
    size_t i;
    if (len == 0 || len > 10) return -1;
    for (i = 0; i < len; i++) {
        if (s[i] < '0' || s[i] > '9') return -1;
        v = v * 10 + (s[i] - '0');
        if (v > max) return -1;
    }
    return v >= 1 ? (int)v : -1;
}

int mkdirs(const char *dir) {
    char tmp[512];
    size_t i;
    struct stat st;
    if (str_copy(tmp, sizeof tmp, dir)) return -1;
    for (i = 1; tmp[i]; i++) {
        if (tmp[i] == '/') {
            tmp[i] = '\0';
            if (mkdir(tmp, 0755) != 0 && errno != EEXIST) return -1;
            tmp[i] = '/';
        }
    }
    if (mkdir(tmp, 0755) != 0 && errno != EEXIST) return -1;
    return (stat(tmp, &st) == 0 && S_ISDIR(st.st_mode)) ? 0 : -1;
}

int write_file_atomic(const char *path, const char *data, size_t len) {
    char tmp[600];
    FILE *f;
    int ok;
    if (snprintf(tmp, sizeof tmp, "%s.tmp", path) >= (int)sizeof tmp) return -1;
    f = fopen(tmp, "wb");
    if (!f) return -1;
    ok = fwrite(data, 1, len, f) == len;
    ok = (fflush(f) == 0) && ok;
    ok = (fsync(fileno(f)) == 0) && ok;
    ok = (fclose(f) == 0) && ok;
    if (!ok || rename(tmp, path) != 0) {
        remove(tmp);
        return -1;
    }
    return 0;
}

char *read_file(const char *path, size_t max_len, size_t *len_out) {
    FILE *f = fopen(path, "rb");
    char *buf = NULL;
    size_t cap = 0, len = 0, got;
    if (!f) return NULL;
    for (;;) {
        if (len + 4096 + 1 > cap) {
            size_t ncap = cap ? cap * 2 : 8192;
            char *nb;
            if (ncap > max_len + 4096 + 1) ncap = max_len + 4096 + 1;
            nb = realloc(buf, ncap);
            if (!nb) { free(buf); fclose(f); return NULL; }
            buf = nb;
            cap = ncap;
        }
        got = fread(buf + len, 1, cap - len - 1, f);
        len += got;
        if (len > max_len) { free(buf); fclose(f); return NULL; }
        if (got == 0) break;
    }
    if (ferror(f)) { free(buf); fclose(f); return NULL; }
    fclose(f);
    buf[len] = '\0';
    if (len_out) *len_out = len;
    return buf;
}

static int version_parts(const char *v, int out[3]) {
    int i, n;
    if (!v) return -1;
    for (i = 0; i < 3; i++) {
        out[i] = 0;
        for (n = 0; *v >= '0' && *v <= '9'; v++, n++) {
            if (n >= 4) return -1;
            out[i] = out[i] * 10 + (*v - '0');
        }
        if (n == 0) return -1;
        if (i < 2) {
            if (*v != '.') return -1;
            v++;
        }
    }
    return *v == '\0' ? 0 : -1;
}

int version_valid(const char *v) {
    int p[3];
    return version_parts(v, p) == 0;
}

int version_newer(const char *own, const char *offered) {
    int a[3], b[3], i;
    if (version_parts(own, a) != 0 || version_parts(offered, b) != 0) return 0;
    for (i = 0; i < 3; i++)
        if (a[i] != b[i]) return b[i] > a[i];
    return 0;
}
