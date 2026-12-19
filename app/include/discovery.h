/* UDP server discovery, protocol v2 (see docs/discovery.md).
 * Client sends "TUTTI?2" to UDP 5001 and 47801 (broadcast); the server answers
 * "TUTTI!2 <port> <name>" by unicast and also announces the same string on
 * UDP 5002. discovery_parse(), discovery_add() and resolve_candidates() are host-tested;
 * discover() uses sockets (discovery_net.c). */
#ifndef TUTTI_DISCOVERY_H
#define TUTTI_DISCOVERY_H

#include <stddef.h>

#include "config.h"

#define DISCOVERY_QUERY          "TUTTI?2"
#define DISCOVERY_QUERY_PORT     5001
#define DISCOVERY_QUERY_PORT_ALT 47801  /* in case another program holds 5001 */
#define DISCOVERY_ANNOUNCE_PORT  5002
#define DISCOVERY_NAME_MAX       32
#define DISCOVERY_TIMEOUT_MS     3000

/* "TUTTI!2 <1..65535> <name>" (name 1..32 visible ASCII bytes, no spaces;
 * one trailing "\n" or "\r\n" tolerated) -> 0, else -1. */
int discovery_parse(const char *buf, size_t len, int *port, char *name, size_t name_n);

#define DISCOVERY_MAX_CANDIDATES 4
#define DISCOVERY_SETTLE_MS      700   /* keep listening after the first hit */

/* One address a server answered from. A PC with several network adapters
 * (VPN, VirtualBox, Hyper-V ...) can be heard under more than one address,
 * and not every one is reachable from the device. */
typedef struct {
    char ip[64];
    int  port;
    char name[DISCOVERY_NAME_MAX + 1];
} ServerCandidate;

/* Appends (ip, port, name) unless invalid, already listed or list full.
 * Returns the new count. */
int discovery_add(ServerCandidate *list, int n, int max, const char *ip, int port, const char *name);

/* Collects up to max candidates; returns how many. */
typedef int (*DiscoverFn)(const char *hint_ip, ServerCandidate *out, int max, int timeout_ms);

/* Sends the query to 255.255.255.255 on both query ports and, if hint_ip is a
 * valid IPv4 address (the stored server), also unicast to hint_ip; repeated every
 * second. Listens on 5002 at the same time. Stops DISCOVERY_SETTLE_MS after
 * the first valid message or at the timeout. Call only after NetConnect. */
int discover(const char *hint_ip, ServerCandidate *out, int max, int timeout_ms);

/* Addresses to try, in order: the stored one (last that worked, or typed in
 * by hand) first, then every address found by searching. Returns the count;
 * 0 means no server is known. The caller tries each until one answers.
 * found (may be NULL) receives how many addresses the search itself heard. */
int resolve_candidates(const AppConfig *cfg, DiscoverFn fn, int timeout_ms, ServerCandidate *out, int max,
                       int *found);

#endif
