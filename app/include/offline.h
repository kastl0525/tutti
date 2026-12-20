/* Last known instrument assignment, kept on the device so the instrument can
 * be changed without network. Pure, host-tested. */
#ifndef TUTTI_OFFLINE_H
#define TUTTI_OFFLINE_H

#include <stddef.h>

#include "api.h"
#include "config.h"

#define ASSIGNED_PATH TUTTI_DIR "/assigned.txt"

/* One id per line; own parts as "id<TAB>name". 0, or -1 if out is too small. */
int assigned_format(const DeviceInfo *info, char *out, size_t n);
/* Reverse; unknown ids, blank lines and CR are ignored. -1 for NULL text. */
int assigned_parse(const char *text, DeviceInfo *info);
/* Entries of cached for which has_notes(id) is true, in order; returns count. */
int offline_choices(const DeviceInfo *cached, int (*has_notes)(const char *id, void *ctx), void *ctx,
                    DeviceInfo *out);

#endif
