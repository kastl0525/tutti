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
