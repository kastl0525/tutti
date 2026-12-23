#include "unity.h"
#include "config.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static char g_dir[64];
static char g_path[128];

void setUp(void) {
    strcpy(g_dir, "/tmp/tutti_cfg_XXXXXX");
    TEST_ASSERT_NOT_NULL(mkdtemp(g_dir));
    snprintf(g_path, sizeof g_path, "%s/config.ini", g_dir);
}

void tearDown(void) {
    char tmp[160];
    snprintf(tmp, sizeof tmp, "%s.tmp", g_path);
    remove(g_path);
    remove(tmp);
    rmdir(g_dir);
}

static void write_raw(const char *text) {
    FILE *f = fopen(g_path, "w");
    TEST_ASSERT_NOT_NULL(f);
    fputs(text, f);
    fclose(f);
}

static void test_defaults(void) {
    AppConfig c;
    config_defaults(&c);
    TEST_ASSERT_EQUAL_INT(5000, c.port);
    TEST_ASSERT_EQUAL_INT(50, c.brightness);
    TEST_ASSERT_EQUAL_STRING("", c.server);
    TEST_ASSERT_EQUAL_STRING("", c.token);
    TEST_ASSERT_EQUAL_STRING("", c.instrument);
}

static void test_missing_file_gives_defaults(void) {
    AppConfig c;
    memset(&c, 0x55, sizeof c);
    TEST_ASSERT_EQUAL_INT(CONFIG_MISSING, config_load(g_path, &c));
    TEST_ASSERT_EQUAL_INT(5000, c.port);
    TEST_ASSERT_EQUAL_STRING("", c.token);
}

static void test_roundtrip(void) {
    AppConfig a, b;
    config_defaults(&a);
    strcpy(a.server, "192.168.1.20");
    strcpy(a.server_name, "Probelokal");
    a.port = 5050;
    strcpy(a.token, "abc-DEF_123abc-DEF_123abc-DEF_123abc-DEF_12");
    strcpy(a.instrument, "Horn_1");
    a.brightness = 70;
    TEST_ASSERT_EQUAL_INT(0, config_save(g_path, &a));
    TEST_ASSERT_EQUAL_INT(CONFIG_OK, config_load(g_path, &b));
    TEST_ASSERT_EQUAL_STRING(a.server, b.server);
    TEST_ASSERT_EQUAL_STRING(a.server_name, b.server_name);
    TEST_ASSERT_EQUAL_INT(5050, b.port);
    TEST_ASSERT_EQUAL_STRING(a.token, b.token);
    TEST_ASSERT_EQUAL_STRING("Horn_1", b.instrument);
    TEST_ASSERT_EQUAL_INT(70, b.brightness);
}

static void test_custom_instrument_and_its_name_persist(void) {
    AppConfig a, b;
    config_defaults(&a);
    strcpy(a.instrument, "Eigen_3");
    strcpy(a.instrument_label, "Akkordeon");
    TEST_ASSERT_EQUAL_INT(0, config_save(g_path, &a));
    TEST_ASSERT_EQUAL_INT(CONFIG_OK, config_load(g_path, &b));
    TEST_ASSERT_EQUAL_STRING("Eigen_3", b.instrument);
    TEST_ASSERT_EQUAL_STRING("Akkordeon", b.instrument_label);
    write_raw("instrument=Eigen_../x\ninstrument_label=Horn\n");
    TEST_ASSERT_EQUAL_INT(CONFIG_OK, config_load(g_path, &b));
    TEST_ASSERT_EQUAL_STRING("", b.instrument);
}

static void test_crlf_and_unknown_keys(void) {
    AppConfig c;
    write_raw("# Kommentar\r\nserver=10.0.0.5\r\nfoo=bar\r\nport=6000\r\ninstrument=Bass_2\r\n");
    TEST_ASSERT_EQUAL_INT(CONFIG_OK, config_load(g_path, &c));
    TEST_ASSERT_EQUAL_STRING("10.0.0.5", c.server);
    TEST_ASSERT_EQUAL_INT(6000, c.port);
    TEST_ASSERT_EQUAL_STRING("Bass_2", c.instrument);
}

static void test_invalid_values_fall_back(void) {
    AppConfig c;
    write_raw("port=70000\nbrightness=250\ninstrument=../../etc\nserver=evil/host\n"
              "token=a b\n");
    TEST_ASSERT_EQUAL_INT(CONFIG_OK, config_load(g_path, &c));
    TEST_ASSERT_EQUAL_INT(5000, c.port);
    TEST_ASSERT_EQUAL_INT(100, c.brightness);
    TEST_ASSERT_EQUAL_STRING("", c.instrument);
    TEST_ASSERT_EQUAL_STRING("", c.server);
    TEST_ASSERT_EQUAL_STRING("", c.token);
}

static void test_port_limits(void) {
    AppConfig c;
    write_raw("port=1\n");
    config_load(g_path, &c);
    TEST_ASSERT_EQUAL_INT(1, c.port);
    write_raw("port=65535\n");
    config_load(g_path, &c);
    TEST_ASSERT_EQUAL_INT(65535, c.port);
    write_raw("port=65536\n");
    config_load(g_path, &c);
    TEST_ASSERT_EQUAL_INT(5000, c.port);
}

static void test_save_is_atomic_no_tmp_left(void) {
    AppConfig c;
    char tmp[160];
    config_defaults(&c);
    TEST_ASSERT_EQUAL_INT(0, config_save(g_path, &c));
    snprintf(tmp, sizeof tmp, "%s.tmp", g_path);
    TEST_ASSERT_NOT_EQUAL(0, access(tmp, F_OK));
}

static void test_parse_address(void) {
    char host[64];
    int port = 0;
    TEST_ASSERT_TRUE(config_parse_address("192.168.1.20", host, sizeof host, &port));
    TEST_ASSERT_EQUAL_STRING("192.168.1.20", host);
    TEST_ASSERT_EQUAL(5000, port);
    TEST_ASSERT_TRUE(config_parse_address("  notenpc.local:8080 ", host, sizeof host, &port));
    TEST_ASSERT_EQUAL_STRING("notenpc.local", host);
    TEST_ASSERT_EQUAL(8080, port);
    TEST_ASSERT_TRUE(config_parse_address("http://10.0.0.5:5000/", host, sizeof host, &port));
    TEST_ASSERT_EQUAL_STRING("10.0.0.5", host);
    TEST_ASSERT_EQUAL(5000, port);
}

static void test_parse_address_rejects(void) {
    char host[64] = "keep";
    int port = 1234;
    TEST_ASSERT_FALSE(config_parse_address("", host, sizeof host, &port));
    TEST_ASSERT_FALSE(config_parse_address("   ", host, sizeof host, &port));
    TEST_ASSERT_FALSE(config_parse_address("10.0.0.5:0", host, sizeof host, &port));
    TEST_ASSERT_FALSE(config_parse_address("10.0.0.5:70000", host, sizeof host, &port));
    TEST_ASSERT_FALSE(config_parse_address("10.0.0.5:abc", host, sizeof host, &port));
    TEST_ASSERT_FALSE(config_parse_address("bad host", host, sizeof host, &port));
    TEST_ASSERT_FALSE(config_parse_address("a/b", host, sizeof host, &port));
    TEST_ASSERT_EQUAL_STRING("keep", host);
    TEST_ASSERT_EQUAL(1234, port);
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_defaults);
    RUN_TEST(test_missing_file_gives_defaults);
    RUN_TEST(test_roundtrip);
    RUN_TEST(test_custom_instrument_and_its_name_persist);
    RUN_TEST(test_crlf_and_unknown_keys);
    RUN_TEST(test_invalid_values_fall_back);
    RUN_TEST(test_port_limits);
    RUN_TEST(test_save_is_atomic_no_tmp_left);
    RUN_TEST(test_parse_address);
    RUN_TEST(test_parse_address_rejects);
    return UNITY_END();
}
