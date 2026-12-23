/* sync_run_with() against a fake transport: order of effects, abort and resume. */
#include "unity.h"
#include "helpers.h"
#include "sync.h"
#include "util.h"

typedef struct {
    ApiResult manifest_result;
    char manifest_json[4096];
    int fail_on_id;     /* leave a .part behind and report UNREACHABLE */
    int corrupt_id;     /* deliver wrong bytes */
    int page_calls;
} Fake;

static char g_base[64];
static char g_pages[128];
static char g_manifest[128];
static Fake g_fake;
static int g_progress_calls, g_progress_last_done, g_progress_total;

static void content_for(int id, char *out, size_t n) { snprintf(out, n, "png-bytes-of-page-%d", id); }

static ApiResult fake_manifest(void *ctx, const char *instr, char **json) {
    Fake *f = ctx;
    (void)instr;
    if (f->manifest_result != API_OK) return f->manifest_result;
    *json = malloc(strlen(f->manifest_json) + 1);
    strcpy(*json, f->manifest_json);
    return API_OK;
}

static ApiResult fake_page(void *ctx, int id, const char *dest) {
    Fake *f = ctx;
    char data[64];
    f->page_calls++;
    if (id == f->fail_on_id) {
        th_write(dest, "png-by"); /* connection dropped */
        return API_UNREACHABLE;
    }
    if (id == f->corrupt_id) snprintf(data, sizeof data, "garbage");
    else content_for(id, data, sizeof data);
    th_write(dest, data);
    return API_OK;
}

static void progress(void *ctx, int done, int total) {
    (void)ctx;
    g_progress_calls++;
    g_progress_last_done = done;
    g_progress_total = total;
}

/* Manifest JSON for Horn_1 with the given page ids in one march. */
static void set_manifest(const int *ids, int n) {
    char *p = g_fake.manifest_json;
    size_t cap = sizeof g_fake.manifest_json, len;
    int i;
    len = (size_t)snprintf(p, cap, "{\"generated_at\":\"t\",\"books\":[{\"id\":1,\"name\":\"Gru\xc3\x9f\","
                                   "\"marches\":[{\"id\":1,\"name\":\"M\",\"label\":\"\",\"pages\":[");
    for (i = 0; i < n; i++) {
        char data[64], h[65];
        content_for(ids[i], data, sizeof data);
        th_hash(data, h);
        len += (size_t)snprintf(p + len, cap - len, "%s{\"id\":%d,\"hash\":\"%s\"}", i ? "," : "", ids[i], h);
    }
    snprintf(p + len, cap - len, "]}]}]}");
}

static void put_page(int id) {
    char path[160], name[32], data[64];
    snprintf(name, sizeof name, "%d.png", id);
    th_path(path, sizeof path, g_pages, name);
    content_for(id, data, sizeof data);
    th_write(path, data);
}

static int page_exists(int id, const char *suffix) {
    char path[160], name[32];
    snprintf(name, sizeof name, "%d.png%s", id, suffix);
    th_path(path, sizeof path, g_pages, name);
    return th_exists(path);
}

static char *manifest_on_disk(void) { return read_file(g_manifest, 1 << 20, NULL); }

static ApiResult run(SyncReport *r) {
    SyncTransport t;
    t.fetch_manifest = fake_manifest;
    t.fetch_page = fake_page;
    t.ctx = &g_fake;
    return sync_run_with(&t, g_base, "Horn_1", progress, NULL, r);
}

void setUp(void) {
    strcpy(g_base, "/tmp/tutti_sync_XXXXXX");
    TEST_ASSERT_NOT_NULL(mkdtemp(g_base));
    snprintf(g_pages, sizeof g_pages, "%s/Horn_1/pages", g_base);
    snprintf(g_manifest, sizeof g_manifest, "%s/Horn_1/manifest.json", g_base);
    memset(&g_fake, 0, sizeof g_fake);
    g_progress_calls = g_progress_last_done = g_progress_total = 0;
}

void tearDown(void) { th_rmtree(g_base); }

static void test_fresh_sync_downloads_and_saves_manifest(void) {
    int ids[] = { 1, 2 };
    SyncReport r;
    char *saved;
    set_manifest(ids, 2);
    TEST_ASSERT_EQUAL_INT(API_OK, run(&r));
    TEST_ASSERT_EQUAL_INT(API_OK, r.result);
    TEST_ASSERT_EQUAL_INT(2, r.downloaded);
    TEST_ASSERT_EQUAL_INT(0, r.unchanged);
    TEST_ASSERT_TRUE(page_exists(1, ""));
    TEST_ASSERT_TRUE(page_exists(2, ""));
    saved = manifest_on_disk();
    TEST_ASSERT_NOT_NULL(saved);
    TEST_ASSERT_EQUAL_STRING(g_fake.manifest_json, saved);
    free(saved);
    TEST_ASSERT_EQUAL_INT(2, g_progress_total);
    TEST_ASSERT_EQUAL_INT(2, g_progress_last_done);
}

static void test_second_sync_downloads_nothing(void) {
    int ids[] = { 1, 2 };
    SyncReport r;
    set_manifest(ids, 2);
    TEST_ASSERT_EQUAL_INT(API_OK, run(&r));
    g_fake.page_calls = 0;
    TEST_ASSERT_EQUAL_INT(API_OK, run(&r));
    TEST_ASSERT_EQUAL_INT(0, g_fake.page_calls);
    TEST_ASSERT_EQUAL_INT(0, r.downloaded);
    TEST_ASSERT_EQUAL_INT(2, r.unchanged);
}

static void test_pages_no_longer_listed_are_removed(void) {
    int ids[] = { 1 };
    SyncReport r;
    TEST_ASSERT_EQUAL_INT(0, mkdirs(g_pages));
    put_page(1);
    put_page(9);
    set_manifest(ids, 1);
    TEST_ASSERT_EQUAL_INT(API_OK, run(&r));
    TEST_ASSERT_FALSE(page_exists(9, ""));
    TEST_ASSERT_TRUE(page_exists(1, ""));
    TEST_ASSERT_EQUAL_INT(1, r.removed);
}

/* Genau so viele, wie der Plan auf einmal Platz hat: keine zu viel, keine zu wenig. */
static void test_many_pages_are_removed(void) {
    int ids[] = { 1 }, i;
    SyncReport r;
    TEST_ASSERT_EQUAL_INT(0, mkdirs(g_pages));
    put_page(1);
    for (i = 100; i < 164; i++) put_page(i);
    set_manifest(ids, 1);
    TEST_ASSERT_EQUAL_INT(API_OK, run(&r));
    TEST_ASSERT_EQUAL_INT(64, r.removed);
    TEST_ASSERT_TRUE(page_exists(1, ""));
    TEST_ASSERT_FALSE(page_exists(100, ""));
    TEST_ASSERT_FALSE(page_exists(163, ""));
}

/* Review focus: WLAN drops mid-sync. The half page does not count, the old
 * manifest stays valid until success, the next sync fetches the page again. */
static void test_abort_keeps_old_manifest_and_resume_completes(void) {
    int ids[] = { 1, 2, 3 };
    SyncReport r;
    char *saved;
    TEST_ASSERT_EQUAL_INT(0, mkdirs(g_pages));
    th_write(g_manifest, "OLD");
    put_page(1);
    put_page(9); /* only in the old manifest */
    set_manifest(ids, 3);
    g_fake.fail_on_id = 3;

    TEST_ASSERT_EQUAL_INT(API_UNREACHABLE, run(&r));
    TEST_ASSERT_EQUAL_INT(API_UNREACHABLE, r.result);
    saved = manifest_on_disk();
    TEST_ASSERT_EQUAL_STRING("OLD", saved);
    free(saved);
    TEST_ASSERT_TRUE(page_exists(9, ""));       /* nothing removed before success */
    TEST_ASSERT_FALSE(page_exists(3, ""));      /* half page is not a page */
    TEST_ASSERT_TRUE(page_exists(3, ".part"));

    g_fake.fail_on_id = 0;
    g_fake.page_calls = 0;
    TEST_ASSERT_EQUAL_INT(API_OK, run(&r));
    TEST_ASSERT_EQUAL_INT(1, g_fake.page_calls); /* only page 3 again */
    TEST_ASSERT_FALSE(page_exists(3, ".part"));
    TEST_ASSERT_TRUE(page_exists(3, ""));
    TEST_ASSERT_FALSE(page_exists(9, ""));
    saved = manifest_on_disk();
    TEST_ASSERT_EQUAL_STRING(g_fake.manifest_json, saved);
    free(saved);
}

static void test_hash_mismatch_fails_without_keeping_file(void) {
    int ids[] = { 1, 2 };
    SyncReport r;
    set_manifest(ids, 2);
    g_fake.corrupt_id = 2;
    TEST_ASSERT_EQUAL_INT(API_SERVER_ERROR, run(&r));
    TEST_ASSERT_EQUAL_INT(1, r.bad_hash);
    TEST_ASSERT_FALSE(page_exists(2, ""));
    TEST_ASSERT_FALSE(th_exists(g_manifest));
}

static void test_forbidden_manifest_touches_nothing(void) {
    SyncReport r;
    TEST_ASSERT_EQUAL_INT(0, mkdirs(g_pages));
    th_write(g_manifest, "OLD");
    put_page(4);
    g_fake.manifest_result = API_FORBIDDEN;
    TEST_ASSERT_EQUAL_INT(API_FORBIDDEN, run(&r));
    TEST_ASSERT_TRUE(page_exists(4, ""));
    TEST_ASSERT_TRUE(th_exists(g_manifest));
}

static void test_invalid_manifest_is_server_error(void) {
    SyncReport r;
    strcpy(g_fake.manifest_json, "{\"books\":");
    TEST_ASSERT_EQUAL_INT(API_SERVER_ERROR, run(&r));
    TEST_ASSERT_EQUAL_INT(0, g_fake.page_calls);
}

static void test_unknown_instrument_is_rejected(void) {
    SyncTransport t;
    SyncReport r;
    t.fetch_manifest = fake_manifest;
    t.fetch_page = fake_page;
    t.ctx = &g_fake;
    TEST_ASSERT_NOT_EQUAL(API_OK, sync_run_with(&t, g_base, "../x", NULL, NULL, &r));
    TEST_ASSERT_EQUAL_INT(0, g_fake.page_calls);
}

/* A replaced page that arrives damaged must not cost the musician the old one. */
static void test_damaged_download_keeps_old_page(void) {
    int ids[] = { 1 };
    char path[160], *left;
    SyncReport r;
    TEST_ASSERT_EQUAL_INT(0, mkdirs(g_pages));
    th_path(path, sizeof path, g_pages, "1.png");
    th_write(path, "old page");
    set_manifest(ids, 1);
    g_fake.corrupt_id = 1;
    TEST_ASSERT_EQUAL_INT(API_SERVER_ERROR, run(&r));
    TEST_ASSERT_EQUAL_INT(1, r.bad_hash);
    left = read_file(path, 100, NULL);
    TEST_ASSERT_NOT_NULL(left);
    TEST_ASSERT_EQUAL_STRING("old page", left);
    free(left);
    TEST_ASSERT_FALSE(page_exists(1, ".part"));
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_damaged_download_keeps_old_page);
    RUN_TEST(test_fresh_sync_downloads_and_saves_manifest);
    RUN_TEST(test_second_sync_downloads_nothing);
    RUN_TEST(test_pages_no_longer_listed_are_removed);
    RUN_TEST(test_many_pages_are_removed);
    RUN_TEST(test_abort_keeps_old_manifest_and_resume_completes);
    RUN_TEST(test_hash_mismatch_fails_without_keeping_file);
    RUN_TEST(test_forbidden_manifest_touches_nothing);
    RUN_TEST(test_invalid_manifest_is_server_error);
    RUN_TEST(test_unknown_instrument_is_rejected);
    return UNITY_END();
}
