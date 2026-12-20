#include "unity.h"
#include "offline.h"

#include <string.h>

void setUp(void) {}
void tearDown(void) {}

static DeviceInfo info_of(const char *const *ids, int n) {
    DeviceInfo d;
    int i;
    memset(&d, 0, sizeof d);
    for (i = 0; i < n; i++) strcpy(d.instruments[i], ids[i]);
    d.n_instruments = n;
    return d;
}

static void test_roundtrip(void) {
    const char *ids[] = { "Fluegelhorn_1", "Fluegelhorn_2", "Klarinette_Es" };
    DeviceInfo in = info_of(ids, 3), out;
    char buf[256];
    TEST_ASSERT_EQUAL_INT(0, assigned_format(&in, buf, sizeof buf));
    TEST_ASSERT_EQUAL_STRING("Fluegelhorn_1\nFluegelhorn_2\nKlarinette_Es\n", buf);
    TEST_ASSERT_EQUAL_INT(0, assigned_parse(buf, &out));
    TEST_ASSERT_EQUAL_INT(3, out.n_instruments);
    TEST_ASSERT_EQUAL_STRING("Klarinette_Es", out.instruments[2]);
}

static void test_parse_ignores_junk_and_crlf(void) {
    DeviceInfo out;
    TEST_ASSERT_EQUAL_INT(0, assigned_parse("Horn_1\r\n\r\nTuba_9\n../x\nHorn_2", &out));
    TEST_ASSERT_EQUAL_INT(2, out.n_instruments);
    TEST_ASSERT_EQUAL_STRING("Horn_1", out.instruments[0]);
    TEST_ASSERT_EQUAL_STRING("Horn_2", out.instruments[1]);
    TEST_ASSERT_EQUAL_INT(-1, assigned_parse(NULL, &out));
    TEST_ASSERT_EQUAL_INT(0, out.n_instruments);
}

static void test_custom_instruments_keep_their_names(void) {
    DeviceInfo in, out;
    char buf[256];
    memset(&in, 0, sizeof in);
    strcpy(in.instruments[0], "Horn_1");
    strcpy(in.instruments[1], "Eigen_3");
    strcpy(in.labels[1], "Akkordeon");
    in.n_instruments = 2;
    TEST_ASSERT_EQUAL_INT(0, assigned_format(&in, buf, sizeof buf));
    TEST_ASSERT_EQUAL_STRING("Horn_1\nEigen_3\tAkkordeon\n", buf);
    TEST_ASSERT_EQUAL_INT(0, assigned_parse(buf, &out));
    TEST_ASSERT_EQUAL_INT(2, out.n_instruments);
    TEST_ASSERT_EQUAL_STRING("Eigen_3", out.instruments[1]);
    TEST_ASSERT_EQUAL_STRING("Akkordeon", out.labels[1]);
    TEST_ASSERT_EQUAL_STRING("", out.labels[0]);
}

static void test_format_too_small_fails(void) {
    const char *ids[] = { "Fluegelhorn_1" };
    DeviceInfo in = info_of(ids, 1);
    char buf[8];
    TEST_ASSERT_EQUAL_INT(-1, assigned_format(&in, buf, sizeof buf));
}

static int has_notes(const char *id, void *ctx) {
    (void)ctx;
    return strcmp(id, "Horn_2") != 0;
}

static void test_offline_choices_only_with_local_notes(void) {
    const char *ids[] = { "Horn_1", "Horn_2", "Horn_3" };
    DeviceInfo cached = info_of(ids, 3), out;
    TEST_ASSERT_EQUAL_INT(2, offline_choices(&cached, has_notes, NULL, &out));
    TEST_ASSERT_EQUAL_STRING("Horn_1", out.instruments[0]);
    TEST_ASSERT_EQUAL_STRING("Horn_3", out.instruments[1]);
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_roundtrip);
    RUN_TEST(test_custom_instruments_keep_their_names);
    RUN_TEST(test_parse_ignores_junk_and_crlf);
    RUN_TEST(test_format_too_small_fails);
    RUN_TEST(test_offline_choices_only_with_local_notes);
    return UNITY_END();
}
