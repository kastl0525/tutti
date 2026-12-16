/* UDP server discovery, protocol v2 (see docs/discovery.md).
 * Client sends "TUTTI?2" to UDP 5001 (broadcast); the server answers
 * "TUTTI!2 <port> <name>" by unicast and also announces the same string on
 * UDP 5002. discovery_parse() and resolve_server() are host-tested;
 * discover() uses sockets (discovery_net.c). */
#ifndef TUTTI_DISCOVERY_H
#define TUTTI_DISCOVERY_H

#include <stddef.h>

#include "config.h"

#define DISCOVERY_QUERY          "TUTTI?2"
#define DISCOVERY_QUERY_PORT     5001
#define DISCOVERY_ANNOUNCE_PORT  5002
#define DISCOVERY_NAME_MAX       32
#define DISCOVERY_TIMEOUT_MS     3000

/* "TUTTI!2 <1..65535> <name>" (name 1..32 visible ASCII bytes, no spaces;
 * one trailing "\n" or "\r\n" tolerated) -> 0, else -1. */
int discovery_parse(const char *buf, size_t len, int *port, char *name, size_t name_n);

typedef int (*DiscoverFn)(const char *hint_ip, char *ip, size_t ip_n, int *port,
                          char *name, size_t name_n, int timeout_ms);

/* Sends the query to 255.255.255.255:5001 and, if hint_ip is a valid IPv4
 * address (the stored server), also unicast to hint_ip:5001; repeated every
 * second. Listens on 5002 at the same time; the first valid message wins.
 * 0 on success. Call only after NetConnect. */
int discover(const char *hint_ip, char *ip, size_t ip_n, int *port, char *name, size_t name_n,
             int timeout_ms);

enum { RESOLVE_NONE = -1, RESOLVE_STORED = 0, RESOLVE_FOUND = 1 };

/* Always searches first; a hit replaces server/port/server_name in cfg
 * (caller saves cfg). Without a hit the stored address is kept.
 * RESOLVE_FOUND / RESOLVE_STORED when a server is known, else RESOLVE_NONE. */
int resolve_server(AppConfig *cfg, DiscoverFn fn, int timeout_ms);

#endif
