#include "unity.h"
#include "device.h"

void setUp(void) {}
void tearDown(void) {}

/* inkview: NET_CONNECTED is the mask 0x0f00 over the *READY bits, not a value */
static void test_wifi_ready_counts_as_connected(void) {
    TEST_ASSERT_TRUE(device_net_connected(0x0002 | 0x0200)); /* NET_WIFI | NET_WIFIREADY */
    TEST_ASSERT_TRUE(device_net_connected(0x0200));
    TEST_ASSERT_TRUE(device_net_connected(0x0100));          /* NET_BTREADY */
}

static void test_not_ready_is_not_connected(void) {
    TEST_ASSERT_FALSE(device_net_connected(0));
    TEST_ASSERT_FALSE(device_net_connected(0x0002));         /* WiFi on, not connected */
    TEST_ASSERT_FALSE(device_net_connected(-1));
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_wifi_ready_counts_as_connected);
    RUN_TEST(test_not_ready_is_not_connected);
    return UNITY_END();
}
