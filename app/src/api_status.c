#include "api.h"
#include "config.h"
#include "instruments.h"
#include "util.h"

#include <string.h>

#include "cJSON.h"

ApiResult api_result_from_status(long s) {
    if (s >= 200 && s < 300) return API_OK;
    if (s == 401) return API_UNAUTHORIZED;
    if (s == 403) return API_FORBIDDEN;
    return API_SERVER_ERROR;
}

int api_is_tutti_error(const char *body) {
    cJSON *o = body ? cJSON_Parse(body) : NULL;
    const cJSON *e = cJSON_GetObjectItemCaseSensitive(o, "error");
    int ok = cJSON_IsString(cJSON_GetObjectItemCaseSensitive(e, "code"));
    cJSON_Delete(o);
    return ok;
}

const char *api_result_text(ApiResult r) {
    switch (r) {
    case API_OK:           return "Synchronisiert";
    case API_NO_NETWORK:   return "Kein WLAN";
    case API_UNREACHABLE:  return "Server nicht erreichbar";
    case API_UNAUTHORIZED: return "Gerät ist nicht mehr angemeldet";
    case API_FORBIDDEN:    return "Stimme ist nicht mehr zugewiesen";
    case API_SERVER_ERROR: return "Fehler vom Server";
    }
    return "Unbekannter Fehler";
}

char *api_register_body(const char *serial, const char *model) {
    cJSON *o = cJSON_CreateObject();
    char *s;
    cJSON_AddStringToObject(o, "serial", serial ? serial : "");
    cJSON_AddStringToObject(o, "model", model ? model : "");
    s = cJSON_PrintUnformatted(o);
    cJSON_Delete(o);
    return s;
}

int api_parse_register(const char *json, char *token, size_t n) {
    cJSON *o = cJSON_Parse(json);
    const cJSON *t = cJSON_GetObjectItemCaseSensitive(o, "token");
    int ok = cJSON_IsString(t) && config_valid_token(t->valuestring) && strlen(t->valuestring) < n;
    if (ok) str_copy(token, n, t->valuestring);
    cJSON_Delete(o);
    return ok ? 0 : -1;
}

int api_parse_me(const char *json, DeviceInfo *info) {
    cJSON *o = cJSON_Parse(json);
    const cJSON *name, *arr, *it, *labels, *update, *ver;
    memset(info, 0, sizeof *info);
    arr = cJSON_GetObjectItemCaseSensitive(o, "instruments");
    if (!cJSON_IsObject(o) || !cJSON_IsArray(arr)) { cJSON_Delete(o); return -1; }
    name = cJSON_GetObjectItemCaseSensitive(o, "name");
    if (cJSON_IsString(name)) str_copy(info->name, sizeof info->name, name->valuestring);
    labels = cJSON_GetObjectItemCaseSensitive(o, "labels");
    update = cJSON_GetObjectItemCaseSensitive(o, "update");
    ver = cJSON_IsObject(update) ? cJSON_GetObjectItemCaseSensitive(update, "version") : NULL;
    if (cJSON_IsString(ver) && version_valid(ver->valuestring))
        str_copy(info->update_version, sizeof info->update_version, ver->valuestring);
    cJSON_ArrayForEach(it, arr) {
        const cJSON *lab;
        int k;
        if (!cJSON_IsString(it) || !instrument_id_valid(it->valuestring)) continue;
        if (info->n_instruments >= DEVICE_MAX_INSTRUMENTS) break;
        k = info->n_instruments++;
        str_copy(info->instruments[k], CATALOG_ID_MAX, it->valuestring);
        lab = cJSON_IsObject(labels) ? cJSON_GetObjectItemCaseSensitive(labels, it->valuestring) : NULL;
        if (cJSON_IsString(lab)) instrument_clean_label(lab->valuestring, info->labels[k], INSTR_LABEL_MAX);
    }
    cJSON_Delete(o);
    return 0;
}

int device_info_has(const DeviceInfo *info, const char *instrument) {
    int i;
    if (!instrument || !instrument[0]) return 0;
    for (i = 0; i < info->n_instruments; i++)
        if (strcmp(info->instruments[i], instrument) == 0) return 1;
    return 0;
}
