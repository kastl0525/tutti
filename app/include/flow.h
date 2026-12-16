/* What the sync button has to do next. Pure, host-tested. */
#ifndef TUTTI_FLOW_H
#define TUTTI_FLOW_H

#include "api.h"
#include "config.h"

typedef enum {
    STEP_REGISTER,          /* no token or token rejected (device deleted) */
    STEP_WAIT_ASSIGNMENT,   /* registered, admin has not assigned anything yet */
    STEP_PICK_INSTRUMENT,   /* no choice yet or choice revoked; local notes stay */
    STEP_SYNC,              /* chosen instrument is assigned */
    STEP_ERROR,             /* network/server problem: show it, keep everything */
    STEP_DONE               /* sync finished */
} SyncStep;

/* Decision after GET /api/device/me (info may be NULL unless me_result is OK). */
SyncStep flow_next(const AppConfig *cfg, const DeviceInfo *info, ApiResult me_result);

/* Decision after a sync attempt. */
SyncStep flow_after_sync(ApiResult sync_result);

#endif
