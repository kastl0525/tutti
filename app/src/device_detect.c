/* Device build only: reads model and screen size from inkview. */
#include <inkview.h>

#include "device.h"

/* The host-tested defaults must equal the SDK's key codes. */
typedef char check_key_prev[(IV_KEY_PREV == DEVICE_KEY_PREV_DEFAULT) ? 1 : -1];
typedef char check_key_next[(IV_KEY_NEXT == DEVICE_KEY_NEXT_DEFAULT) ? 1 : -1];
typedef char check_key_home[(IV_KEY_HOME == DEVICE_KEY_HOME_DEFAULT) ? 1 : -1];
typedef char check_net_mask[(NET_CONNECTED == DEVICE_NET_READY_MASK) ? 1 : -1];

DeviceProfile device_detect(void) {
    SetOrientation(2); /* landscape; the Era is used sideways on a music stand */
    return device_profile_for(GetDeviceModel(), ScreenWidth(), ScreenHeight());
}
