#include "unity.h"
#include "flow.h"

#include <string.h>

static AppConfig g_cfg;
static DeviceInfo g_info;

void setUp(void) {
    config_defaults(&g_cfg);
    strcpy(g_cfg.token, "tok");
    strcpy(g_cfg.instrument, "Horn_1");
    memset(&g_info, 0, sizeof g_info);
    strcpy(g_info.instruments[0], "Horn_1");
    strcpy(g_info.instruments[1], "Posaune_2");
    g_info.n_instruments = 2;
}
void tearDown(void) {}

static void test_no_token_registers(void) {
    g_cfg.token[0] = '\0';
    TEST_ASSERT_EQUAL_INT(STEP_REGISTER, flow_next(&g_cfg, NULL, API_UNAUTHORIZED));
    TEST_ASSERT_EQUAL_INT(STEP_REGISTER, flow_next(&g_cfg, &g_info, API_OK));
}

static void test_unauthorized_registers_again(void) {
    /* deleted in the web or token renewed elsewhere */
    TEST_ASSERT_EQUAL_INT(STEP_REGISTER, flow_next(&g_cfg, &g_info, API_UNAUTHORIZED));
}

static void test_no_instruments_waits(void) {
    g_info.n_instruments = 0;
    TEST_ASSERT_EQUAL_INT(STEP_WAIT_ASSIGNMENT, flow_next(&g_cfg, &g_info, API_OK));
}

static void test_no_choice_yet_picks(void) {
    g_cfg.instrument[0] = '\0';
    TEST_ASSERT_EQUAL_INT(STEP_PICK_INSTRUMENT, flow_next(&g_cfg, &g_info, API_OK));
}

static void test_revoked_instrument_picks_without_clearing(void) {
    strcpy(g_cfg.instrument, "Trompete_1");
    TEST_ASSERT_EQUAL_INT(STEP_PICK_INSTRUMENT, flow_next(&g_cfg, &g_info, API_OK));
    /* local notes and the old choice stay until a new instrument is chosen */
    TEST_ASSERT_EQUAL_STRING("Trompete_1", g_cfg.instrument);
}

static void test_assigned_instrument_syncs(void) {
    TEST_ASSERT_EQUAL_INT(STEP_SYNC, flow_next(&g_cfg, &g_info, API_OK));
}

static void test_network_errors_stop(void) {
    TEST_ASSERT_EQUAL_INT(STEP_ERROR, flow_next(&g_cfg, &g_info, API_UNREACHABLE));
    TEST_ASSERT_EQUAL_INT(STEP_ERROR, flow_next(&g_cfg, &g_info, API_NO_NETWORK));
    TEST_ASSERT_EQUAL_INT(STEP_ERROR, flow_next(&g_cfg, &g_info, API_SERVER_ERROR));
    TEST_ASSERT_EQUAL_INT(STEP_ERROR, flow_next(&g_cfg, NULL, API_OK));
}

static void test_after_sync(void) {
    TEST_ASSERT_EQUAL_INT(STEP_DONE, flow_after_sync(API_OK));
    TEST_ASSERT_EQUAL_INT(STEP_PICK_INSTRUMENT, flow_after_sync(API_FORBIDDEN));
    TEST_ASSERT_EQUAL_INT(STEP_REGISTER, flow_after_sync(API_UNAUTHORIZED));
    TEST_ASSERT_EQUAL_INT(STEP_ERROR, flow_after_sync(API_UNREACHABLE));
}

static void test_pick_server(void) {
    const ApiResult home_only[] = {API_OK};
    const ApiResult foreign_first[] = {API_UNREACHABLE, API_UNAUTHORIZED, API_OK};
    const ApiResult home_deleted[] = {API_UNAUTHORIZED, API_UNAUTHORIZED};
    const ApiResult foreign_only[] = {API_UNREACHABLE, API_UNAUTHORIZED};
    const ApiResult none[] = {API_UNREACHABLE, API_UNREACHABLE};
    TEST_ASSERT_EQUAL_INT(0, flow_pick_server(home_only, 1, 1, 1));
    TEST_ASSERT_EQUAL_INT(2, flow_pick_server(foreign_first, 3, 1, 1)); /* home has a new address */
    TEST_ASSERT_EQUAL_INT(0, flow_pick_server(home_deleted, 2, 1, 1));
    TEST_ASSERT_EQUAL_INT(SERVER_FOREIGN, flow_pick_server(foreign_only, 2, 1, 1));
    TEST_ASSERT_EQUAL_INT(1, flow_pick_server(foreign_only, 2, 0, 1)); /* never registered */
    TEST_ASSERT_EQUAL_INT(1, flow_pick_server(foreign_only, 2, 1, 0)); /* address cleared on purpose */
    TEST_ASSERT_EQUAL_INT(SERVER_NONE, flow_pick_server(none, 2, 1, 1));
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_pick_server);
    RUN_TEST(test_no_token_registers);
    RUN_TEST(test_unauthorized_registers_again);
    RUN_TEST(test_no_instruments_waits);
    RUN_TEST(test_no_choice_yet_picks);
    RUN_TEST(test_revoked_instrument_picks_without_clearing);
    RUN_TEST(test_assigned_instrument_syncs);
    RUN_TEST(test_network_errors_stop);
    RUN_TEST(test_after_sync);
    return UNITY_END();
}
