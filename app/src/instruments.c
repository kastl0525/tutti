#include "instruments.h"

#include <string.h>

#include "catalog.h"

int instrument_id_valid(const char *id) {
    size_t i, n;
    if (!id || !id[0]) return 0;
    if (catalog_find(id) >= 0) return 1;
    n = strlen(CUSTOM_PREFIX);
    if (strncmp(id, CUSTOM_PREFIX, n) != 0) return 0;
    for (i = n; id[i]; i++)
        if (id[i] < '0' || id[i] > '9') return 0;
    return i > n && i - n <= 9;
}

const char *instrument_label(const DeviceInfo *info, const char *id, const char *saved) {
    int i, idx = id ? catalog_find(id) : -1;
    if (idx >= 0) return catalog_instruments(NULL)[idx].short_label;
    if (info && id)
        for (i = 0; i < info->n_instruments; i++)
            if (strcmp(info->instruments[i], id) == 0 && info->labels[i][0]) return info->labels[i];
    if (saved && saved[0]) return saved;
    return id ? id : "";
}

void instrument_clean_label(const char *in, char *out, size_t n) {
    size_t len = 0, start = 0, end;
    if (n == 0) return;
    out[0] = '\0';
    if (!in) return;
    while (in[start] == ' ' || in[start] == '\t' || in[start] == '\n' || in[start] == '\r') start++;
    for (end = start; in[end] && len + 1 < n; end++) {
        unsigned char c = (unsigned char)in[end];
        out[len++] = c < 0x20 || c == 0x7f ? ' ' : (char)c;
    }
    out[len] = '\0';
    if (in[end] && len > 0) {
        /* cut: drop the last character if only part of its UTF-8 bytes fit */
        size_t j = len - 1, need;
        unsigned char lead;
        while (j > 0 && ((unsigned char)out[j] & 0xC0) == 0x80) j--;
        lead = (unsigned char)out[j];
        need = lead < 0x80 ? 1 : (lead & 0xE0) == 0xC0 ? 2 : (lead & 0xF0) == 0xE0 ? 3 : (lead & 0xF8) == 0xF0 ? 4 : 1;
        if (len - j < need) {
            out[j] = '\0';
            len = j;
        }
    }
    while (len > 0 && out[len - 1] == ' ') out[--len] = '\0';
}

int instrument_custom(const DeviceInfo *info, int *idx_out) {
    int i, n = 0;
    for (i = 0; i < info->n_instruments; i++)
        if (catalog_find(info->instruments[i]) < 0) idx_out[n++] = i;
    return n;
}
