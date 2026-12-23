/* March list of the current book: number and name. Without a number there is a dash as in the web UI: the
 * position would differ per part, because only marches with notes for this part are on the device. */
#include <stdio.h>

#include "app.h"
#include "ui.h"

void marches_draw(void) {
    const Book *b = app_book();
    const Layout *L = &g_app.L;
    int i;
    char num[40];

    ui_clear();
    ui_header(b ? b->name : "", BTN_CLOSE | BTN_SETTINGS | BTN_NUMPAD | BTN_BACK);
    if (!b || b->n_marches == 0) {
        ui_text(F_MD, BLACK, L->margin, L->height / 2 - L->row_h, L->width - 2 * L->margin, L->row_h,
                "Keine M\xc3\xa4rsche.", ALIGN_CENTER);
    } else {
        if (g_app.list_offset > b->n_marches - 1) g_app.list_offset = 0;
        for (i = 0; i < L->visible_rows && g_app.list_offset + i < b->n_marches; i++) {
            int idx = g_app.list_offset + i;
            const March *m = &b->marches[idx];
            snprintf(num, sizeof num, "%s", m->label[0] ? m->label : "\xe2\x80\x93");
            ui_row(i, num, m->name, 0); /* Tasten blättern nur, deshalb keine Auswahl-Markierung */
        }
    }
    if (b && b->n_marches > L->visible_rows) {
        char hint[96];
        snprintf(hint, sizeof hint, "%d\xe2\x80\x93%d von %d   \xc2\xb7   Tasten: bl\xc3\xa4ttern   \xc2\xb7   123: Direktwahl",
                 g_app.list_offset + 1,
                 g_app.list_offset + L->visible_rows < b->n_marches ? g_app.list_offset + L->visible_rows : b->n_marches,
                 b->n_marches);
        ui_footer(hint);
    } else {
        ui_footer("Antippen: \xc3\xb6" "ffnen   \xc2\xb7   123: Direktwahl");
    }
}

static void render(void) {
    marches_draw();
    FullUpdate();
}

static void on_key(int key) {
    const Book *b = app_book();
    int rows = g_app.L.visible_rows;
    if (!b) return;
    if (key == KEY_NEXT && g_app.list_offset + rows < b->n_marches) { g_app.list_offset += rows; app_render(); }
    else if (key == KEY_PREV && g_app.list_offset > 0) {
        g_app.list_offset = g_app.list_offset > rows ? g_app.list_offset - rows : 0;
        app_render();
    } else if (key == KEY_HOME) app_show(V_BOOKS);
}

static void on_tap(int x, int y) {
    const Book *b = app_book();
    int row, hit = ui_header_hit(x, y);
    if (hit == BTN_CLOSE) { app_close(); return; }
    if (hit == BTN_SETTINGS) { g_app.back_view = V_MARCHES; app_show(V_SETTINGS); return; }
    if (hit == BTN_NUMPAD) { g_app.numpad[0] = '\0'; g_app.numpad_msg[0] = '\0'; app_show(V_NUMPAD); return; }
    if (hit == BTN_BACK) { app_show(V_BOOKS); return; }
    row = ui_row_hit(y);
    if (!b || row < 0 || g_app.list_offset + row >= b->n_marches) return;
    if (nav_open(b, g_app.list_offset + row, &g_app.pos)) app_show(V_SCORE);
}

const View view_marches = { render, on_key, on_tap };
