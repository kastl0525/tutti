/* Small SHA-256 (FIPS 180-4). Pure, host-tested. */
#ifndef TUTTI_SHA256_H
#define TUTTI_SHA256_H

#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint32_t h[8];
    uint64_t len;       /* total bytes */
    unsigned char buf[64];
    size_t n;           /* bytes in buf */
} Sha256;

void sha256_init(Sha256 *c);
void sha256_update(Sha256 *c, const void *data, size_t len);
void sha256_final(Sha256 *c, unsigned char out[32]);

void sha256_to_hex(const unsigned char d[32], char out[65]);
void sha256_hex(const void *data, size_t len, char out[65]);
/* Lower-case hex digest of a file. 0 on success, -1 if unreadable. */
int sha256_file_hex(const char *path, char out[65]);

#endif
