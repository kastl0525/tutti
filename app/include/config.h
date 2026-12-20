/* Device configuration (/mnt/ext1/tutti/config.ini), key=value lines.
 * Pure file I/O, host-tested. */
#ifndef TUTTI_CONFIG_H
#define TUTTI_CONFIG_H

#define TUTTI_DIR    "/mnt/ext1/tutti"
#define CONFIG_PATH  TUTTI_DIR "/config.ini"

#include <stddef.h>

typedef struct {
    char server[64];       /* IPv4 address or host name, "" = unknown */
    int  port;             /* HTTP port, default 5000 */
    char server_name[33];  /* name from discovery, display only */
    char token[128];       /* device token, "" = not registered */
    char instrument[64];   /* instrument_id_valid() id, "" = none chosen */
    char instrument_label[48]; /* name of an own part (not in the catalog), for offline display */
    int  brightness;       /* frontlight 0..100, default 50 */
} AppConfig;

enum { CONFIG_OK = 0, CONFIG_MISSING = 1, CONFIG_ERROR = -1 };

void config_defaults(AppConfig *cfg);

/* Loads path over defaults. Invalid values fall back to their default
 * (instrument must be a catalog id; server, token restricted to safe
 * characters). Returns CONFIG_OK, CONFIG_MISSING (defaults) or CONFIG_ERROR. */
int config_load(const char *path, AppConfig *cfg);

/* Writes atomically (path.tmp + rename). 0 on success. */
int config_save(const char *path, const AppConfig *cfg);

/* Validators, shared with the API client. */
int config_valid_server(const char *s);
int config_valid_token(const char *s);

/* Parses a manually typed server address: "host", "host:port", optionally
 * with "http://" and a trailing "/"; surrounding spaces are ignored.
 * Port defaults to 5000. On success fills host/port and returns 1; otherwise
 * leaves both untouched and returns 0. */
int config_parse_address(const char *in, char *host, size_t host_size, int *port);

#endif
