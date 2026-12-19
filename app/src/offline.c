#include "offline.h"

#include <stdio.h>
#include <string.h>

#include "catalog.h"

int assigned_format(const DeviceInfo *info, char *out, size_t n) {
    size_t used = 0;
    int i;
    if (n == 0) return -1;
    out[0] = '\0';
    for (i = 0; i < info->n_instruments; i++) {
        int w = snprintf(out + used, n - used, "%s\n", info->instruments[i]);
        if (w < 0 || (size_t)w >= n - used) { out[0] = '\0'; return -1; }
        used += (size_t)w;
    }
    return 0;
}

int assigned_parse(const char *text, DeviceInfo *info) {
    memset(info, 0, sizeof *info);
    if (!text) return -1;
    while (*text) {
        char id[CATALOG_ID_MAX];
        size_t len = strcspn(text, "\r\n");
        if (len > 0 && len < sizeof id && info->n_instruments < DEVICE_MAX_INSTRUMENTS) {
            memcpy(id, text, len);
            id[len] = '\0';
            if (catalog_find(id) >= 0)
                memcpy(info->instruments[info->n_instruments++], id, len + 1);
        }
        text += len;
        while (*text == '\r' || *text == '\n') text++;
    }
    return 0;
}

int offline_choices(const DeviceInfo *cached, int (*has_notes)(const char *id, void *ctx), void *ctx,
                    DeviceInfo *out) {
    int i;
    memset(out, 0, sizeof *out);
    for (i = 0; i < cached->n_instruments; i++)
        if (has_notes(cached->instruments[i], ctx))
            memcpy(out->instruments[out->n_instruments++], cached->instruments[i], CATALOG_ID_MAX);
    return out->n_instruments;
}
