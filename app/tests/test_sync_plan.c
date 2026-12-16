#include "unity.h"
#include "helpers.h"
#include "manifest.h"
#include "sync_plan.h"

static Manifest g_m;
static char g_dir[64];
static SyncPlan g_plan;

/* Manifest with one book, one march and pages {id: content}. */
static void make_manifest(const int *ids, const char *const *contents, int n) {
    March *mr;
    int i;
    memset(&g_m, 0, sizeof g_m);
    g_m.n_books = 1;
    g_m.books[0].id = 1;
    g_m.books[0].n_marches = 1;
    mr = &g_m.books[0].marches[0];
    mr->id = 1;
    for (i = 0; i < n; i++) {
        mr->page_ids[i] = ids[i];
        th_hash(contents[i], mr->hashes[i]);
    }
    mr->n_pages = n;
}

static void put(const char *name, const char *content) {
    char p[128];
    th_path(p, sizeof p, g_dir, name);
    th_write(p, content);
}

static int contains(const int *arr, int n, int v) {
    int i;
    for (i = 0; i < n; i++) if (arr[i] == v) return 1;
    return 0;
}

void setUp(void) {
    strcpy(g_dir, "/tmp/tutti_plan_XXXXXX");
    TEST_ASSERT_NOT_NULL(mkdtemp(g_dir));
    memset(&g_plan, 0, sizeof g_plan);
}

void tearDown(void) {
    sync_plan_free(&g_plan);
    th_rmtree(g_dir);
}

static void test_matching_hash_is_skipped(void) {
    int ids[] = { 5 };
    const char *c[] = { "seite fuenf" };
    make_manifest(ids, c, 1);
    put("5.png", "seite fuenf");
    TEST_ASSERT_EQUAL_INT(0, sync_plan_build(&g_m, g_dir, &g_plan));
    TEST_ASSERT_EQUAL_INT(0, g_plan.n_download);
    TEST_ASSERT_EQUAL_INT(0, g_plan.n_remove);
    TEST_ASSERT_EQUAL_INT(1, g_plan.n_unchanged);
}

static void test_wrong_hash_is_downloaded(void) {
    int ids[] = { 5 };
    const char *c[] = { "neue version" };
    make_manifest(ids, c, 1);
    put("5.png", "alte version");
    TEST_ASSERT_EQUAL_INT(0, sync_plan_build(&g_m, g_dir, &g_plan));
    TEST_ASSERT_EQUAL_INT(1, g_plan.n_download);
    TEST_ASSERT_EQUAL_INT(5, g_plan.download[0]);
}

static void test_missing_file_is_downloaded(void) {
    int ids[] = { 5, 6 };
    const char *c[] = { "a", "b" };
    make_manifest(ids, c, 2);
    put("5.png", "a");
    TEST_ASSERT_EQUAL_INT(0, sync_plan_build(&g_m, g_dir, &g_plan));
    TEST_ASSERT_EQUAL_INT(1, g_plan.n_download);
    TEST_ASSERT_EQUAL_INT(6, g_plan.download[0]);
}

static void test_unknown_page_file_is_removed(void) {
    int ids[] = { 5 };
    const char *c[] = { "a" };
    char p[128];
    make_manifest(ids, c, 1);
    put("5.png", "a");
    put("9.png", "alt");
    put("notiz.txt", "fremde Datei");
    TEST_ASSERT_EQUAL_INT(0, sync_plan_build(&g_m, g_dir, &g_plan));
    TEST_ASSERT_EQUAL_INT(1, g_plan.n_remove);
    TEST_ASSERT_EQUAL_INT(9, g_plan.remove[0]);
    /* the plan only lists removals; it does not delete pages itself */
    th_path(p, sizeof p, g_dir, "9.png");
    TEST_ASSERT_TRUE(th_exists(p));
    th_path(p, sizeof p, g_dir, "notiz.txt");
    TEST_ASSERT_TRUE(th_exists(p));
}

static void test_part_file_is_removed_and_page_redownloaded(void) {
    int ids[] = { 5 };
    const char *c[] = { "komplette seite" };
    char p[128];
    make_manifest(ids, c, 1);
    put("5.png.part", "komplette s"); /* WLAN dropped mid-download */
    TEST_ASSERT_EQUAL_INT(0, sync_plan_build(&g_m, g_dir, &g_plan));
    th_path(p, sizeof p, g_dir, "5.png.part");
    TEST_ASSERT_FALSE(th_exists(p));
    TEST_ASSERT_EQUAL_INT(1, g_plan.n_download);
    TEST_ASSERT_EQUAL_INT(5, g_plan.download[0]);
    TEST_ASSERT_EQUAL_INT(0, g_plan.n_remove);
}

static void test_missing_dir_downloads_everything(void) {
    int ids[] = { 1, 2, 3 };
    const char *c[] = { "a", "b", "c" };
    make_manifest(ids, c, 3);
    TEST_ASSERT_EQUAL_INT(0, sync_plan_build(&g_m, "/tmp/tutti_does_not_exist_dir", &g_plan));
    TEST_ASSERT_EQUAL_INT(3, g_plan.n_download);
    TEST_ASSERT_TRUE(contains(g_plan.download, 3, 1));
    TEST_ASSERT_TRUE(contains(g_plan.download, 3, 3));
}

static void test_duplicate_ids_downloaded_once(void) {
    int ids[] = { 4, 4 };
    const char *c[] = { "x", "x" };
    make_manifest(ids, c, 2);
    TEST_ASSERT_EQUAL_INT(0, sync_plan_build(&g_m, g_dir, &g_plan));
    TEST_ASSERT_EQUAL_INT(1, g_plan.n_download);
}

static void test_non_numeric_png_names_are_ignored(void) {
    int ids[] = { 1 };
    const char *c[] = { "a" };
    make_manifest(ids, c, 1);
    put("1.png", "a");
    put("logo.png", "x");
    put("007.png", "x");   /* not the canonical name of a page id */
    TEST_ASSERT_EQUAL_INT(0, sync_plan_build(&g_m, g_dir, &g_plan));
    TEST_ASSERT_EQUAL_INT(0, g_plan.n_remove);
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_matching_hash_is_skipped);
    RUN_TEST(test_wrong_hash_is_downloaded);
    RUN_TEST(test_missing_file_is_downloaded);
    RUN_TEST(test_unknown_page_file_is_removed);
    RUN_TEST(test_part_file_is_removed_and_page_redownloaded);
    RUN_TEST(test_missing_dir_downloads_everything);
    RUN_TEST(test_duplicate_ids_downloaded_once);
    RUN_TEST(test_non_numeric_png_names_are_ignored);
    return UNITY_END();
}
