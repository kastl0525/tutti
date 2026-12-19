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

/* ---- candidates ---- */
static void test_add_candidate_dedupes_and_caps(void) {
    ServerCandidate c[2];
    int n = 0;
    n = discovery_add(c, n, 2, "10.0.0.5", 5000, "PC");
    n = discovery_add(c, n, 2, "10.0.0.5", 5000, "PC");          /* duplicate */
    n = discovery_add(c, n, 2, "bad ip!", 5000, "x");            /* invalid */
    n = discovery_add(c, n, 2, "10.0.0.6", 0, "x");              /* invalid port */
    n = discovery_add(c, n, 2, "192.168.56.1", 5000, "PC");
    n = discovery_add(c, n, 2, "172.16.0.1", 5000, "PC");        /* full */
    TEST_ASSERT_EQUAL_INT(2, n);
    TEST_ASSERT_EQUAL_STRING("10.0.0.5", c[0].ip);
    TEST_ASSERT_EQUAL_STRING("PC", c[0].name);
    TEST_ASSERT_EQUAL_STRING("192.168.56.1", c[1].ip);
}

/* ---- resolve_candidates with stubs ---- */
static const char *g_hint;
static int stub_none(const char *hint, ServerCandidate *out, int max, int timeout_ms) {
    g_hint = hint;
    (void)out; (void)max; (void)timeout_ms;
    return 0;
}

/* A PC with a virtual adapter: the wrong address arrives first. */
static int stub_two(const char *hint, ServerCandidate *out, int max, int timeout_ms) {
    int n = 0;
    (void)hint; (void)timeout_ms;
    n = discovery_add(out, n, max, "192.168.56.1", 5000, "Probe");
    n = discovery_add(out, n, max, "10.0.0.20", 5000, "Probe");
    return n;
}

static void test_stored_address_comes_first_then_found_ones(void) {
    AppConfig c;
    ServerCandidate list[DISCOVERY_MAX_CANDIDATES];
    config_defaults(&c);
    strcpy(c.server, "10.0.0.20");
    strcpy(c.server_name, "Probe");
    TEST_ASSERT_EQUAL_INT(2, resolve_candidates(&c, stub_two, 100, list, DISCOVERY_MAX_CANDIDATES, NULL));
    TEST_ASSERT_EQUAL_STRING("10.0.0.20", list[0].ip);   /* last working / typed address */
    TEST_ASSERT_EQUAL_STRING("192.168.56.1", list[1].ip);
}

static void test_without_stored_address_all_found_ones_in_order(void) {
    AppConfig c;
    ServerCandidate list[DISCOVERY_MAX_CANDIDATES];
    config_defaults(&c);
    TEST_ASSERT_EQUAL_INT(2, resolve_candidates(&c, stub_two, 100, list, DISCOVERY_MAX_CANDIDATES, NULL));
    TEST_ASSERT_EQUAL_STRING("192.168.56.1", list[0].ip);
    TEST_ASSERT_EQUAL_STRING("10.0.0.20", list[1].ip);
    TEST_ASSERT_EQUAL_INT(5000, list[1].port);
}

static void test_stored_address_alone_and_asked_directly(void) {
    AppConfig c;
    ServerCandidate list[DISCOVERY_MAX_CANDIDATES];
    config_defaults(&c);
    strcpy(c.server, "10.0.0.2");
    c.port = 5050;
    TEST_ASSERT_EQUAL_INT(1, resolve_candidates(&c, stub_none, 100, list, DISCOVERY_MAX_CANDIDATES, NULL));
    TEST_ASSERT_EQUAL_STRING("10.0.0.2", g_hint);
    TEST_ASSERT_EQUAL_STRING("10.0.0.2", list[0].ip);
    TEST_ASSERT_EQUAL_INT(5050, list[0].port);
}

static void test_nothing_known_gives_no_candidates(void) {
    AppConfig c;
    ServerCandidate list[DISCOVERY_MAX_CANDIDATES];
    config_defaults(&c);
    TEST_ASSERT_EQUAL_INT(0, resolve_candidates(&c, stub_none, 100, list, DISCOVERY_MAX_CANDIDATES, NULL));
}

static void test_reports_how_many_the_search_found(void) {
    AppConfig c;
    ServerCandidate list[DISCOVERY_MAX_CANDIDATES];
    int found = -1;
    config_defaults(&c);
    strcpy(c.server, "10.0.0.48");
    resolve_candidates(&c, stub_none, 100, list, DISCOVERY_MAX_CANDIDATES, &found);
    TEST_ASSERT_EQUAL_INT(0, found);            /* only the stored address */
    strcpy(c.server, "10.0.0.20");
    resolve_candidates(&c, stub_two, 100, list, DISCOVERY_MAX_CANDIDATES, &found);
    TEST_ASSERT_EQUAL_INT(2, found);            /* includes the one equal to the stored address */
}

static void test_query_goes_to_both_ports(void) {
    TEST_ASSERT_EQUAL_INT(5001, DISCOVERY_QUERY_PORT);
    TEST_ASSERT_EQUAL_INT(47801, DISCOVERY_QUERY_PORT_ALT);
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_valid_reply);
    RUN_TEST(test_trailing_newline_tolerated);
    RUN_TEST(test_name_of_exactly_32_bytes);
    RUN_TEST(test_invalid_replies);
    RUN_TEST(test_add_candidate_dedupes_and_caps);
    RUN_TEST(test_stored_address_comes_first_then_found_ones);
    RUN_TEST(test_without_stored_address_all_found_ones_in_order);
    RUN_TEST(test_stored_address_alone_and_asked_directly);
    RUN_TEST(test_nothing_known_gives_no_candidates);
    RUN_TEST(test_reports_how_many_the_search_found);
    RUN_TEST(test_query_goes_to_both_ports);
    return UNITY_END();
}
