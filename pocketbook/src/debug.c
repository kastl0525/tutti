#include <inkview.h>
#include <stdio.h>

static ifont *g_font = NULL;
static char g_msg[256] = "Druecke eine Taste...";

static int app_handler(int event, int param1, int param2) {
    (void)param2;
    if (event == EVT_INIT) {
        g_font = OpenFont("Sans", 40, 1);
        ClearScreen();
        SetFont(g_font, BLACK);
        DrawTextRect(0, 500, 1680, 60, g_msg, ALIGN_CENTER);
        FullUpdate();
    }
    if (event == EVT_KEYPRESS || event == EVT_KEYDOWN || event == EVT_KEYREPEAT) {
        snprintf(g_msg, sizeof(g_msg),
                 "Event=%d  Key=%d  UP=%d DOWN=%d HOME=%d",
                 event, param1, IV_KEY_UP, IV_KEY_DOWN, IV_KEY_HOME);
        ClearScreen();
        SetFont(g_font, BLACK);
        DrawTextRect(0, 500, 1680, 60, g_msg, ALIGN_CENTER);
        FullUpdate();
    }
    if (event == EVT_EXIT) CloseFont(g_font);
    return 0;
}

int main(void) {
    SetOrientation(2);
    InkViewMain(app_handler);
    return 0;
}
