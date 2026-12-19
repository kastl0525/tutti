#include "logo.h"

#include "logo_data.inc"

typedef char logo_w_matches[(LOGO_DATA_W == LOGO_W) ? 1 : -1];
typedef char logo_h_matches[(LOGO_DATA_H == LOGO_H) ? 1 : -1];

const size_t logo_rle_len = sizeof logo_rle;

int logo_decode(const unsigned char *rle, size_t n, unsigned char *out, size_t out_size) {
    size_t i, pos = 0;
    if (n % 2) return -1;
    for (i = 0; i < n; i += 2) {
        size_t run = rle[i], k;
        if (run == 0 || run > out_size - pos) return -1;
        for (k = 0; k < run; k++) out[pos++] = rle[i + 1];
    }
    return (int)pos;
}
