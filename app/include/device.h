/* Device profile: everything model-specific (screen size, hardware keys).
 * device_profile_for() is pure and host-tested; device_detect() asks inkview
 * and lives in device_detect.c (device build only). Only the Era (U700) is
 * built and tested; other models fall back to the Era keys. */
#ifndef TUTTI_DEVICE_H
#define TUTTI_DEVICE_H

/* Era hardware keys (inkview: IV_KEY_PREV 0x18, IV_KEY_NEXT 0x19, IV_KEY_HOME 0x1a). */
#define DEVICE_KEY_PREV_DEFAULT 24
#define DEVICE_KEY_NEXT_DEFAULT 25
#define DEVICE_KEY_HOME_DEFAULT 26

typedef struct {
    char model[32];
    int width, height;
    int key_prev, key_next, key_home;
} DeviceProfile;

/* Profile for a model name (may be NULL) at the given screen size. */
DeviceProfile device_profile_for(const char *model, int width, int height);

/* Device build only: model via GetDeviceModel(), size after SetOrientation(2). */
DeviceProfile device_detect(void);

/* State from inkview GetNetState(): a bit set. NET_CONNECTED (0x0f00) is the
 * mask of the *READY bits, so "connected" means any of them is set. */
#define DEVICE_NET_READY_MASK 0x0f00
int device_net_connected(int net_state);

#endif
