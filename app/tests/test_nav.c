#include "unity.h"
#include "image_cache.h"
#include "layout.h"
#include "nav.h"

#include <string.h>

static Book g_b;

/* marches with the given page counts and labels */
static void make_book(const int *pages, const char *const *labels, int n) {
    int i, p;
    memset(&g_b, 0, sizeof g_b);
    for (i = 0; i < n; i++) {
        g_b.marches[i].id = i + 1;
        g_b.marches[i].n_pages = pages[i];
        for (p = 0; p < pages[i]; p++) g_b.marches[i].page_ids[p] = (i + 1) * 100 + p;
        strcpy(g_b.marches[i].label, labels ? labels[i] : "");
    }
    g_b.n_marches = n;
}

void setUp(void) {}
void tearDown(void) {}

static void test_next_crosses_into_next_march(void) {
    int pages[] = { 2, 3 };
    NavPos p = { 0, 1 };
    make_book(pages, NULL, 2);
    TEST_ASSERT_TRUE(nav_next(&g_b, &p));
    TEST_ASSERT_EQUAL_INT(1, p.march);
    TEST_ASSERT_EQUAL_INT(0, p.page);
}

static void test_prev_crosses_to_last_page_of_previous(void) {
    int pages[] = { 2, 3 };
    NavPos p = { 1, 0 };
    make_book(pages, NULL, 2);
    TEST_ASSERT_TRUE(nav_prev(&g_b, &p));
    TEST_ASSERT_EQUAL_INT(0, p.march);
    TEST_ASSERT_EQUAL_INT(1, p.page);
}

static void test_ends_stay(void) {
    int pages[] = { 2, 3 };
    NavPos p = { 1, 2 };
    make_book(pages, NULL, 2);
    TEST_ASSERT_FALSE(nav_next(&g_b, &p));
    TEST_ASSERT_EQUAL_INT(1, p.march);
    TEST_ASSERT_EQUAL_INT(2, p.page);
    p.march = 0; p.page = 0;
    TEST_ASSERT_FALSE(nav_prev(&g_b, &p));
    TEST_ASSERT_EQUAL_INT(0, p.march);
    TEST_ASSERT_EQUAL_INT(0, p.page);
}

static void test_empty_marches_are_skipped(void) {
    int pages[] = { 1, 0, 0, 2, 0 };
    NavPos p = { 0, 0 };
    make_book(pages, NULL, 5);
    TEST_ASSERT_TRUE(nav_next(&g_b, &p));
    TEST_ASSERT_EQUAL_INT(3, p.march);
    TEST_ASSERT_TRUE(nav_next(&g_b, &p));
    TEST_ASSERT_FALSE(nav_next(&g_b, &p)); /* trailing empty march is no target */
    TEST_ASSERT_EQUAL_INT(3, p.march);
    TEST_ASSERT_EQUAL_INT(1, p.page);
    p.page = 0;
    TEST_ASSERT_TRUE(nav_prev(&g_b, &p));
    TEST_ASSERT_EQUAL_INT(0, p.march);
}

static void test_open_empty_march_moves_to_next_with_pages(void) {
    int pages[] = { 0, 2 };
    NavPos p;
    make_book(pages, NULL, 2);
    TEST_ASSERT_TRUE(nav_open(&g_b, 0, &p));
    TEST_ASSERT_EQUAL_INT(1, p.march);
    TEST_ASSERT_EQUAL_INT(0, p.page);
    pages[1] = 0;
    make_book(pages, NULL, 2);
    TEST_ASSERT_FALSE(nav_open(&g_b, 0, &p));
}

static void test_by_label_ignores_position(void) {
    int pages[] = { 1, 1, 1 };
    const char *labels[] = { "31a", "7", "" };
    make_book(pages, labels, 3);
    TEST_ASSERT_EQUAL_INT(0, nav_by_label(&g_b, "31a"));
    TEST_ASSERT_EQUAL_INT(0, nav_by_label(&g_b, "31A"));
    TEST_ASSERT_EQUAL_INT(1, nav_by_label(&g_b, "7"));
    TEST_ASSERT_EQUAL_INT(-1, nav_by_label(&g_b, "2"));  /* Position zählt nicht: je Stimme anders */
    TEST_ASSERT_EQUAL_INT(-1, nav_by_label(&g_b, "3"));
    TEST_ASSERT_EQUAL_INT(-1, nav_by_label(&g_b, "4"));
    TEST_ASSERT_EQUAL_INT(-1, nav_by_label(&g_b, "0"));
    TEST_ASSERT_EQUAL_INT(-1, nav_by_label(&g_b, "9b"));
    TEST_ASSERT_EQUAL_INT(-1, nav_by_label(&g_b, ""));
}

static void test_label_of_later_march(void) {
    int pages[] = { 1, 1, 1 };
    const char *labels[] = { "", "", "2" };
    make_book(pages, labels, 3);
    TEST_ASSERT_EQUAL_INT(2, nav_by_label(&g_b, "2"));
}

static void test_label_ignores_spaces(void) {
    int pages[] = { 1, 1 };
    const char *labels[] = { "31 d", "7" };
    make_book(pages, labels, 2);
    TEST_ASSERT_EQUAL_INT(0, nav_by_label(&g_b, "31D"));
    TEST_ASSERT_EQUAL_INT(-1, nav_by_label(&g_b, "31"));
}

static void test_extra_keys_for_other_letters(void) {
    int pages[] = { 1, 1, 1, 1 };
    const char *labels[] = { "31d", "12a", "Z-1", "4 D\xc3\xa4" };
    char keys[10];
    make_book(pages, labels, 4);
    TEST_ASSERT_EQUAL_INT(3, nav_extra_keys(&g_b, keys, (int)sizeof keys));
    TEST_ASSERT_EQUAL_STRING("-dz", keys);       /* sorted, each once; digits, a-c, space, umlauts left out */
    TEST_ASSERT_EQUAL_INT(2, nav_extra_keys(&g_b, keys, 3));
    TEST_ASSERT_EQUAL_STRING("-d", keys);
    labels[0] = "31a"; labels[2] = "2"; labels[3] = "";
    make_book(pages, labels, 4);
    TEST_ASSERT_EQUAL_INT(0, nav_extra_keys(&g_b, keys, (int)sizeof keys));
    TEST_ASSERT_EQUAL_STRING("", keys);
}

/* ---- image cache ---- */
static int g_loads, g_frees;
static int g_dummy[8];
static void *fake_load(const char *path) {
    g_loads++;
    if (strstr(path, "broken")) return NULL;
    return &g_dummy[g_loads % 8];
}
static void fake_free(void *p) { (void)p; g_frees++; }

static void test_cache_keeps_three_neighbours(void) {
    ImageCache c;
    g_loads = g_frees = 0;
    ic_init(&c, fake_load, fake_free);
    TEST_ASSERT_NOT_NULL(ic_get(&c, 1, "1.png"));
    ic_get(&c, 2, "2.png");
    ic_get(&c, 3, "3.png");
    TEST_ASSERT_EQUAL_INT(3, g_loads);
    ic_get(&c, 2, "2.png");
    ic_get(&c, 1, "1.png");
    TEST_ASSERT_EQUAL_INT(3, g_loads);     /* hits */
    ic_get(&c, 4, "4.png");                /* evicts least recently used: 3 */
    TEST_ASSERT_EQUAL_INT(1, g_frees);
    ic_get(&c, 1, "1.png");
    ic_get(&c, 2, "2.png");
    TEST_ASSERT_EQUAL_INT(4, g_loads);
    ic_get(&c, 3, "3.png");
    TEST_ASSERT_EQUAL_INT(5, g_loads);
    ic_clear(&c);
    TEST_ASSERT_EQUAL_INT(5, g_frees);
}

static void test_cache_does_not_keep_failures(void) {
    ImageCache c;
    g_loads = g_frees = 0;
    ic_init(&c, fake_load, fake_free);
    TEST_ASSERT_NULL(ic_get(&c, 9, "broken.png"));
    TEST_ASSERT_NULL(ic_get(&c, 9, "broken.png"));
    TEST_ASSERT_EQUAL_INT(2, g_loads);
    ic_clear(&c);
    TEST_ASSERT_EQUAL_INT(0, g_frees);
}

static void test_fit_rect_keeps_aspect(void) {
    Rect r = fit_rect(1680, 1264, 1680, 1204);
    TEST_ASSERT_EQUAL_INT(1204, r.h);
    TEST_ASSERT_EQUAL_INT(1600, r.w);   /* 1680*1204/1264 = 1600.25 */
    TEST_ASSERT_EQUAL_INT(40, r.x);
    TEST_ASSERT_EQUAL_INT(0, r.y);
    r = fit_rect(1000, 500, 1680, 1204);
    TEST_ASSERT_EQUAL_INT(1680, r.w);
    TEST_ASSERT_EQUAL_INT(840, r.h);
    TEST_ASSERT_EQUAL_INT(182, r.y);
    r = fit_rect(0, 0, 100, 100);
    TEST_ASSERT_EQUAL_INT(100, r.w);
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_next_crosses_into_next_march);
    RUN_TEST(test_prev_crosses_to_last_page_of_previous);
    RUN_TEST(test_ends_stay);
    RUN_TEST(test_empty_marches_are_skipped);
    RUN_TEST(test_open_empty_march_moves_to_next_with_pages);
    RUN_TEST(test_by_label_ignores_position);
    RUN_TEST(test_label_of_later_march);
    RUN_TEST(test_label_ignores_spaces);
    RUN_TEST(test_extra_keys_for_other_letters);
    RUN_TEST(test_cache_keeps_three_neighbours);
    RUN_TEST(test_cache_does_not_keep_failures);
    RUN_TEST(test_fit_rect_keeps_aspect);
    return UNITY_END();
}
