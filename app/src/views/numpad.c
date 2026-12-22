/* Direct selection over the march list: digits plus a/b/c for labels like
 * "31a"; other letters used in the book ("31d") get extra keys below. OK opens the march (label match first, else position). */
#include <stdio.h>
#include <string.h>

#include "app.h"
#include "ui.h"

#define PAD_COLS 3
#define PAD_KEYS 15
static const char *const k_keys[PAD_KEYS] = {
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "a", "0", "b", "c", "<=", "OK"
};

#define PAD_EXTRA_MAX 9  /* three more rows still fit on the screen */

static char g_extra[PAD_EXTRA_MAX + 1];

static int n_keys(void) {
    const Book *b = app_book();
    g_extra[0] = '\0';
    return PAD_KEYS + (b ? nav_extra_keys(b, g_extra, (int)sizeof g_extra) : 0);
}

static int n_rows(void) { return (n_keys() + PAD_COLS - 1) / PAD_COLS; }

static Rect pad_rect(void) {
    const Layout *L = &g_app.L;
    Rect r;
    r.w = PAD_COLS * (L->pad_btn_w + L->pad_gap) + L->pad_gap;
    r.h = L->font_hd * 2 + n_rows() * (L->pad_btn_h + L->pad_gap) + L->pad_gap;
    r.x = (L->width - r.w) / 2;
    r.y = (L->height - r.h) / 2;
    return r;
}

static Rect key_rect(int i) {
    const Layout *L = &g_app.L;
    Rect p = pad_rect(), r;
    r.w = L->pad_btn_w;
    r.h = L->pad_btn_h;
    r.x = p.x + L->pad_gap + (i % PAD_COLS) * (L->pad_btn_w + L->pad_gap);
    r.y = p.y + L->font_hd * 2 + L->pad_gap + (i / PAD_COLS) * (L->pad_btn_h + L->pad_gap);
    return r;
}

static void render(void) {
    const Layout *L = &g_app.L;
    Rect p = pad_rect();
    char disp[64];
    int i, n = n_keys();
    marches_draw();
    ui_fill_round(p.x - 6, p.y - 6, p.w + 12, p.h + 12, L->radius_lg + 6, BLACK);
    ui_fill_round(p.x, p.y, p.w, p.h, L->radius_lg, WHITE);
    if (g_app.numpad_msg[0]) snprintf(disp, sizeof disp, "%s", g_app.numpad_msg);
    else snprintf(disp, sizeof disp, "Nr.  %s_", g_app.numpad);
    ui_text(g_app.numpad_msg[0] ? F_SM : F_HD, BLACK, p.x + L->pad_gap, p.y, p.w - 2 * L->pad_gap,
            L->font_hd * 2, disp, ALIGN_CENTER);
    DrawLine(p.x + L->pad_gap, p.y + L->font_hd * 2 - 2, p.x + p.w - L->pad_gap, p.y + L->font_hd * 2 - 2, DGRAY);
    for (i = 0; i < n; i++) {
        Rect k = key_rect(i);
        char extra[2];
        extra[0] = i < PAD_KEYS ? '\0' : g_extra[i - PAD_KEYS];
        extra[1] = '\0';
        ui_button(k.x, k.y, k.w, k.h, i < PAD_KEYS ? k_keys[i] : extra, i == PAD_KEYS - 1);
    }
    FullUpdate();
}

static void close_pad(void) {
    g_app.numpad[0] = '\0';
    g_app.numpad_msg[0] = '\0';
    app_show(V_MARCHES);
}

static void press(int i) {
    const Book *b = app_book();
    size_t len = strlen(g_app.numpad);
    g_app.numpad_msg[0] = '\0';
    if (i < PAD_KEYS && strcmp(k_keys[i], "<=") == 0) {
        if (len) g_app.numpad[len - 1] = '\0';
    } else if (i < PAD_KEYS && strcmp(k_keys[i], "OK") == 0) {
        int m = b ? nav_by_label(b, g_app.numpad) : -1;
        if (m >= 0 && nav_open(b, m, &g_app.pos) && g_app.pos.march == m) {
            g_app.numpad[0] = '\0';
            app_show(V_SCORE);
            return;
        }
        if (len) snprintf(g_app.numpad_msg, sizeof g_app.numpad_msg, "\xe2\x80\x9e%s\xe2\x80\x9c nicht gefunden", g_app.numpad);
        g_app.numpad[0] = '\0';
    } else if (len < sizeof g_app.numpad - 1) {
        g_app.numpad[len] = i < PAD_KEYS ? k_keys[i][0] : g_extra[i - PAD_KEYS];
        g_app.numpad[len + 1] = '\0';
    }
    app_render();
}

static void on_key(int key) {
    if (key == KEY_HOME) close_pad();
}

static void on_tap(int x, int y) {
    Rect p = pad_rect();
    int i, n = n_keys();
    if (!ui_in(x, y, p.x, p.y, p.w, p.h)) { close_pad(); return; }
    for (i = 0; i < n; i++) {
        Rect k = key_rect(i);
        if (ui_in(x, y, k.x, k.y, k.w, k.h)) { press(i); return; }
    }
}

const View view_numpad = { render, on_key, on_tap };
