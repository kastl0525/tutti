#include "unity.h"
#include "logo.h"

#include <string.h>

void setUp(void) {}
void tearDown(void) {}

static void test_decode_runs(void) {
    static const unsigned char rle[] = { 3, 0xff, 1, 0x00, 2, 0x80 };
    unsigned char out[6];
    TEST_ASSERT_EQUAL(6, logo_decode(rle, sizeof rle, out, sizeof out));
    TEST_ASSERT_EQUAL_HEX8_ARRAY(((unsigned char[]){ 0xff, 0xff, 0xff, 0x00, 0x80, 0x80 }), out, 6);
}

static void test_decode_rejects_overflow_and_odd_input(void) {
    static const unsigned char big[] = { 5, 0x00 };
    static const unsigned char odd[] = { 1, 0x00, 2 };
    static const unsigned char zero[] = { 0, 0x00 };
    unsigned char out[4];
    TEST_ASSERT_EQUAL(-1, logo_decode(big, sizeof big, out, sizeof out));
    TEST_ASSERT_EQUAL(-1, logo_decode(odd, sizeof odd, out, sizeof out));
    TEST_ASSERT_EQUAL(-1, logo_decode(zero, sizeof zero, out, sizeof out));
}

static void test_embedded_logo_is_consistent(void) {
    static unsigned char px[LOGO_W * LOGO_H];
    int i, dark = 0;
    TEST_ASSERT_EQUAL(LOGO_W * LOGO_H, logo_decode(logo_rle, logo_rle_len, px, sizeof px));
    TEST_ASSERT_EQUAL_HEX8(0xff, px[0]);           /* white corner */
    for (i = 0; i < LOGO_W * LOGO_H; i++) dark += px[i] < 0x40;
    TEST_ASSERT_TRUE(dark > LOGO_W * LOGO_H / 20); /* the letters are there */
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_decode_runs);
    RUN_TEST(test_decode_rejects_overflow_and_odd_input);
    RUN_TEST(test_embedded_logo_is_consistent);
    return UNITY_END();
}
