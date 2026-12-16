/* Minimal app: blank screen with the version number (toolchain smoke test). */
#include <inkview.h>

#include "device.h"
#include "layout.h"

static ifont *g_font;

static void render(void) {
    DeviceProfile p = device_detect();
    Layout l = layout_for(p.width, p.height);
    if (!g_font) g_font = OpenFont("Sans", l.font_md, 1);
    ClearScreen();
    SetFont(g_font, BLACK);
    DrawTextRect(0, l.height / 2 - l.font_md, l.width, 2 * l.font_md,
                 "Tutti " TUTTI_VERSION, ALIGN_CENTER);
    FullUpdate();
}

static int handler(int type, int par1, int par2) {
    (void)par2;
    switch (type) {
    case EVT_INIT: case EVT_SHOW: case EVT_REPAINT: case EVT_FOREGROUND:
        render();
        break;
    case EVT_KEYPRESS:
        if (par1 == IV_KEY_HOME) CloseApp();
        break;
    case EVT_EXIT:
        if (g_font) CloseFont(g_font);
        g_font = NULL;
        break;
    default:
        break;
    }
    return 0;
}

int main(void) {
    InkViewMain(handler);
    return 0;
}
