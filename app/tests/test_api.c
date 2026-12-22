#include "unity.h"
#include "api.h"

#include <stdlib.h>
#include <string.h>

#include "cJSON.h"

void setUp(void) {}
void tearDown(void) {}

static void test_status_mapping(void) {
    TEST_ASSERT_EQUAL_INT(API_OK, api_result_from_status(200));
    TEST_ASSERT_EQUAL_INT(API_OK, api_result_from_status(201));
    TEST_ASSERT_EQUAL_INT(API_OK, api_result_from_status(204));
    TEST_ASSERT_EQUAL_INT(API_UNAUTHORIZED, api_result_from_status(401));
    TEST_ASSERT_EQUAL_INT(API_FORBIDDEN, api_result_from_status(403));
    TEST_ASSERT_EQUAL_INT(API_SERVER_ERROR, api_result_from_status(404));
    TEST_ASSERT_EQUAL_INT(API_SERVER_ERROR, api_result_from_status(500));
    TEST_ASSERT_EQUAL_INT(API_SERVER_ERROR, api_result_from_status(0));
}

static void test_every_result_has_german_text(void) {
    int r;
    for (r = API_OK; r <= API_SERVER_ERROR; r++) {
        TEST_ASSERT_NOT_NULL(api_result_text((ApiResult)r));
        TEST_ASSERT_TRUE(strlen(api_result_text((ApiResult)r)) > 0);
    }
    TEST_ASSERT_NOT_NULL(api_result_text((ApiResult)99));
}

static void test_parse_register(void) {
    char tok[128];
    TEST_ASSERT_EQUAL_INT(0, api_parse_register("{\"device_id\":7,\"token\":\"Abc_-123\"}", tok, sizeof tok));
    TEST_ASSERT_EQUAL_STRING("Abc_-123", tok);
    TEST_ASSERT_EQUAL_INT(-1, api_parse_register("{\"device_id\":7}", tok, sizeof tok));
    TEST_ASSERT_EQUAL_INT(-1, api_parse_register("{\"token\":\"a b\"}", tok, sizeof tok));
    TEST_ASSERT_EQUAL_INT(-1, api_parse_register("{\"token\":\"a\\r\\nX: y\"}", tok, sizeof tok));
    TEST_ASSERT_EQUAL_INT(-1, api_parse_register("nope", tok, sizeof tok));
    TEST_ASSERT_EQUAL_INT(-1, api_parse_register("{\"token\":\"toolong\"}", tok, 4));
}

static void test_parse_me(void) {
    DeviceInfo d;
    TEST_ASSERT_EQUAL_INT(0, api_parse_me(
        "{\"name\":\"Hans' Era\",\"instruments\":[\"Horn_1\",\"Dudelsack\",\"Posaune_2\",5]}", &d));
    TEST_ASSERT_EQUAL_STRING("Hans' Era", d.name);
    TEST_ASSERT_EQUAL_INT(2, d.n_instruments);
    TEST_ASSERT_EQUAL_STRING("Horn_1", d.instruments[0]);
    TEST_ASSERT_EQUAL_STRING("Posaune_2", d.instruments[1]);
    TEST_ASSERT_TRUE(device_info_has(&d, "Posaune_2"));
    TEST_ASSERT_FALSE(device_info_has(&d, "Horn_2"));
    TEST_ASSERT_FALSE(device_info_has(&d, ""));
}

static void test_parse_me_custom_instruments_with_labels(void) {
    DeviceInfo d;
    TEST_ASSERT_EQUAL_INT(0, api_parse_me(
        "{\"name\":\"x\",\"instruments\":[\"Horn_1\",\"Eigen_3\",\"Eigen_x\"],"
        "\"labels\":{\"Horn_1\":\"Horn 1\",\"Eigen_3\":\"Akkordeon\\n\"}}", &d));
    TEST_ASSERT_EQUAL_INT(2, d.n_instruments);
    TEST_ASSERT_EQUAL_STRING("Eigen_3", d.instruments[1]);
    TEST_ASSERT_EQUAL_STRING("Akkordeon", d.labels[1]);
    TEST_ASSERT_EQUAL_STRING("Horn 1", d.labels[0]);
}

static void test_parse_me_null_name_and_empty_list(void) {
    DeviceInfo d;
    TEST_ASSERT_EQUAL_INT(0, api_parse_me("{\"name\":null,\"instruments\":[]}", &d));
    TEST_ASSERT_EQUAL_STRING("", d.name);
    TEST_ASSERT_EQUAL_INT(0, d.n_instruments);
    TEST_ASSERT_EQUAL_INT(-1, api_parse_me("{\"name\":\"x\"}", &d));
    TEST_ASSERT_EQUAL_INT(-1, api_parse_me("[", &d));
}

static void test_register_body_escapes(void) {
    char *body = api_register_body("JZ4\"E\\08", "PB700");
    cJSON *j = cJSON_Parse(body);
    TEST_ASSERT_NOT_NULL(j);
    TEST_ASSERT_EQUAL_STRING("JZ4\"E\\08", cJSON_GetObjectItem(j, "serial")->valuestring);
    TEST_ASSERT_EQUAL_STRING("PB700", cJSON_GetObjectItem(j, "model")->valuestring);
    cJSON_Delete(j);
    free(body);
    body = api_register_body(NULL, NULL);
    j = cJSON_Parse(body);
    TEST_ASSERT_EQUAL_STRING("", cJSON_GetObjectItem(j, "serial")->valuestring);
    cJSON_Delete(j);
    free(body);
}

static void test_parse_me_update(void) {
    DeviceInfo d;
    TEST_ASSERT_EQUAL_INT(0, api_parse_me(
        "{\"instruments\":[],\"update\":{\"version\":\"2.7.0\",\"url\":null}}", &d));
    TEST_ASSERT_EQUAL_STRING("2.7.0", d.update_version);
    TEST_ASSERT_EQUAL_INT(0, api_parse_me(
        "{\"instruments\":[],\"update\":{\"version\":\"2.7.0; rm\"}}", &d));
    TEST_ASSERT_EQUAL_STRING("", d.update_version);
    TEST_ASSERT_EQUAL_INT(0, api_parse_me("{\"instruments\":[],\"update\":null}", &d));
    TEST_ASSERT_EQUAL_STRING("", d.update_version);
}

static void test_only_tutti_errors_count(void) {
    TEST_ASSERT_TRUE(api_is_tutti_error("{\"error\": {\"code\": \"device_unknown\", \"message\": \"x\"}}"));
    TEST_ASSERT_FALSE(api_is_tutti_error("<html>403 Forbidden</html>"));
    TEST_ASSERT_FALSE(api_is_tutti_error("{\"error\": \"no\"}"));
    TEST_ASSERT_FALSE(api_is_tutti_error(""));
    TEST_ASSERT_FALSE(api_is_tutti_error(NULL));
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_only_tutti_errors_count);
    RUN_TEST(test_status_mapping);
    RUN_TEST(test_every_result_has_german_text);
    RUN_TEST(test_parse_register);
    RUN_TEST(test_parse_me);
    RUN_TEST(test_parse_me_null_name_and_empty_list);
    RUN_TEST(test_parse_me_update);
    RUN_TEST(test_parse_me_custom_instruments_with_labels);
    RUN_TEST(test_register_body_escapes);
    return UNITY_END();
}
