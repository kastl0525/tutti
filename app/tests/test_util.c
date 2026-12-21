#include "unity.h"
#include "util.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

void setUp(void) {}
void tearDown(void) {}

static void test_copy_fits(void) {
    char b[8];
    TEST_ASSERT_EQUAL_INT(0, str_copy(b, sizeof b, "abc"));
    TEST_ASSERT_EQUAL_STRING("abc", b);
}

static void test_copy_truncates_ascii(void) {
    char b[4];
    TEST_ASSERT_EQUAL_INT(1, str_copy(b, sizeof b, "abcdef"));
    TEST_ASSERT_EQUAL_STRING("abc", b);
}

static void test_copy_never_splits_utf8(void) {
    char b[5];
    /* "Grüß": G r ü(2) ß(2) = 6 bytes; 4 bytes fit -> "Grü" */
    str_copy(b, sizeof b, "Gr\xc3\xbc\xc3\x9f");
    TEST_ASSERT_EQUAL_STRING("Gr\xc3\xbc", b);
    /* capacity 4 -> 3 bytes fit, the cut would split ü -> "Gr" */
    str_copy(b, 4, "Gr\xc3\xbc\xc3\x9f");
    TEST_ASSERT_EQUAL_STRING("Gr", b);
}

static void test_copy_null_is_empty(void) {
    char b[4] = "x";
    str_copy(b, sizeof b, NULL);
    TEST_ASSERT_EQUAL_STRING("", b);
}

static void test_parse_pos_int(void) {
    TEST_ASSERT_EQUAL_INT(5000, parse_pos_int("5000", 4, 65535));
    TEST_ASSERT_EQUAL_INT(-1, parse_pos_int("0", 1, 65535));
    TEST_ASSERT_EQUAL_INT(-1, parse_pos_int("70000", 5, 65535));
    TEST_ASSERT_EQUAL_INT(-1, parse_pos_int("-1", 2, 65535));
    TEST_ASSERT_EQUAL_INT(-1, parse_pos_int("12a", 3, 65535));
    TEST_ASSERT_EQUAL_INT(-1, parse_pos_int("", 0, 65535));
}

static void test_ends_with(void) {
    TEST_ASSERT_TRUE(str_ends_with("12.png.part", ".part"));
    TEST_ASSERT_FALSE(str_ends_with(".part", ".part"));
    TEST_ASSERT_FALSE(str_ends_with("12.png", ".part"));
}

static void test_atomic_write_and_read(void) {
    char dir[] = "/tmp/tutti_util_XXXXXX";
    char sub[128], path[160], tmp[170];
    char *data;
    size_t len = 0;
    TEST_ASSERT_NOT_NULL(mkdtemp(dir));
    snprintf(sub, sizeof sub, "%s/a/b/c", dir);
    TEST_ASSERT_EQUAL_INT(0, mkdirs(sub));
    TEST_ASSERT_EQUAL_INT(0, mkdirs(sub)); /* idempotent */
    snprintf(path, sizeof path, "%s/f.txt", sub);
    TEST_ASSERT_EQUAL_INT(0, write_file_atomic(path, "hallo", 5));
    snprintf(tmp, sizeof tmp, "%s.tmp", path);
    TEST_ASSERT_NOT_EQUAL(0, access(tmp, F_OK));
    data = read_file(path, 100, &len);
    TEST_ASSERT_NOT_NULL(data);
    TEST_ASSERT_EQUAL_size_t(5, len);
    TEST_ASSERT_EQUAL_STRING("hallo", data);
    free(data);
    TEST_ASSERT_NULL(read_file(path, 4, NULL)); /* too large */
    remove(path);
}

static void test_versions(void) {
    TEST_ASSERT_TRUE(version_valid("2.7.0"));
    TEST_ASSERT_FALSE(version_valid("2.7"));
    TEST_ASSERT_FALSE(version_valid("2.7.0-dev"));
    TEST_ASSERT_FALSE(version_valid("12345.1.1"));
    TEST_ASSERT_FALSE(version_valid(""));
    TEST_ASSERT_FALSE(version_valid(NULL));
    TEST_ASSERT_TRUE(version_newer("2.6.0", "2.7.0"));
    TEST_ASSERT_TRUE(version_newer("2.9.0", "2.10.0"));
    TEST_ASSERT_FALSE(version_newer("2.7.0", "2.7.0"));
    TEST_ASSERT_FALSE(version_newer("2.8.0", "2.7.0"));
    TEST_ASSERT_FALSE(version_newer("0.0.0-unknown", "2.7.0"));
    TEST_ASSERT_FALSE(version_newer("2.6.0", ""));
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_copy_fits);
    RUN_TEST(test_copy_truncates_ascii);
    RUN_TEST(test_copy_never_splits_utf8);
    RUN_TEST(test_copy_null_is_empty);
    RUN_TEST(test_parse_pos_int);
    RUN_TEST(test_ends_with);
    RUN_TEST(test_atomic_write_and_read);
    RUN_TEST(test_versions);
    return UNITY_END();
}
