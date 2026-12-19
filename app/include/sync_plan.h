/* Compares a manifest with the local pages directory. Pure file I/O,
 * host-tested. */
#ifndef TUTTI_SYNC_PLAN_H
#define TUTTI_SYNC_PLAN_H

#include "manifest.h"

typedef struct {
    int *download; int n_download;  /* page ids missing locally or with wrong SHA-256 */
    int *remove;   int n_remove;    /* local <id>.png not in the manifest */
    int n_unchanged;                /* pages present with the right hash */
} SyncPlan;

/* Builds the plan. Deletes leftover "*.part" files on the way (an aborted
 * download is never a page); does not delete pages. A missing directory
 * means everything is downloaded. 0 on success, -1 on allocation failure. */
int sync_plan_build(const Manifest *remote, const char *pages_dir, SyncPlan *plan);
void sync_plan_free(SyncPlan *plan);

/* Expected hash of page_id in m, NULL if not listed. */
const char *manifest_hash_of(const Manifest *m, int page_id);

#endif
