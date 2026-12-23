#include "unity.h"
#include "catalog.h"

#include <string.h>

void setUp(void) {}
void tearDown(void) {}

static void test_catalog_has_ten_registers_and_thirty_instruments(void) {
    int nr = 0, ni = 0, total = 0, i;
    const Register *r = catalog_registers(&nr);
    const Instrument *ins = catalog_instruments(&ni);
    TEST_ASSERT_EQUAL_INT(10, nr);
    TEST_ASSERT_EQUAL_INT(30, ni);
    for (i = 0; i < nr; i++) total += r[i].n_stimmen;
    TEST_ASSERT_EQUAL_INT(30, total);
    TEST_ASSERT_EQUAL_STRING("Klarinette", r[0].name);
    /* angezeigt wird mit Umlaut, die ID bleibt */
    TEST_ASSERT_EQUAL_STRING("Floete", r[1].name);
    TEST_ASSERT_EQUAL_STRING("Fl\xc3\xb6te", r[1].label);
    TEST_ASSERT_EQUAL_STRING("Fl\xc3\xbcgelhorn", r[3].label);
    TEST_ASSERT_EQUAL_STRING("Es", r[0].stimmen[0]);
    TEST_ASSERT_EQUAL_STRING("Klarinette_Es", ins[0].id);
    TEST_ASSERT_EQUAL_STRING("Schlagwerk_Becken", ins[29].id);
}

static void test_find_and_id_for(void) {
    int i = catalog_find("Horn_3");
    const Instrument *ins = catalog_instruments(NULL);
    TEST_ASSERT_TRUE(i >= 0);
    TEST_ASSERT_EQUAL_STRING("Horn", catalog_registers(NULL)[ins[i].reg].name);
    TEST_ASSERT_EQUAL_STRING("Horn_3", catalog_id_for(ins[i].reg, ins[i].stimme));
    TEST_ASSERT_EQUAL_INT(-1, catalog_find("Horn_9"));
    TEST_ASSERT_EQUAL_INT(-1, catalog_find("../Horn_1"));
    TEST_ASSERT_EQUAL_INT(-1, catalog_find(""));
    TEST_ASSERT_EQUAL_INT(-1, catalog_find(NULL));
    TEST_ASSERT_NULL(catalog_id_for(99, 0));
    TEST_ASSERT_NULL(catalog_id_for(0, 7));
}

static void test_short_label_keeps_umlaut(void) {
    const Instrument *ins = catalog_instruments(NULL);
    TEST_ASSERT_EQUAL_STRING("Fl\xc3\xb6te 1", ins[catalog_find("Floete_1")].short_label);
}

static void test_filter_horn_and_posaune(void) {
    const char assigned[3][64] = { "Horn_1", "Horn_3", "Posaune_2" };
    int regs[16], n, stimmen[8], ns;
    const Register *r = catalog_registers(NULL);
    n = catalog_filter(assigned, 3, regs);
    TEST_ASSERT_EQUAL_INT(2, n);
    TEST_ASSERT_EQUAL_STRING("Horn", r[regs[0]].name);
    TEST_ASSERT_EQUAL_STRING("Posaune", r[regs[1]].name);

    ns = catalog_stimmen(regs[0], assigned, 3, stimmen);
    TEST_ASSERT_EQUAL_INT(2, ns);
    TEST_ASSERT_EQUAL_STRING("1", r[regs[0]].stimmen[stimmen[0]]);
    TEST_ASSERT_EQUAL_STRING("3", r[regs[0]].stimmen[stimmen[1]]);
}

static void test_filter_ignores_unknown_ids(void) {
    const char assigned[2][64] = { "Dudelsack_1", "Bass_2" };
    int regs[16];
    TEST_ASSERT_EQUAL_INT(1, catalog_filter(assigned, 2, regs));
    TEST_ASSERT_EQUAL_STRING("Bass", catalog_registers(NULL)[regs[0]].name);
}

static void test_filter_empty(void) {
    int regs[16], st[8];
    TEST_ASSERT_EQUAL_INT(0, catalog_filter(NULL, 0, regs));
    TEST_ASSERT_EQUAL_INT(0, catalog_stimmen(0, NULL, 0, st));
    TEST_ASSERT_EQUAL_INT(0, catalog_stimmen(-1, NULL, 0, st));
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_catalog_has_ten_registers_and_thirty_instruments);
    RUN_TEST(test_find_and_id_for);
    RUN_TEST(test_short_label_keeps_umlaut);
    RUN_TEST(test_filter_horn_and_posaune);
    RUN_TEST(test_filter_ignores_unknown_ids);
    RUN_TEST(test_filter_empty);
    return UNITY_END();
}
