/* Full-screen page. Left half / prev key: back, right half / next key:
 * forward, across march boundaries. Footer tap or home key: march list. */
#include <stdio.h>

#include "app.h"
#include "ui.h"

static ibitmap *page_bitmap(const Book *b, NavPos p) {
    char path[160];
    int id;
    if (p.march < 0 || p.march >= b->n_marches || p.page < 0 || p.page >= b->marches[p.march].n_pages)
        return NULL;
    id = b->marches[p.march].page_ids[p.page];
    if (page_path(g_app.cfg.instrument, id, path, sizeof path) != 0) return NULL;
    return ic_get(&g_app.cache, id, path);
}

static void render(void) {
    const Book *b = app_book();
    const Layout *L = &g_app.L;
    int img_h = L->height - L->footer_h;
    char info[220];
    ibitmap *bmp;
    const March *m;

    if (!b || g_app.pos.march >= b->n_marches) { app_show(V_MARCHES); return; }
    m = &b->marches[g_app.pos.march];
    ui_clear();
    bmp = page_bitmap(b, g_app.pos);
    if (bmp) {
        Rect r = fit_rect(bmp->width, bmp->height, L->width, img_h);
        StretchBitmap(r.x, r.y, r.w, r.h, bmp, 0);
    } else {
        ui_text(F_MD, BLACK, 0, img_h / 2 - L->row_h, L->width, L->row_h,
                "Seite fehlt \xe2\x80\x93 bitte synchronisieren.", ALIGN_CENTER);
    }
    snprintf(info, sizeof info, "\xe2\x80\xb9   %s%s%s   \xc2\xb7   Seite %d / %d   \xe2\x80\xba",
             m->label, m->label[0] ? "  " : "", m->name, g_app.pos.page + 1, m->n_pages);
    ui_footer(info);
    FullUpdate();

    /* warm the cache for the neighbours while the reader looks at this page */
    {
        NavPos n = g_app.pos, p = g_app.pos;
        if (nav_next(b, &n)) page_bitmap(b, n);
        if (nav_prev(b, &p)) page_bitmap(b, p);
    }
}

static void move(int forward) {
    const Book *b = app_book();
    if (b && (forward ? nav_next(b, &g_app.pos) : nav_prev(b, &g_app.pos))) app_render();
}

static void back_to_list(void) {
    int rows = g_app.L.visible_rows;
    g_app.list_offset = (g_app.pos.march / rows) * rows;
    app_show(V_MARCHES);
}

static void on_key(int key) {
    if (key == KEY_NEXT) move(1);
    else if (key == KEY_PREV) move(0);
    else if (key == KEY_HOME) back_to_list();
}

static void on_tap(int x, int y) {
    if (y >= g_app.L.height - g_app.L.footer_h) back_to_list();
    else move(x >= g_app.L.width / 2);
}

const View view_score = { render, on_key, on_tap };
