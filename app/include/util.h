/* Small string and file helpers shared by the host-tested modules. */
#ifndef TUTTI_UTIL_H
#define TUTTI_UTIL_H

#include <stddef.h>

/* Copies src into dst (capacity n >= 1), always NUL-terminated. If src does
 * not fit, it is cut at a UTF-8 character boundary so no partial multibyte
 * sequence remains. src == NULL yields "". Returns 1 if truncated. */
int str_copy(char *dst, size_t n, const char *src);

/* 1 if s is non-empty and ends with suffix. */
int str_ends_with(const char *s, const char *suffix);

/* Parses a positive decimal int (no sign, no spaces, <= max). -1 on error. */
int parse_pos_int(const char *s, size_t len, int max);

/* Creates dir and all missing parents (mode 0755). 0 on success. */
int mkdirs(const char *dir);

/* Writes len bytes to path atomically: path.tmp, fsync, rename. 0 on success. */
int write_file_atomic(const char *path, const char *data, size_t len);

/* Reads a whole file (max max_len bytes) into a malloc'ed NUL-terminated
 * buffer. NULL on error or if larger than max_len. */
char *read_file(const char *path, size_t max_len, size_t *len_out);

/* 1 if v is a plain version "x.y.z" (each part 1-4 digits). */
int version_valid(const char *v);

/* 1 if offered is a valid version newer than own (both x.y.z). */
int version_newer(const char *own, const char *offered);

#endif
