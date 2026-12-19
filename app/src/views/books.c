/* Book tiles (4 x 2 grid, paged with the hardware keys). */
#include <stdio.h>

#include "app.h"
#include "ui.h"

static int per_page(void) { return g_app.L.grid_cols * g_app.L.grid_rows; }
static int n_books(void) { return g_app.lib ? g_app.lib->n_books : 0; }
static int n_pages(void) { int n = (n_books() + per_page() - 1) / per_page(); return n < 1 ? 1 : n; }

/* Square tile i (0..per_page-1) of the current grid page holding count tiles. */
static Rect tile(int i, int count) {
    const Layout *L = &g_app.L;
    int area_w = L->width - 2 * L->grid_pad - (L->grid_cols - 1) * L->grid_gap;
    int area_h = L->height - L->header_h - L->footer_h - 2 * L->grid_pad - (L->grid_rows - 1) * L->grid_gap;
    int cell = area_w / L->grid_cols < area_h / L->grid_rows ? area_w / L->grid_cols : area_h / L->grid_rows;
    int cols = count < L->grid_cols ? count : L->grid_cols;
    int rows = (count + L->grid_cols - 1) / L->grid_cols;
    int total_w = cols * cell + (cols - 1) * L->grid_gap;
    int total_h = rows * cell + (rows - 1) * L->grid_gap;
    Rect r;
    r.w = r.h = cell;
    r.x = (L->width - total_w) / 2 + (i % L->grid_cols) * (cell + L->grid_gap);
    r.y = L->header_h + (L->height - L->header_h - L->footer_h - total_h) / 2 +
          (i / L->grid_cols) * (cell + L->grid_gap);
    return r;
}

static int count_on_page(void) {
    int first = g_app.grid_page * per_page(), c = n_books() - first;
    return c > per_page() ? per_page() : c;
}

static void render(void) {
    const Layout *L = &g_app.L;
    int i, count, first;
    char buf[48];

    if (g_app.grid_page >= n_pages()) g_app.grid_page = n_pages() - 1;
    ui_clear();
    ui_header("Marschb\xc3\xbc" "cher", BTN_CLOSE | BTN_SETTINGS);

    if (n_books() == 0) {
        ui_text(F_MD, BLACK, L->margin, L->height / 2 - L->row_h, L->width - 2 * L->margin, L->row_h,
                g_app.cfg.instrument[0] ? "Noch keine Noten auf dem Ger\xc3\xa4t."
                                        : "Noch kein Instrument gew\xc3\xa4hlt.",
                ALIGN_CENTER);
        ui_footer("Einstellungen (=) \xe2\x80\xba Jetzt synchronisieren");
        FullUpdate();
        return;
    }

    first = g_app.grid_page * per_page();
    count = count_on_page();
    for (i = 0; i < count; i++) {
        const Book *b = &g_app.lib->books[first + i];
        Rect r = tile(i, count);
        int sel = first + i == g_app.book;
        int pad = r.w / 16;
        if (sel) ui_fill_round(r.x, r.y, r.w, r.h, r.w / 12, BLACK);
        else { DrawRect(r.x, r.y, r.w, r.h, DGRAY); DrawRect(r.x + 1, r.y + 1, r.w - 2, r.h - 2, DGRAY); }
        ui_font(F_SM, sel ? WHITE : BLACK);
        DrawTextRect(r.x + pad, r.y + pad, r.w - 2 * pad, r.h - 3 * pad - L->font_xs, b->name,
                     ALIGN_CENTER | VALIGN_MIDDLE | DOTS);
        snprintf(buf, sizeof buf, "%d M\xc3\xa4rsche", b->n_marches);
        ui_text(F_XS, sel ? WHITE : DGRAY, r.x + pad, r.y + r.h - pad - L->font_xs * 3 / 2,
                r.w - 2 * pad, L->font_xs * 3 / 2, buf, ALIGN_CENTER);
    }
    if (n_pages() > 1) {
        snprintf(buf, sizeof buf, "Seite %d / %d   \xc2\xb7   Tasten: bl\xc3\xa4ttern   \xc2\xb7   Antippen: \xc3\xb6" "ffnen",
                 g_app.grid_page + 1, n_pages());
        ui_footer(buf);
    } else {
        ui_footer("Antippen: \xc3\xb6" "ffnen");
    }
    FullUpdate();
}

static void on_key(int key) {
    if (key == KEY_PREV && g_app.grid_page > 0) { g_app.grid_page--; app_render(); }
    else if (key == KEY_NEXT && g_app.grid_page < n_pages() - 1) { g_app.grid_page++; app_render(); }
}

static void on_tap(int x, int y) {
    int i, count, hit = ui_header_hit(x, y);
    if (hit == BTN_CLOSE) { app_close(); return; }
    if (hit == BTN_SETTINGS) { g_app.back_view = V_BOOKS; app_show(V_SETTINGS); return; }
    count = count_on_page();
    for (i = 0; i < count; i++) {
        Rect r = tile(i, count);
        if (ui_in(x, y, r.x, r.y, r.w, r.h)) {
            g_app.book = g_app.grid_page * per_page() + i;
            g_app.list_offset = 0;
            g_app.pos.march = 0;
            g_app.pos.page = 0;
            app_show(V_MARCHES);
            return;
        }
    }
}

const View view_books = { render, on_key, on_tap };
