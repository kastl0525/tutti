#include "catalog.h"

#include <string.h>

#include "catalog_data.inc"

const Register *catalog_registers(int *n) {
    if (n) *n = CATALOG_N_REGISTERS;
    return k_registers;
}

const Instrument *catalog_instruments(int *n) {
    if (n) *n = CATALOG_N_INSTRUMENTS;
    return k_instruments;
}

int catalog_find(const char *id) {
    int i;
    if (!id) return -1;
    for (i = 0; i < CATALOG_N_INSTRUMENTS; i++)
        if (strcmp(k_instruments[i].id, id) == 0) return i;
    return -1;
}

const char *catalog_id_for(int reg, int stimme) {
    int i;
    for (i = 0; i < CATALOG_N_INSTRUMENTS; i++)
        if (k_instruments[i].reg == reg && k_instruments[i].stimme == stimme)
            return k_instruments[i].id;
    return NULL;
}

static int is_assigned(const char *id, const char assigned[][CATALOG_ID_MAX], int n) {
    int k;
    for (k = 0; k < n; k++)
        if (strncmp(assigned[k], id, CATALOG_ID_MAX) == 0) return 1;
    return 0;
}

int catalog_stimmen(int reg, const char assigned[][CATALOG_ID_MAX], int n, int *out) {
    int i, count = 0;
    if (reg < 0 || reg >= CATALOG_N_REGISTERS || !assigned) return 0;
    for (i = 0; i < CATALOG_N_INSTRUMENTS; i++)
        if (k_instruments[i].reg == reg && is_assigned(k_instruments[i].id, assigned, n))
            out[count++] = k_instruments[i].stimme;
    return count;
}

int catalog_filter(const char assigned[][CATALOG_ID_MAX], int n, int *reg_idx_out) {
    int r, count = 0, tmp[CATALOG_MAX_STIMMEN];
    if (!assigned) return 0;
    for (r = 0; r < CATALOG_N_REGISTERS; r++)
        if (catalog_stimmen(r, assigned, n, tmp) > 0) reg_idx_out[count++] = r;
    return count;
}
