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

/* Which server to use. results[i] is the /me answer of candidate i; n_tried of them were asked.
 * knows_home: candidate 0 is the stored server. A device that has a token may register again only
 * where it belongs: another band's Tutti in the same WLAN must not replace the registration at home. */
enum { SERVER_NONE = -1, SERVER_FOREIGN = -2 };
int flow_pick_server(const ApiResult *results, int n_tried, int has_token, int knows_home);

#endif
