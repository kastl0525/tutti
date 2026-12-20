#include "offline.h"

#include <stdio.h>
#include <string.h>

#include "catalog.h"
#include "instruments.h"

int assigned_format(const DeviceInfo *info, char *out, size_t n) {
    size_t used = 0;
    int i;
    if (n == 0) return -1;
    out[0] = '\0';
    for (i = 0; i < info->n_instruments; i++) {
        /* own parts keep their name for offline display: "id<TAB>name" */
        int w = info->labels[i][0] && catalog_find(info->instruments[i]) < 0
                    ? snprintf(out + used, n - used, "%s\t%s\n", info->instruments[i], info->labels[i])
                    : snprintf(out + used, n - used, "%s\n", info->instruments[i]);
        if (w < 0 || (size_t)w >= n - used) { out[0] = '\0'; return -1; }
        used += (size_t)w;
    }
    return 0;
}

int assigned_parse(const char *text, DeviceInfo *info) {
    memset(info, 0, sizeof *info);
    if (!text) return -1;
    while (*text) {
        char id[CATALOG_ID_MAX], label[INSTR_LABEL_MAX * 2];
        size_t len = strcspn(text, "\r\n"), idlen = strcspn(text, "\t\r\n");
        if (idlen > 0 && idlen < sizeof id && info->n_instruments < DEVICE_MAX_INSTRUMENTS) {
            memcpy(id, text, idlen);
            id[idlen] = '\0';
            if (instrument_id_valid(id)) {
                int k = info->n_instruments++;
                memcpy(info->instruments[k], id, idlen + 1);
                if (idlen < len) {
                    size_t ll = len - idlen - 1 < sizeof label - 1 ? len - idlen - 1 : sizeof label - 1;
                    memcpy(label, text + idlen + 1, ll);
                    label[ll] = '\0';
                    instrument_clean_label(label, info->labels[k], INSTR_LABEL_MAX);
                }
            }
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
        if (has_notes(cached->instruments[i], ctx)) {
            memcpy(out->instruments[out->n_instruments], cached->instruments[i], CATALOG_ID_MAX);
            memcpy(out->labels[out->n_instruments++], cached->labels[i], INSTR_LABEL_MAX);
        }
    return out->n_instruments;
}
