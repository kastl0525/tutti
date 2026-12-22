/* libcurl client for /api/device/... (device build only). */
#include <inkview.h>
#include <curl/curl.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "instruments.h"
#include <unistd.h>

#include "api_client.h"
#include "manifest.h"
#include "util.h"

#define JSON_MAX (MANIFEST_MAX_BYTES)

typedef struct {
    char *data;
    size_t len, max;
    int overflow;
} Buf;

static size_t buf_write(void *ptr, size_t size, size_t nmemb, void *ud) {
    Buf *b = ud;
    size_t n = size * nmemb;
    char *nd;
    if (b->len + n > b->max) { b->overflow = 1; return 0; }
    nd = realloc(b->data, b->len + n + 1);
    if (!nd) return 0;
    b->data = nd;
    memcpy(b->data + b->len, ptr, n);
    b->len += n;
    b->data[b->len] = '\0';
    return n;
}

static size_t file_write(void *ptr, size_t size, size_t nmemb, void *ud) {
    return fwrite(ptr, size, nmemb, (FILE *)ud);
}

void api_global_init(void) {
    static int done;
    if (!done) { curl_global_init(CURL_GLOBAL_ALL); done = 1; }
}

const char *device_serial(void) {
    const char *s = GetSerialNumber();
    if (s && s[0]) return s;
    s = GetDeviceKey();
    return s ? s : "";
}

/* New handle for path with optional bearer token; *hdrs must be freed. */
static CURL *open_handle(const AppConfig *cfg, const char *path, int auth,
                         struct curl_slist **hdrs, long timeout_s) {
    char url[256], h[200];
    CURL *c;
    *hdrs = NULL;
    if (!cfg->server[0]) return NULL;
    if (snprintf(url, sizeof url, "http://%s:%d%s", cfg->server, cfg->port, path) >= (int)sizeof url)
        return NULL;
    c = curl_easy_init();
    if (!c) return NULL;
    curl_easy_setopt(c, CURLOPT_URL, url);
    curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(c, CURLOPT_CONNECTTIMEOUT, 5L);
    curl_easy_setopt(c, CURLOPT_TIMEOUT, timeout_s);
    curl_easy_setopt(c, CURLOPT_LOW_SPEED_LIMIT, 1L);   /* stalled for 20 s -> abort */
    curl_easy_setopt(c, CURLOPT_LOW_SPEED_TIME, 20L);
    curl_easy_setopt(c, CURLOPT_FOLLOWLOCATION, 0L);
    if (auth) {
        snprintf(h, sizeof h, "Authorization: Bearer %s", cfg->token);
        *hdrs = curl_slist_append(*hdrs, h);
    }
    *hdrs = curl_slist_append(*hdrs, "Accept: application/json");
    /* Server zeigt im Web, welche App-Version jedes Gerät hat */
    *hdrs = curl_slist_append(*hdrs, "X-Tutti-Version: " TUTTI_VERSION);
    curl_easy_setopt(c, CURLOPT_HTTPHEADER, *hdrs);
    return c;
}

static ApiResult perform(CURL *c, struct curl_slist *hdrs) {
    long status = 0;
    CURLcode rc = curl_easy_perform(c);
    ApiResult r;
    if (rc == CURLE_OK) {
        curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &status);
        r = api_result_from_status(status);
    } else {
        r = API_UNREACHABLE;
    }
    curl_slist_free_all(hdrs);
    curl_easy_cleanup(c);
    return r;
}

/* GET/POST returning a JSON body in *out (malloc'ed, caller frees). */
static ApiResult request_json(const AppConfig *cfg, const char *path, int auth,
                              const char *post_body, char **out) {
    struct curl_slist *hdrs;
    Buf b = { NULL, 0, JSON_MAX, 0 };
    ApiResult r;
    CURL *c = open_handle(cfg, path, auth, &hdrs, 30L);
    *out = NULL;
    if (!c) { curl_slist_free_all(hdrs); return API_UNREACHABLE; }
    if (post_body) {
        hdrs = curl_slist_append(hdrs, "Content-Type: application/json");
        curl_easy_setopt(c, CURLOPT_HTTPHEADER, hdrs);
        curl_easy_setopt(c, CURLOPT_POSTFIELDS, post_body);
    }
    curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, buf_write);
    curl_easy_setopt(c, CURLOPT_WRITEDATA, &b);
    r = perform(c, hdrs);
    /* another device or program under this address (router, media player): not our server */
    if (r != API_OK && !b.overflow && !api_is_tutti_error(b.data)) r = API_UNREACHABLE;
    if (b.overflow) r = API_SERVER_ERROR;
    if (r == API_OK && !b.data) r = API_SERVER_ERROR;
    if (r != API_OK) { free(b.data); return r; }
    *out = b.data;
    return API_OK;
}

ApiResult api_register(AppConfig *cfg) {
    char *body = api_register_body(device_serial(), GetDeviceModel());
    char *resp = NULL;
    char token[sizeof cfg->token];
    ApiResult r;
    if (!body) return API_SERVER_ERROR;
    r = request_json(cfg, "/api/device/register", 0, body, &resp);
    free(body);
    if (r == API_OK) {
        if (api_parse_register(resp, token, sizeof token) == 0) str_copy(cfg->token, sizeof cfg->token, token);
        else r = API_SERVER_ERROR;
    }
    free(resp);
    return r;
}

ApiResult api_me(const AppConfig *cfg, DeviceInfo *info) {
    char *resp = NULL;
    ApiResult r;
    if (!cfg->token[0]) return API_UNAUTHORIZED;
    r = request_json(cfg, "/api/device/me", 1, NULL, &resp);
    if (r == API_OK && api_parse_me(resp, info) != 0) r = API_UNREACHABLE; /* some other web server */
    free(resp);
    return r;
}

ApiResult api_manifest(const AppConfig *cfg, const char *instr, char **json) {
    char path[128];
    *json = NULL;
    if (!instrument_id_valid(instr)) return API_FORBIDDEN;
    snprintf(path, sizeof path, "/api/device/manifest/%s", instr); /* valid ids are URL-safe */
    return request_json(cfg, path, 1, NULL, json);
}

ApiResult api_page(const AppConfig *cfg, int id, const char *dest) {
    char path[64];
    struct curl_slist *hdrs;
    FILE *f;
    ApiResult r;
    CURL *c;
    int ok;
    if (id <= 0) return API_SERVER_ERROR;
    snprintf(path, sizeof path, "/api/device/pages/%d", id);
    c = open_handle(cfg, path, 1, &hdrs, 120L);
    if (!c) { curl_slist_free_all(hdrs); return API_UNREACHABLE; }
    f = fopen(dest, "wb");
    if (!f) { curl_slist_free_all(hdrs); curl_easy_cleanup(c); return API_SERVER_ERROR; }
    curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, file_write);
    curl_easy_setopt(c, CURLOPT_WRITEDATA, f);
    r = perform(c, hdrs);
    ok = fflush(f) == 0;
    ok = fsync(fileno(f)) == 0 && ok;
    ok = fclose(f) == 0 && ok;
    if (r == API_OK && !ok) r = API_SERVER_ERROR;
    if (r != API_OK) remove(dest);
    return r;
}

static ApiResult t_manifest(void *ctx, const char *instr, char **json) {
    return api_manifest(ctx, instr, json);
}

static ApiResult t_page(void *ctx, int id, const char *dest) { return api_page(ctx, id, dest); }

ApiResult sync_run(const AppConfig *cfg, SyncProgressFn progress, void *progress_ctx, SyncReport *r) {
    SyncTransport t;
    t.fetch_manifest = t_manifest;
    t.fetch_page = t_page;
    t.ctx = (void *)cfg;
    return sync_run_with(&t, TUTTI_DIR, cfg->instrument, progress, progress_ctx, r);
}
