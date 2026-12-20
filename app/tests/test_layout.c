#include "unity.h"
#include "layout.h"
#include "device.h"

#include <string.h>

void setUp(void) {}
void tearDown(void) {}

static void test_era_layout_matches_v1_constants(void) {
    Layout l = layout_for(1680, 1264);
    TEST_ASSERT_EQUAL_INT(150, l.header_h);
    TEST_ASSERT_EQUAL_INT(60, l.footer_h);
    TEST_ASSERT_EQUAL_INT(95, l.row_h);
    TEST_ASSERT_EQUAL_INT(80, l.btn_r);
    TEST_ASSERT_EQUAL_INT(14, l.btn_gap);
    TEST_ASSERT_EQUAL_INT(4, l.grid_cols);
    TEST_ASSERT_EQUAL_INT(2, l.grid_rows);
    TEST_ASSERT_EQUAL_INT(150, l.pad_btn_w);
    TEST_ASSERT_EQUAL_INT(110, l.pad_btn_h);
    TEST_ASSERT_EQUAL_INT(162, l.list_top);
    TEST_ASSERT_EQUAL_INT(10, l.visible_rows);   /* (1264-60-162)/95 */
    TEST_ASSERT_EQUAL_INT(1680, l.width);
    TEST_ASSERT_EQUAL_INT(1264, l.height);
    /* eine Formensprache (Design System): kleine Ecken für Buttons/Zeilen, große für Karten/Kacheln */
    TEST_ASSERT_EQUAL_INT(12, l.radius);
    TEST_ASSERT_EQUAL_INT(20, l.radius_lg);
    TEST_ASSERT_EQUAL_INT(2, l.stroke);
}

static void test_smaller_screen_has_smaller_rows(void) {
    Layout l = layout_for(1448, 1072);
    TEST_ASSERT_TRUE(l.row_h < 95);
    TEST_ASSERT_TRUE(l.row_h > 0);
    TEST_ASSERT_TRUE(l.header_h < 150);
    TEST_ASSERT_EQUAL_INT(4, l.grid_cols);
    TEST_ASSERT_EQUAL_INT(2, l.grid_rows);
}

static void test_scaling_uses_smaller_axis(void) {
    /* width ratio 0.5, height ratio 1.0 -> scale 0.5 */
    Layout l = layout_for(840, 1264);
    TEST_ASSERT_EQUAL_INT(75, l.header_h);
    TEST_ASSERT_EQUAL_INT(48, l.row_h); /* 47.5 rounded */
}

static void test_portrait_small_has_visible_row(void) {
    Layout l = layout_for(600, 800);
    TEST_ASSERT_TRUE(l.visible_rows >= 1);
}

static void test_tiny_screen_still_one_row(void) {
    Layout l = layout_for(40, 30);
    TEST_ASSERT_TRUE(l.visible_rows >= 1);
    TEST_ASSERT_TRUE(l.row_h >= 1);
    TEST_ASSERT_TRUE(l.font_xs >= 1);
}

static void test_invalid_size_falls_back_to_reference(void) {
    Layout l = layout_for(0, -5);
    TEST_ASSERT_EQUAL_INT(1680, l.width);
    TEST_ASSERT_EQUAL_INT(95, l.row_h);
}

static void test_unknown_model_gets_era_keys(void) {
    DeviceProfile p = device_profile_for("PocketBook Unbekannt", 1448, 1072);
    TEST_ASSERT_EQUAL_INT(24, p.key_prev);
    TEST_ASSERT_EQUAL_INT(25, p.key_next);
    TEST_ASSERT_EQUAL_INT(DEVICE_KEY_HOME_DEFAULT, p.key_home);
    TEST_ASSERT_EQUAL_INT(1448, p.width);
    TEST_ASSERT_EQUAL_INT(1072, p.height);
    TEST_ASSERT_EQUAL_STRING("PocketBook Unbekannt", p.model);
}

static void test_profile_model_is_truncated_and_null_safe(void) {
    DeviceProfile p = device_profile_for("A very long model name that exceeds thirty-two bytes", 1680, 1264);
    TEST_ASSERT_EQUAL_size_t(31, strlen(p.model));
    p = device_profile_for(NULL, 1680, 1264);
    TEST_ASSERT_EQUAL_STRING("", p.model);
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_era_layout_matches_v1_constants);
    RUN_TEST(test_smaller_screen_has_smaller_rows);
    RUN_TEST(test_scaling_uses_smaller_axis);
    RUN_TEST(test_portrait_small_has_visible_row);
    RUN_TEST(test_tiny_screen_still_one_row);
    RUN_TEST(test_invalid_size_falls_back_to_reference);
    RUN_TEST(test_unknown_model_gets_era_keys);
    RUN_TEST(test_profile_model_is_truncated_and_null_safe);
    return UNITY_END();
}
