#include "flow.h"

SyncStep flow_next(const AppConfig *cfg, const DeviceInfo *info, ApiResult me_result) {
    if (!cfg->token[0] || me_result == API_UNAUTHORIZED) return STEP_REGISTER;
    if (me_result != API_OK || !info) return STEP_ERROR;
    if (info->n_instruments == 0) return STEP_WAIT_ASSIGNMENT;
    if (!device_info_has(info, cfg->instrument)) return STEP_PICK_INSTRUMENT;
    return STEP_SYNC;
}

SyncStep flow_after_sync(ApiResult r) {
    switch (r) {
    case API_OK:           return STEP_DONE;
    case API_FORBIDDEN:    return STEP_PICK_INSTRUMENT;
    case API_UNAUTHORIZED: return STEP_REGISTER;
    default:               return STEP_ERROR;
    }
}

int flow_pick_server(const ApiResult *results, int n_tried, int has_token, int knows_home) {
    int i, refused = SERVER_NONE;
    for (i = 0; i < n_tried; i++) {
        if (results[i] == API_UNREACHABLE) continue;
        if (results[i] != API_UNAUTHORIZED) return i;
        if (refused == SERVER_NONE) refused = i;
    }
    if (refused > 0 && has_token && knows_home) return SERVER_FOREIGN;
    return refused;
}
