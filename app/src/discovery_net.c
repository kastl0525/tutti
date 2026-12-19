/* Socket side of discovery (device build only). */
#include <arpa/inet.h>
#include <netinet/in.h>
#include <string.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

#include "discovery.h"
#include "util.h"

static long now_ms(void) {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return tv.tv_sec * 1000L + tv.tv_usec / 1000;
}

static void send_query(int s, const char *hint_ip) {
    static const int ports[] = { DISCOVERY_QUERY_PORT, DISCOVERY_QUERY_PORT_ALT };
    struct sockaddr_in to;
    size_t i;
    for (i = 0; i < sizeof ports / sizeof ports[0]; i++) {
        memset(&to, 0, sizeof to);
        to.sin_family = AF_INET;
        to.sin_port = htons(ports[i]);
        to.sin_addr.s_addr = htonl(INADDR_BROADCAST);
        sendto(s, DISCOVERY_QUERY, sizeof DISCOVERY_QUERY - 1, 0, (struct sockaddr *)&to, sizeof to);
        /* Hotspots often drop broadcasts from clients; ask the stored server directly too. */
        if (hint_ip && inet_pton(AF_INET, hint_ip, &to.sin_addr) == 1)
            sendto(s, DISCOVERY_QUERY, sizeof DISCOVERY_QUERY - 1, 0, (struct sockaddr *)&to, sizeof to);
    }
}

int discover(const char *hint_ip, ServerCandidate *out, int max, int timeout_ms) {
    int q = socket(AF_INET, SOCK_DGRAM, 0);   /* query; unicast reply comes back here */
    int a = socket(AF_INET, SOCK_DGRAM, 0);   /* announcements on 5002 */
    int one = 1, n = 0;
    long deadline, next_query = 0;
    struct sockaddr_in addr;

    if (timeout_ms <= 0) timeout_ms = DISCOVERY_TIMEOUT_MS;
    if (q >= 0) setsockopt(q, SOL_SOCKET, SO_BROADCAST, &one, sizeof one);
    if (a >= 0) {
        setsockopt(a, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
        memset(&addr, 0, sizeof addr);
        addr.sin_family = AF_INET;
        addr.sin_port = htons(DISCOVERY_ANNOUNCE_PORT);
        addr.sin_addr.s_addr = htonl(INADDR_ANY);
        if (bind(a, (struct sockaddr *)&addr, sizeof addr) != 0) { close(a); a = -1; }
    }
    if (q < 0 && a < 0) return 0;

    deadline = now_ms() + timeout_ms;
    for (;;) {
        long now = now_ms(), wait;
        fd_set rd;
        struct timeval tv;
        int maxfd = q > a ? q : a, s;

        if (now >= deadline) break;
        if (q >= 0 && now >= next_query) { send_query(q, hint_ip); next_query = now + 1000; }
        wait = deadline - now;
        if (q >= 0 && next_query - now < wait) wait = next_query - now;
        tv.tv_sec = wait / 1000;
        tv.tv_usec = (wait % 1000) * 1000;
        FD_ZERO(&rd);
        if (q >= 0) FD_SET(q, &rd);
        if (a >= 0) FD_SET(a, &rd);
        if (select(maxfd + 1, &rd, NULL, NULL, &tv) <= 0) continue;

        for (s = 0; s < 2; s++) {
            int fd = s == 0 ? q : a;
            char buf[128], ip[64], name[DISCOVERY_NAME_MAX + 1];
            struct sockaddr_in from;
            socklen_t fl = sizeof from;
            ssize_t len;
            int port, before = n;
            if (fd < 0 || !FD_ISSET(fd, &rd)) continue;
            len = recvfrom(fd, buf, sizeof buf, 0, (struct sockaddr *)&from, &fl);
            if (len > 0 && discovery_parse(buf, (size_t)len, &port, name, sizeof name) == 0 &&
                inet_ntop(AF_INET, &from.sin_addr, ip, sizeof ip)) {
                n = discovery_add(out, n, max, ip, port, name);
                /* first hit: listen a little longer for the same server on other adapters */
                if (before == 0 && n == 1 && now_ms() + DISCOVERY_SETTLE_MS < deadline)
                    deadline = now_ms() + DISCOVERY_SETTLE_MS;
            }
        }
        if (n >= max) break;
    }
    if (q >= 0) close(q);
    if (a >= 0) close(a);
    return n;
}
