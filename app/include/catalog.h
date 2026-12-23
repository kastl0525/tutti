/* Instrument catalog, generated from shared/instruments.json into
 * src/catalog_data.inc by tools/gen_catalog_c.py. Pure, host-tested. */
#ifndef TUTTI_CATALOG_H
#define TUTTI_CATALOG_H

#include <stddef.h>

#define CATALOG_MAX_STIMMEN 8
#define CATALOG_ID_MAX 64   /* bytes incl. NUL for an instrument id */

typedef struct {
    const char *name;                          /* as in the id, e.g. "Floete" */
    const char *label;                         /* UTF-8, for display, e.g. "Flöte" */
    const char *stimmen[CATALOG_MAX_STIMMEN];  /* e.g. "1", "Grosse_Trommel" */
    int n_stimmen;
} Register;

typedef struct {
    const char *id;           /* "<Register>_<Stimme>", e.g. "Horn_1" */
    int reg, stimme;          /* indices into catalog_registers() */
    const char *short_label;  /* UTF-8 display label, e.g. "Flöte 1" */
} Instrument;

const Register *catalog_registers(int *n);
const Instrument *catalog_instruments(int *n);

/* Index into catalog_instruments() or -1 if id is not a catalog id. */
int catalog_find(const char *id);

/* Instrument id for register/stimme indices, NULL if out of range. */
const char *catalog_id_for(int reg, int stimme);

/* Registers (catalog order) with at least one assigned instrument; writes
 * register indices to reg_idx_out (room for 10) and returns the count.
 * Unknown ids in assigned are ignored. */
int catalog_filter(const char assigned[][CATALOG_ID_MAX], int n, int *reg_idx_out);

/* Assigned stimme indices of register reg (catalog order) into out (room
 * for CATALOG_MAX_STIMMEN); returns the count. */
int catalog_stimmen(int reg, const char assigned[][CATALOG_ID_MAX], int n, int *out);

#endif
