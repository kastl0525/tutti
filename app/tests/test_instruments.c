#include "unity.h"
#include "instruments.h"

#include <string.h>

void setUp(void) {}
void tearDown(void) {}

static void test_valid_ids(void) {
    TEST_ASSERT_TRUE(instrument_id_valid("Horn_1"));
    TEST_ASSERT_TRUE(instrument_id_valid("Klarinette_Es"));
    TEST_ASSERT_TRUE(instrument_id_valid("Eigen_1"));
    TEST_ASSERT_TRUE(instrument_id_valid("Eigen_123456789"));
    TEST_ASSERT_FALSE(instrument_id_valid("Eigen_"));
    TEST_ASSERT_FALSE(instrument_id_valid("Eigen_1a"));
    TEST_ASSERT_FALSE(instrument_id_valid("Eigen_1234567890"));
    TEST_ASSERT_FALSE(instrument_id_valid("Eigen_../x"));
    TEST_ASSERT_FALSE(instrument_id_valid("Dudelsack"));
    TEST_ASSERT_FALSE(instrument_id_valid(""));
    TEST_ASSERT_FALSE(instrument_id_valid(NULL));
}

static void test_label_lookup(void) {
    DeviceInfo d;
    memset(&d, 0, sizeof d);
    strcpy(d.instruments[0], "Eigen_3");
    strcpy(d.labels[0], "Akkordeon");
    strcpy(d.instruments[1], "Eigen_4");
    d.n_instruments = 2;
    TEST_ASSERT_EQUAL_STRING("Horn 1", instrument_label(&d, "Horn_1", NULL));
    TEST_ASSERT_EQUAL_STRING("Akkordeon", instrument_label(&d, "Eigen_3", NULL));
    TEST_ASSERT_EQUAL_STRING("Eigen_4", instrument_label(&d, "Eigen_4", NULL));          /* no name known */
    TEST_ASSERT_EQUAL_STRING("Harfe", instrument_label(&d, "Eigen_9", "Harfe"));        /* saved name */
    TEST_ASSERT_EQUAL_STRING("Eigen_9", instrument_label(NULL, "Eigen_9", ""));
}

static void test_clean_label(void) {
    char out[INSTR_LABEL_MAX];
    instrument_clean_label("Horn\t1+2\n", out, sizeof out);
    TEST_ASSERT_EQUAL_STRING("Horn 1+2", out);
    instrument_clean_label("Fl\xc3\xbcgelhorn", out, 4);  /* room for "Fl" + half of "\xc3\xbc" */
    TEST_ASSERT_EQUAL_STRING("Fl", out);
    instrument_clean_label("Fl\xc3\xbcgelhorn", out, 5);  /* complete umlaut stays */
    TEST_ASSERT_EQUAL_STRING("Fl\xc3\xbc", out);
    instrument_clean_label(NULL, out, sizeof out);
    TEST_ASSERT_EQUAL_STRING("", out);
}

static void test_custom_indices(void) {
    DeviceInfo d;
    int idx[DEVICE_MAX_INSTRUMENTS];
    memset(&d, 0, sizeof d);
    strcpy(d.instruments[0], "Horn_1");
    strcpy(d.instruments[1], "Eigen_3");
    strcpy(d.instruments[2], "Horn_2");
    strcpy(d.instruments[3], "Eigen_1");
    d.n_instruments = 4;
    TEST_ASSERT_EQUAL_INT(2, instrument_custom(&d, idx));
    TEST_ASSERT_EQUAL_INT(1, idx[0]);
    TEST_ASSERT_EQUAL_INT(3, idx[1]);
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_valid_ids);
    RUN_TEST(test_label_lookup);
    RUN_TEST(test_clean_label);
    RUN_TEST(test_custom_indices);
    return UNITY_END();
}
