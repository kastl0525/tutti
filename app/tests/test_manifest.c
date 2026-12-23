#include "unity.h"
#include "manifest.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static Manifest g_m; /* ~4.6 MB: never on the stack */

void setUp(void) { memset(&g_m, 0x55, sizeof g_m); }
void tearDown(void) {}

static void test_fixture_parses_with_umlauts(void) {
    const Book *b;
    const March *m;
    TEST_ASSERT_EQUAL_INT(0, manifest_load(FIXTURE_DIR "/manifest_horn1.json", &g_m));
    TEST_ASSERT_EQUAL_STRING("2026-12-16T14:00:00Z", g_m.generated_at);
    TEST_ASSERT_EQUAL_INT(2, g_m.n_books);
    TEST_ASSERT_EQUAL_INT(0, g_m.dropped);

    b = &g_m.books[0];
    TEST_ASSERT_EQUAL_INT(3, b->id);
    TEST_ASSERT_EQUAL_STRING("Gru\xc3\x9f aus Seeham", b->name);
    TEST_ASSERT_EQUAL_INT(2, b->n_marches);

    m = &b->marches[0];
    TEST_ASSERT_EQUAL_INT(11, m->id);
    TEST_ASSERT_EQUAL_STRING("Kaiser's / Marsch", m->name);
    TEST_ASSERT_EQUAL_STRING("31a", m->label);
    TEST_ASSERT_EQUAL_INT(2, m->n_pages);
    TEST_ASSERT_EQUAL_INT(42, m->page_ids[0]);
    TEST_ASSERT_EQUAL_INT(7, m->page_ids[1]);
    TEST_ASSERT_EQUAL_STRING("c0c6b7673320c838995437c9dacbee85e7fc6bf9cd67a7ede694e9762488d364", m->hashes[0]);

    m = &b->marches[1];
    TEST_ASSERT_EQUAL_STRING("../B\xc3\xb6hmischer Traum", m->name);
    TEST_ASSERT_EQUAL_STRING("", m->label);

    b = &g_m.books[1];
    TEST_ASSERT_EQUAL_STRING("Marschbuch", b->name);
    TEST_ASSERT_EQUAL_INT(3, b->marches[0].n_pages);
    TEST_ASSERT_EQUAL_INT(6, manifest_page_count(&g_m));
}

/* Copy of server/tests/fixtures/manifest_horn1.json (written by the server tests). */
static void test_server_fixture_parses(void) {
    TEST_ASSERT_EQUAL_INT(0, manifest_load(FIXTURE_DIR "/server_manifest_horn1.json", &g_m));
    TEST_ASSERT_EQUAL_INT(0, g_m.dropped);
    TEST_ASSERT_EQUAL_INT(2, g_m.n_books);
    TEST_ASSERT_EQUAL_STRING("Gru\xc3\x9f aus Seeham", g_m.books[0].name);
    TEST_ASSERT_EQUAL_STRING("..", g_m.books[0].marches[0].name);
    TEST_ASSERT_EQUAL_STRING("Kaiser's / Marsch", g_m.books[0].marches[1].name);
    TEST_ASSERT_EQUAL_STRING("12a", g_m.books[0].marches[1].label);
    TEST_ASSERT_EQUAL_INT(2, g_m.books[0].marches[1].n_pages);
    TEST_ASSERT_EQUAL_INT(4, manifest_page_count(&g_m));
}

static void test_invalid_json_is_error(void) {
    TEST_ASSERT_EQUAL_INT(-1, manifest_parse("{\"books\": [", &g_m));
    TEST_ASSERT_EQUAL_INT(0, g_m.n_books);
    TEST_ASSERT_EQUAL_INT(-1, manifest_parse("[]", &g_m));
    TEST_ASSERT_EQUAL_INT(-1, manifest_parse("{\"generated_at\":\"x\"}", &g_m));
    TEST_ASSERT_EQUAL_INT(-1, manifest_parse("{\"books\": {}}", &g_m));
    TEST_ASSERT_EQUAL_INT(-1, manifest_parse("", &g_m));
    TEST_ASSERT_EQUAL_INT(-1, manifest_parse(NULL, &g_m));
    TEST_ASSERT_EQUAL_INT(-1, manifest_load(FIXTURE_DIR "/does_not_exist.json", &g_m));
}

static void test_empty_books_is_valid(void) {
    TEST_ASSERT_EQUAL_INT(0, manifest_parse("{\"generated_at\":\"t\",\"books\":[]}", &g_m));
    TEST_ASSERT_EQUAL_INT(0, g_m.n_books);
}

static void test_long_name_is_cut_on_utf8_boundary(void) {
    char json[1024], name[300];
    int i;
    /* 'ä' is 2 bytes; 150 of them = 300 bytes, field holds 127 */
    for (i = 0; i < 149; i++) { name[2 * i] = '\xc3'; name[2 * i + 1] = '\xa4'; }
    name[298] = '\0';
    snprintf(json, sizeof json, "{\"books\":[{\"id\":1,\"name\":\"%s\",\"marches\":[]}]}", name);
    TEST_ASSERT_EQUAL_INT(0, manifest_parse(json, &g_m));
    TEST_ASSERT_EQUAL_size_t(126, strlen(g_m.books[0].name));
}

static void test_too_many_entries_are_capped(void) {
    size_t cap = 64 + (MAX_BOOKS + 5) * 48;
    char *json = malloc(cap);
    size_t n = 0;
    int i;
    n += (size_t)snprintf(json + n, cap - n, "{\"books\":[");
    for (i = 0; i < MAX_BOOKS + 5; i++)
        n += (size_t)snprintf(json + n, cap - n, "%s{\"id\":%d,\"name\":\"B\",\"marches\":[]}", i ? "," : "", i + 1);
    snprintf(json + n, cap - n, "]}");
    TEST_ASSERT_EQUAL_INT(0, manifest_parse(json, &g_m));
    TEST_ASSERT_EQUAL_INT(MAX_BOOKS, g_m.n_books);
    TEST_ASSERT_EQUAL_INT(5, g_m.dropped);
    free(json);
}

static const char *HASH64 = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";

static void test_too_many_pages_are_capped(void) {
    size_t cap = 128 + (MAX_PAGES + 5) * 96;
    char *json = malloc(cap);
    size_t n = 0;
    int i;
    n += (size_t)snprintf(json + n, cap - n, "{\"books\":[{\"id\":1,\"name\":\"B\",\"marches\":[{\"id\":1,\"name\":\"M\",\"pages\":[");
    for (i = 0; i < MAX_PAGES + 5; i++)
        n += (size_t)snprintf(json + n, cap - n, "%s{\"id\":%d,\"hash\":\"%s\"}", i ? "," : "", i + 1, HASH64);
    snprintf(json + n, cap - n, "]}]}]}");
    TEST_ASSERT_EQUAL_INT(0, manifest_parse(json, &g_m));
    TEST_ASSERT_EQUAL_INT(MAX_PAGES, g_m.books[0].marches[0].n_pages);
    TEST_ASSERT_EQUAL_INT(MAX_PAGES, g_m.books[0].marches[0].page_ids[MAX_PAGES - 1]);
    TEST_ASSERT_EQUAL_INT(5, g_m.dropped);
    free(json);
}

static void test_too_many_marches_are_capped(void) {
    size_t cap = 128 + (MAX_MARCHES + 5) * 64;
    char *json = malloc(cap);
    size_t n = 0;
    int i;
    n += (size_t)snprintf(json + n, cap - n, "{\"books\":[{\"id\":1,\"name\":\"B\",\"marches\":[");
    for (i = 0; i < MAX_MARCHES + 5; i++)
        n += (size_t)snprintf(json + n, cap - n, "%s{\"id\":%d,\"name\":\"M\",\"pages\":[]}", i ? "," : "", i + 1);
    snprintf(json + n, cap - n, "]}]}");
    TEST_ASSERT_EQUAL_INT(0, manifest_parse(json, &g_m));
    TEST_ASSERT_EQUAL_INT(MAX_MARCHES, g_m.books[0].n_marches);
    TEST_ASSERT_EQUAL_INT(5, g_m.dropped);
    free(json);
}

static void test_bad_entries_are_dropped(void) {
    const char *json =
        "{\"books\":[{\"id\":1,\"name\":\"B\",\"marches\":[{\"id\":2,\"name\":\"M\",\"label\":\"\",\"pages\":["
        "{\"id\":5,\"hash\":\"C0C6B7673320C838995437C9DACBEE85E7FC6BF9CD67A7EDE694E9762488D364\"},"
        "{\"id\":6,\"hash\":\"nothex\"},"
        "{\"id\":7,\"hash\":\"c0c6b7673320c838995437c9dacbee85e7fc6bf9cd67a7ede694e9762488d36\"},"
        "{\"id\":0,\"hash\":\"c0c6b7673320c838995437c9dacbee85e7fc6bf9cd67a7ede694e9762488d364\"},"
        "{\"id\":1.5,\"hash\":\"c0c6b7673320c838995437c9dacbee85e7fc6bf9cd67a7ede694e9762488d364\"},"
        "{\"hash\":\"c0c6b7673320c838995437c9dacbee85e7fc6bf9cd67a7ede694e9762488d364\"}"
        "]}]},{\"name\":\"ohne id\",\"marches\":[]}]}";
    TEST_ASSERT_EQUAL_INT(0, manifest_parse(json, &g_m));
    TEST_ASSERT_EQUAL_INT(1, g_m.n_books);
    TEST_ASSERT_EQUAL_INT(1, g_m.books[0].marches[0].n_pages);
    TEST_ASSERT_EQUAL_INT(5, g_m.books[0].marches[0].page_ids[0]);
    /* upper-case hash is normalised */
    TEST_ASSERT_EQUAL_STRING("c0c6b7673320c838995437c9dacbee85e7fc6bf9cd67a7ede694e9762488d364",
                             g_m.books[0].marches[0].hashes[0]);
    TEST_ASSERT_EQUAL_INT(6, g_m.dropped);
}

static void test_missing_label_is_empty(void) {
    TEST_ASSERT_EQUAL_INT(0, manifest_parse(
        "{\"books\":[{\"id\":1,\"name\":\"B\",\"marches\":[{\"id\":2,\"name\":\"M\",\"pages\":[]}]}]}", &g_m));
    TEST_ASSERT_EQUAL_STRING("", g_m.books[0].marches[0].label);
    TEST_ASSERT_EQUAL_STRING("", g_m.generated_at);
}

static void test_names_never_appear_in_paths(void) {
    char p[128];
    TEST_ASSERT_EQUAL_INT(0, page_path("Horn_1", 42, p, sizeof p));
    TEST_ASSERT_EQUAL_STRING("/mnt/ext1/tutti/Horn_1/pages/42.png", p);
    TEST_ASSERT_EQUAL_INT(0, instrument_dir("/tmp/x", "Horn_1", p, sizeof p));
    TEST_ASSERT_EQUAL_STRING("/tmp/x/Horn_1", p);
    TEST_ASSERT_EQUAL_INT(0, pages_dir("/tmp/x", "Horn_1", p, sizeof p));
    TEST_ASSERT_EQUAL_STRING("/tmp/x/Horn_1/pages", p);
    TEST_ASSERT_EQUAL_INT(0, manifest_path("/tmp/x", "Horn_1", p, sizeof p));
    TEST_ASSERT_EQUAL_STRING("/tmp/x/Horn_1/manifest.json", p);
}

static void test_paths_reject_non_catalog_instruments(void) {
    char p[128] = "x";
    TEST_ASSERT_EQUAL_INT(-1, page_path("../etc", 1, p, sizeof p));
    TEST_ASSERT_EQUAL_STRING("", p);
    TEST_ASSERT_EQUAL_INT(-1, page_path("Horn_1", 0, p, sizeof p));
    TEST_ASSERT_EQUAL_INT(-1, instrument_dir("/tmp", "", p, sizeof p));
    TEST_ASSERT_EQUAL_INT(-1, page_path("Horn_1", 1, p, 10)); /* too small */
    TEST_ASSERT_EQUAL_INT(-1, instrument_dir("/tmp", "Eigen_..", p, sizeof p));
}

static void test_paths_for_custom_instruments(void) {
    char p[128];
    TEST_ASSERT_EQUAL_INT(0, manifest_path("/tmp/x", "Eigen_3", p, sizeof p));
    TEST_ASSERT_EQUAL_STRING("/tmp/x/Eigen_3/manifest.json", p);
    TEST_ASSERT_EQUAL_INT(0, page_path("Eigen_3", 7, p, sizeof p));
    TEST_ASSERT_EQUAL_STRING("/mnt/ext1/tutti/Eigen_3/pages/7.png", p);
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_fixture_parses_with_umlauts);
    RUN_TEST(test_server_fixture_parses);
    RUN_TEST(test_invalid_json_is_error);
    RUN_TEST(test_empty_books_is_valid);
    RUN_TEST(test_long_name_is_cut_on_utf8_boundary);
    RUN_TEST(test_too_many_entries_are_capped);
    RUN_TEST(test_too_many_pages_are_capped);
    RUN_TEST(test_too_many_marches_are_capped);
    RUN_TEST(test_bad_entries_are_dropped);
    RUN_TEST(test_missing_label_is_empty);
    RUN_TEST(test_names_never_appear_in_paths);
    RUN_TEST(test_paths_reject_non_catalog_instruments);
    RUN_TEST(test_paths_for_custom_instruments);
    return UNITY_END();
}
