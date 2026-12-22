#include "sync.h"
#include "manifest.h"
#include "sha256.h"
#include "sync_plan.h"
#include "util.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static ApiResult finish(SyncReport *r, ApiResult res) {
    r->result = res;
    return res;
}

ApiResult sync_run_with(const SyncTransport *t, const char *base, const char *instrument,
                        SyncProgressFn progress, void *progress_ctx, SyncReport *r) {
    char dir[256], mpath[256], path[320], part[332], hash[65];
    char *json = NULL;
    Manifest *m;
    SyncPlan plan;
    ApiResult res;
    int i;

    memset(r, 0, sizeof *r);
    if (pages_dir(base, instrument, dir, sizeof dir) != 0 ||
        manifest_path(base, instrument, mpath, sizeof mpath) != 0)
        return finish(r, API_SERVER_ERROR);

    res = t->fetch_manifest(t->ctx, instrument, &json);
    if (res != API_OK) return finish(r, res);

    m = malloc(sizeof *m);
    if (!m || manifest_parse(json, m) != 0 || mkdirs(dir) != 0) {
        free(m);
        free(json);
        return finish(r, API_SERVER_ERROR);
    }
    r->dropped = m->dropped;
    if (sync_plan_build(m, dir, &plan) != 0) {
        free(m);
        free(json);
        return finish(r, API_SERVER_ERROR);
    }
    r->unchanged = plan.n_unchanged;
    r->total = plan.n_download;
    if (progress) progress(progress_ctx, 0, r->total);

    /* 1. downloads, each verified */
    for (i = 0; i < plan.n_download && res == API_OK; i++) {
        int id = plan.download[i];
        if (page_path_in(dir, id, path, sizeof path) != 0) { res = API_SERVER_ERROR; break; }
        if (snprintf(part, sizeof part, "%s.part", path) >= (int)sizeof part) { res = API_SERVER_ERROR; break; }
        res = t->fetch_page(t->ctx, id, part);
        if (res != API_OK) break;
        /* only a verified page may replace the one already here */
        if (sha256_file_hex(part, hash) != 0 || strcmp(hash, manifest_hash_of(m, id)) != 0) {
            remove(part);
            r->bad_hash++;
            res = API_SERVER_ERROR;
            break;
        }
        if (rename(part, path) != 0) { remove(part); res = API_SERVER_ERROR; break; }
        r->downloaded++;
        if (progress) progress(progress_ctx, i + 1, r->total);
    }

    /* 2. new manifest only after every page is in place */
    if (res == API_OK && write_file_atomic(mpath, json, strlen(json)) != 0) res = API_SERVER_ERROR;

    /* 3. stale pages last */
    if (res == API_OK) {
        for (i = 0; i < plan.n_remove; i++)
            if (page_path_in(dir, plan.remove[i], path, sizeof path) == 0 && remove(path) == 0)
                r->removed++;
    }

    sync_plan_free(&plan);
    free(m);
    free(json);
    return finish(r, res);
}
