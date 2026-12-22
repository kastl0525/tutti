/* Device API types and the pure parts of the client (status mapping, request
 * bodies, response parsing). Host-tested; the HTTP side is api_client.h. */
#ifndef TUTTI_API_H
#define TUTTI_API_H

#include <stddef.h>

#include "catalog.h"

typedef enum {
    API_OK = 0,
    API_NO_NETWORK,    /* WLAN could not be connected */
    API_UNREACHABLE,   /* no server known, connect failed, timeout, connection lost */
    API_UNAUTHORIZED,  /* 401: token invalid or device deleted -> register again */
    API_FORBIDDEN,     /* 403: instrument not (or no longer) assigned */
    API_SERVER_ERROR   /* any other status, invalid response, hash mismatch */
} ApiResult;

#define DEVICE_MAX_INSTRUMENTS 32
#define INSTR_LABEL_MAX 48   /* bytes incl. NUL for a display name from the server */

typedef struct {
    char name[64];
    char instruments[DEVICE_MAX_INSTRUMENTS][CATALOG_ID_MAX]; /* instrument_id_valid() ids */
    char labels[DEVICE_MAX_INSTRUMENTS][INSTR_LABEL_MAX];     /* name from the server, may be "" */
    int  n_instruments;
    char update_version[16]; /* App-Version, die der Server mitbringt (x.y.z), sonst "" */
} DeviceInfo;

ApiResult api_result_from_status(long http_status);

/* 1 if body is an error of a Tutti server ({"error": {"code": ...}}), 0 for NULL or anything else. */
int api_is_tutti_error(const char *body);
/* Short German message for the sync screen. */
const char *api_result_text(ApiResult r);

/* {"serial":..., "model":...} as a malloc'ed string (caller frees). */
char *api_register_body(const char *serial, const char *model);
/* {device_id, token} -> token (validated: visible ASCII, fits n). 0 / -1. */
int api_parse_register(const char *json, char *token, size_t n);
/* {name, instruments, labels} -> info; invalid ids are ignored. 0 / -1. */
int api_parse_me(const char *json, DeviceInfo *info);
int device_info_has(const DeviceInfo *info, const char *instrument);

#endif
