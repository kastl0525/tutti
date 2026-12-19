#include "device.h"
#include "util.h"

/* Only the Era is built and tested. Another model gets its own keys here
 * (matched on p.model) once it is supported; until then it uses the Era keys. */
DeviceProfile device_profile_for(const char *model, int width, int height) {
    DeviceProfile p;
    str_copy(p.model, sizeof p.model, model);
    p.width = width;
    p.height = height;
    p.key_prev = DEVICE_KEY_PREV_DEFAULT;
    p.key_next = DEVICE_KEY_NEXT_DEFAULT;
    p.key_home = DEVICE_KEY_HOME_DEFAULT;
    return p;
}

int device_net_connected(int net_state) {
    return net_state > 0 && (net_state & DEVICE_NET_READY_MASK) != 0;
}
