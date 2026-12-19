#include "unity.h"
#include "sha256.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

void setUp(void) {}
void tearDown(void) {}

static void hex_of(const char *s, char out[65]) { sha256_hex(s, strlen(s), out); }

static void test_sha256_known_vector(void) {
    char h[65];
    hex_of("abc", h);
    TEST_ASSERT_EQUAL_STRING("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", h);
}

static void test_empty(void) {
    char h[65];
    hex_of("", h);
    TEST_ASSERT_EQUAL_STRING("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", h);
}

static void test_two_block_message(void) {
    char h[65];
    hex_of("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq", h);
    TEST_ASSERT_EQUAL_STRING("248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1", h);
}

static void test_million_a_incremental(void) {
    Sha256 c;
    unsigned char d[32];
    char chunk[1000];
    int i;
    memset(chunk, 'a', sizeof chunk);
    sha256_init(&c);
    for (i = 0; i < 1000; i++) sha256_update(&c, chunk, sizeof chunk);
    sha256_final(&c, d);
    sha256_to_hex(d, chunk);
    TEST_ASSERT_EQUAL_STRING("cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0", chunk);
}

static void test_odd_chunking_matches_one_shot(void) {
    static unsigned char buf[5000];
    Sha256 c;
    unsigned char d[32];
    char a[65], b[65];
    size_t i, off = 0, step = 1;
    for (i = 0; i < sizeof buf; i++) buf[i] = (unsigned char)(i * 31 + 7);
    sha256_hex(buf, sizeof buf, a);
    sha256_init(&c);
    while (off < sizeof buf) {
        size_t n = step < sizeof buf - off ? step : sizeof buf - off;
        sha256_update(&c, buf + off, n);
        off += n;
        step = step * 3 % 97 + 1;
    }
    sha256_final(&c, d);
    sha256_to_hex(d, b);
    TEST_ASSERT_EQUAL_STRING(a, b);
}

static void test_file(void) {
    char path[] = "/tmp/tutti_sha_XXXXXX";
    char h[65];
    int fd = mkstemp(path);
    TEST_ASSERT_TRUE(fd >= 0);
    TEST_ASSERT_EQUAL_INT(3, (int)write(fd, "abc", 3));
    close(fd);
    TEST_ASSERT_EQUAL_INT(0, sha256_file_hex(path, h));
    TEST_ASSERT_EQUAL_STRING("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", h);
    remove(path);
    TEST_ASSERT_EQUAL_INT(-1, sha256_file_hex(path, h));
}

int main(void) {
    UNITY_BEGIN();
    RUN_TEST(test_sha256_known_vector);
    RUN_TEST(test_empty);
    RUN_TEST(test_two_block_message);
    RUN_TEST(test_million_a_incremental);
    RUN_TEST(test_odd_chunking_matches_one_shot);
    RUN_TEST(test_file);
    return UNITY_END();
}
