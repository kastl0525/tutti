/* Sync of one instrument: manifest -> plan -> downloads -> save manifest ->
 * remove stale pages. The transport is pluggable so the whole sequence is
 * host-tested; api_client.c provides the libcurl transport. */
#ifndef TUTTI_SYNC_H
#define TUTTI_SYNC_H

#include "api.h"

typedef struct {
    /* GET manifest; on API_OK *json is a malloc'ed NUL-terminated string. */
    ApiResult (*fetch_manifest)(void *ctx, const char *instrument, char **json);
    /* GET page into dest (a ".part" file; may stay behind on failure). The
     * caller verifies the hash before it replaces the page. */
    ApiResult (*fetch_page)(void *ctx, int page_id, const char *dest);
    void *ctx;
} SyncTransport;

typedef void (*SyncProgressFn)(void *ctx, int done, int total);

typedef struct {
    ApiResult result;
    int downloaded, unchanged, removed;
    int total;      /* pages to download */
    int bad_hash;   /* downloaded page did not match the manifest hash */
    int dropped;    /* manifest entries skipped (see Manifest.dropped) */
} SyncReport;

/* Syncs base/<instrument>/. Effects happen in this order and only up to the
 * first failure: downloads (each verified against its SHA-256), then
 * manifest.json is replaced atomically, then pages no longer listed are
 * deleted. So the previous manifest and its pages stay usable until a sync
 * has fully succeeded. Returns report->result. */
ApiResult sync_run_with(const SyncTransport *t, const char *base, const char *instrument,
                        SyncProgressFn progress, void *progress_ctx, SyncReport *report);

#endif
