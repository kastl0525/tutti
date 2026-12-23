/* HTTP side of the device API (libcurl, device build only). The caller makes
 * sure WLAN is up (NetConnect) and a server address is known. */
#ifndef TUTTI_API_CLIENT_H
#define TUTTI_API_CLIENT_H

#include "api.h"
#include "config.h"
#include "sync.h"

void api_global_init(void);

/* POST /api/device/register with serial (GetSerialNumber) and model
 * (GetDeviceModel); stores the new token in cfg (caller saves cfg). */
ApiResult api_register(AppConfig *cfg);
/* GET /api/device/me */
ApiResult api_me(const AppConfig *cfg, DeviceInfo *info);
/* GET /api/device/manifest/{instr}; *json malloc'ed on API_OK. */
ApiResult api_manifest(const AppConfig *cfg, const char *instr, char **json);
/* GET /api/device/pages/{id} into dest; sync.c passes a .part and renames it after the hash check. */
ApiResult api_page(const AppConfig *cfg, int id, const char *dest);

/* sync_run_with() over libcurl into TUTTI_DIR for cfg->instrument. */
ApiResult sync_run(const AppConfig *cfg, SyncProgressFn progress, void *progress_ctx, SyncReport *r);

/* Device serial used for registration ("" if unavailable). */
const char *device_serial(void);

#endif
