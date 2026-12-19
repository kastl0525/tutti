/* Sync screen: progress while running, then a result with a close button. */
#include <stdio.h>

#include "app.h"
#include "ui.h"

static Rect bar(void) {
    const Layout *L = &g_app.L;
    Rect r;
    r.x = L->width / 10;
    r.w = L->width * 8 / 10;
    r.h = L->row_h / 2;
    r.y = L->height / 2;
    return r;
}

static Rect close_btn(void) {
    const Layout *L = &g_app.L;
    Rect r;
    r.w = L->width / 5;
    r.h = L->row_h * 3 / 4;
    r.x = (L->width - r.w) / 2;
    r.y = L->height / 2 + L->row_h * 2;
    return r;
}

static void draw_progress(void) {
    const Layout *L = &g_app.L;
    Rect b = bar();
    char txt[48];
    FillArea(b.x, b.y, b.w, b.h + L->row_h, WHITE);
    ui_fill_round(b.x, b.y, b.w, b.h, b.h / 2, LGRAY);
    if (g_app.sync_total > 0) {
        ui_fill_round(b.x, b.y, (int)((long)b.w * g_app.sync_done / g_app.sync_total), b.h, b.h / 2, BLACK);
        snprintf(txt, sizeof txt, "%d / %d Seiten", g_app.sync_done, g_app.sync_total);
        ui_text(F_SM, BLACK, b.x, b.y + b.h, b.w, L->row_h, txt, ALIGN_CENTER);
    }
}

void sync_view_progress(void) {
    Rect b = bar();
    draw_progress();
    PartialUpdate(b.x, b.y, b.w, b.h + g_app.L.row_h);
}

static void render(void) {
    const Layout *L = &g_app.L;
    int mid = L->height / 2;
    ui_clear();
    ui_header("Synchronisierung", g_app.sync_running ? 0 : BTN_CLOSE);
    {
        int top = L->header_h + L->margin * 2, bottom = mid - L->row_h * 3 - L->margin;
        ui_logo(L->margin, top, L->width - 2 * L->margin, bottom - top);
    }
    ui_text(F_HD, BLACK, L->margin, mid - L->row_h * 3, L->width - 2 * L->margin, L->row_h * 3 / 2,
            g_app.sync_title, ALIGN_CENTER);
    ui_text(F_SM, BLACK, L->margin * 4, mid - L->row_h * 3 / 2, L->width - 8 * L->margin, L->row_h * 3 / 2,
            g_app.sync_detail, ALIGN_CENTER);
    if (g_app.sync_running) {
        draw_progress();
    } else {
        Rect c = close_btn();
        ui_button(c.x, c.y, c.w, c.h, "Schlie\xc3\x9f" "en", 1);
    }
    FullUpdate();
}

static void close_screen(void) {
    if (!g_app.sync_running) app_show(g_app.sync_close_to);
}

static void on_key(int key) {
    if (key == KEY_HOME) close_screen();
}

static void on_tap(int x, int y) {
    Rect c = close_btn();
    if (g_app.sync_running) return;
    if (ui_header_hit(x, y) == BTN_CLOSE) { app_close(); return; }
    if (ui_in(x, y, c.x, c.y, c.w, c.h)) close_screen();
}

const View view_sync = { render, on_key, on_tap };
