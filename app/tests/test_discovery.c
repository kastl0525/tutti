#include "unity.h"
#include "discovery.h"

#include <string.h>

void setUp(void) {}
void tearDown(void) {}

static int parse(const char *s, int *port, char *name, size_t n) {
    return discovery_parse(s, strlen(s), port, name, n);
}

static void test_valid_reply(void) {
    int port = 0;
    char name[33];
    TEST_ASSERT_EQUAL_INT(0, parse("TUTTI!2 5000 Tutti", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(5000, port);
    TEST_ASSERT_EQUAL_STRING("Tutti", name);
    TEST_ASSERT_EQUAL_INT(0, parse("TUTTI!2 65535 Musikverein_Seeham", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(65535, port);
    TEST_ASSERT_EQUAL_STRING("Musikverein_Seeham", name);
}

static void test_trailing_newline_tolerated(void) {
    int port = 0;
    char name[33];
    TEST_ASSERT_EQUAL_INT(0, parse("TUTTI!2 5000 Tutti\r\n", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_STRING("Tutti", name);
}

static void test_name_of_exactly_32_bytes(void) {
    int port;
    char name[33];
    TEST_ASSERT_EQUAL_INT(0, parse("TUTTI!2 5000 abcdefghijklmnopqrstuvwxyz012345", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_size_t(32, strlen(name));
}

static void test_invalid_replies(void) {
    int port;
    char name[33];
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!1 5000 x", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!2 0 x", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!2 70000 x", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!2 5000", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!2 5000 ", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!2 5000 abcdefghijklmnopqrstuvwxyz0123456", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!2 5000 two words", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!2 -5 x", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!2  5000 x", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI?2", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("", &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, discovery_parse("TUTTI!2 5000 a\0b", 16, &port, name, sizeof name));
    TEST_ASSERT_EQUAL_INT(-1, parse("TUTTI!2 5000 Tutti", &port, name, 4)); /* buffer too small */
}

/* ---- resolve_server with stubs ---- */
static const char *g_hint;
static int stub_none(const char *hint, char *ip, size_t ip_n, int *port, char *name, size_t name_n, int timeout_ms) {
    g_hint = hint;
    (void)ip; (void)ip_n; (void)port; (void)name; (void)name_n; (void)timeout_ms;
    return -1;
}

static int stub_found(const char *hint, char *ip, size_t ip_n, int *port, char *name, size_t name_n, int timeout_ms) {
    (void)timeout_ms; (void)hint;
    snprintf(ip, ip_n, "192.168.43.7");
    *port = 5050;
    snprintf(name, name_n, "Hotspot");
    return 0;
}

static void test_resolve_keeps_stored_address_without_hit(void) {
    AppConfig c;
    config_defaults(&c);
    strcpy(c.server, "10.0.0.2");
    TEST_ASSERT_EQUAL_INT(RESOLVE_STORED, resolve_server(&c, stub_none, 100));
    TEST_ASSERT_EQUAL_STRING("10.0.0.2", g_hint); /* stored address is also asked directly */
    TEST_ASSERT_EQUAL_STRING("10.0.0.2", c.server);
    TEST_ASSERT_EQUAL_INT(5000, c.port);
}

static void test_resolve_takes_new_address(void) {
    AppConfig c;
    config_defaults(&c);
    strcpy(c.server, "10.0.0.2");
    TEST_ASSERT_EQUAL_INT(RESOLVE_FOUND, resolve_server(&c, stub_found, 100));
    TEST_ASSERT_EQUAL_STRING("192.168.43.7", c.server);
    TEST_ASSERT_EQUAL_INT(5050, c.port);
    TEST_ASSERT_EQUAL_STRING("Hotspot", c.server_name);
}

static void test_resolve_without_anything_fails(void) {
    AppConfig c;
    config_defaults(&c);
    TEST_ASSERT_EQUAL_INT(RESOLVE_NONE, resolve_server(&c, stub_none, 100));
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_valid_reply);
    RUN_TEST(test_trailing_newline_tolerated);
    RUN_TEST(test_name_of_exactly_32_bytes);
    RUN_TEST(test_invalid_replies);
    RUN_TEST(test_resolve_keeps_stored_address_without_hit);
    RUN_TEST(test_resolve_takes_new_address);
    RUN_TEST(test_resolve_without_anything_fails);
    return UNITY_END();
}
