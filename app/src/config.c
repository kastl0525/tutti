#include "config.h"
#include "catalog.h"
#include "instruments.h"
#include "util.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void config_defaults(AppConfig *cfg) {
    memset(cfg, 0, sizeof *cfg);
    cfg->port = 5000;
    cfg->brightness = 50;
}

/* Host name or IPv4: letters, digits, '.', '-'. Goes into a URL. */
int config_valid_server(const char *s) {
    size_t i, n = strlen(s);
    if (n == 0 || n >= sizeof(((AppConfig *)0)->server)) return 0;
    for (i = 0; i < n; i++)
        if (!isalnum((unsigned char)s[i]) && s[i] != '.' && s[i] != '-') return 0;
    return 1;
}

int config_parse_address(const char *in, char *host, size_t host_size, int *port) {
    char buf[96], *s, *end, *colon;
    long p = 5000;
    size_t n = strlen(in);

    if (n >= sizeof buf) return 0;
    memcpy(buf, in, n + 1);
    s = buf;
    while (*s == ' ') s++;
    end = s + strlen(s);
    while (end > s && end[-1] == ' ') *--end = '\0';
    if (strncmp(s, "http://", 7) == 0) s += 7;
    if (end > s && end[-1] == '/') *--end = '\0';

    colon = strchr(s, ':');
    if (colon) {
        char *stop;
        *colon = '\0';
        if (!colon[1]) return 0;
        p = strtol(colon + 1, &stop, 10);
        if (*stop || p < 1 || p > 65535) return 0;
    }
    if (!config_valid_server(s) || strlen(s) >= host_size) return 0;
    memcpy(host, s, strlen(s) + 1);
    *port = (int)p;
    return 1;
}

/* Visible ASCII without space: goes into an HTTP header. */
int config_valid_token(const char *s) {
    size_t i, n = strlen(s);
    if (n == 0 || n >= sizeof(((AppConfig *)0)->token)) return 0;
    for (i = 0; i < n; i++)
        if (s[i] <= 0x20 || s[i] >= 0x7f) return 0;
    return 1;
}

static void chomp(char *s) {
    size_t n = strlen(s);
    while (n > 0 && (s[n - 1] == '\n' || s[n - 1] == '\r' || s[n - 1] == ' ' || s[n - 1] == '\t'))
        s[--n] = '\0';
}

static int to_int(const char *v, int *out) {
    char *end;
    long x = strtol(v, &end, 10);
    if (end == v || *end != '\0' || x < -100000 || x > 100000) return 0;
    *out = (int)x;
    return 1;
}

int config_load(const char *path, AppConfig *cfg) {
    FILE *f;
    char line[512];
    int x;

    config_defaults(cfg);
    f = fopen(path, "r");
    if (!f) return CONFIG_MISSING;
    while (fgets(line, sizeof line, f)) {
        char *eq, *key = line, *val;
        chomp(line);
        if (line[0] == '#' || line[0] == '\0') continue;
        eq = strchr(line, '=');
        if (!eq) continue;
        *eq = '\0';
        val = eq + 1;
        if (strcmp(key, "server") == 0) {
            if (config_valid_server(val)) str_copy(cfg->server, sizeof cfg->server, val);
        } else if (strcmp(key, "server_name") == 0) {
            str_copy(cfg->server_name, sizeof cfg->server_name, val);
        } else if (strcmp(key, "port") == 0) {
            if (to_int(val, &x) && x >= 1 && x <= 65535) cfg->port = x;
        } else if (strcmp(key, "token") == 0) {
            if (config_valid_token(val)) str_copy(cfg->token, sizeof cfg->token, val);
        } else if (strcmp(key, "instrument") == 0) {
            if (instrument_id_valid(val)) str_copy(cfg->instrument, sizeof cfg->instrument, val);
        } else if (strcmp(key, "instrument_label") == 0) {
            instrument_clean_label(val, cfg->instrument_label, sizeof cfg->instrument_label);
        } else if (strcmp(key, "brightness") == 0) {
            if (to_int(val, &x)) cfg->brightness = x < 0 ? 0 : x > 100 ? 100 : x;
        }
    }
    fclose(f);
    return CONFIG_OK;
}

int config_save(const char *path, const AppConfig *cfg) {
    char buf[600];
    int n = snprintf(buf, sizeof buf,
                     "server=%s\nport=%d\nserver_name=%s\ntoken=%s\ninstrument=%s\ninstrument_label=%s\n"
                     "brightness=%d\n",
                     cfg->server, cfg->port, cfg->server_name, cfg->token, cfg->instrument,
                     cfg->instrument_label, cfg->brightness);
    if (n < 0 || n >= (int)sizeof buf) return -1;
    return write_file_atomic(path, buf, (size_t)n);
}
