/* The Tutti logo as a run-length encoded 8-bit grey bitmap (white background).
 * Pure data and decoding, host-tested; drawing lives in ui.c. */
#ifndef TUTTI_LOGO_H
#define TUTTI_LOGO_H

#include <stddef.h>

/* Must match tools/gen_logo_c.py (checked at compile time in logo.c). */
#define LOGO_W 420
#define LOGO_H 210

extern const unsigned char logo_rle[];
extern const size_t logo_rle_len;

/* Expands (run, grey) pairs into out. Returns the number of pixels written,
 * or -1 for malformed input or if out is too small. */
int logo_decode(const unsigned char *rle, size_t n, unsigned char *out, size_t out_size);

#endif
