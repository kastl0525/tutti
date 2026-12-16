#include "discovery.h"
#include "util.h"

#include <string.h>

int discovery_parse(const char *buf, size_t len, int *port, char *name, size_t name_n) {
    static const char prefix[] = "TUTTI!2 ";
    const size_t plen = sizeof prefix - 1;
    size_t i, p_end, nlen;
    int p;

    if (!buf) return -1;
    if (len >= 1 && buf[len - 1] == '\n') len--;
    if (len >= 1 && buf[len - 1] == '\r') len--;
    if (len <= plen || memcmp(buf, prefix, plen) != 0) return -1;

    for (p_end = plen; p_end < len && buf[p_end] != ' '; p_end++) {}
    if (p_end >= len) return -1;                      /* no name */
    p = parse_pos_int(buf + plen, p_end - plen, 65535);
    if (p < 0) return -1;

    nlen = len - p_end - 1;
    if (nlen < 1 || nlen > DISCOVERY_NAME_MAX || nlen >= name_n) return -1;
    for (i = p_end + 1; i < len; i++)
        if ((unsigned char)buf[i] <= 0x20 || (unsigned char)buf[i] >= 0x7f) return -1;

    *port = p;
    memcpy(name, buf + p_end + 1, nlen);
    name[nlen] = '\0';
    return 0;
}

int resolve_server(AppConfig *cfg, DiscoverFn fn, int timeout_ms) {
    char ip[64], name[DISCOVERY_NAME_MAX + 1];
    int port = 0;
    if (fn && fn(cfg->server, ip, sizeof ip, &port, name, sizeof name, timeout_ms) == 0 &&
        config_valid_server(ip) && port >= 1 && port <= 65535) {
        str_copy(cfg->server, sizeof cfg->server, ip);
        cfg->port = port;
        str_copy(cfg->server_name, sizeof cfg->server_name, name);
        return RESOLVE_FOUND;
    }
    return cfg->server[0] ? RESOLVE_STORED : RESOLVE_NONE;
}
