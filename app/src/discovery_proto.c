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

int discovery_add(ServerCandidate *list, int n, int max, const char *ip, int port, const char *name) {
    int i;
    if (n >= max || !config_valid_server(ip) || port < 1 || port > 65535) return n;
    for (i = 0; i < n; i++)
        if (strcmp(list[i].ip, ip) == 0 && list[i].port == port) return n;
    str_copy(list[n].ip, sizeof list[n].ip, ip);
    list[n].port = port;
    str_copy(list[n].name, sizeof list[n].name, name ? name : "");
    return n + 1;
}

int resolve_candidates(const AppConfig *cfg, DiscoverFn fn, int timeout_ms, ServerCandidate *out, int max,
                       int *found) {
    ServerCandidate heard[DISCOVERY_MAX_CANDIDATES];
    int i, n = 0, nf = 0;
    if (cfg->server[0]) n = discovery_add(out, n, max, cfg->server, cfg->port, cfg->server_name);
    if (fn) nf = fn(cfg->server[0] ? cfg->server : NULL, heard, DISCOVERY_MAX_CANDIDATES, timeout_ms);
    if (found) *found = nf;
    for (i = 0; i < nf; i++) {
        /* the stored entry gets the current name if the server announced itself under it */
        if (n > 0 && strcmp(out[0].ip, heard[i].ip) == 0 && out[0].port == heard[i].port)
            str_copy(out[0].name, sizeof out[0].name, heard[i].name);
        n = discovery_add(out, n, max, heard[i].ip, heard[i].port, heard[i].name);
    }
    return n;
}
