/* Instrument choice from the instruments the admin assigned (GET /me):
 * register list, then stimme list. Choosing saves and syncs right away.
 * Going back keeps the previous instrument and its local notes. */
#include <stdio.h>
#include <string.h>

#include "app.h"
#include "catalog.h"
#include "ui.h"

static int g_regs[16], g_n_regs, g_st[CATALOG_MAX_STIMMEN], g_n_st;

/* C99 does not convert char (*)[N] to const char (*)[N] implicitly. */
#define ASSIGNED ((const char (*)[CATALOG_ID_MAX])g_app.info.instruments)

static void refresh(void) {
    g_n_regs = catalog_filter(ASSIGNED, g_app.info.n_instruments, g_regs);
    g_n_st = g_app.pick_reg >= 0
                 ? catalog_stimmen(g_app.pick_reg, ASSIGNED, g_app.info.n_instruments, g_st)
                 : 0;
}

static void render(void) {
    const Register *regs = catalog_registers(NULL);
    const Layout *L = &g_app.L;
    char num[8];
    int i;
    refresh();
    ui_clear();
    if (g_app.pick_reg < 0) {
        ui_header("Register w\xc3\xa4hlen", BTN_CLOSE | BTN_BACK);
        for (i = 0; i < g_n_regs && i < L->visible_rows; i++) {
            snprintf(num, sizeof num, "%d", i + 1);
            ui_row(i, num, regs[g_regs[i]].name, 0);
        }
    } else {
        ui_header(regs[g_app.pick_reg].name, BTN_CLOSE | BTN_BACK);
        for (i = 0; i < g_n_st && i < L->visible_rows; i++) {
            const char *id = catalog_id_for(g_app.pick_reg, g_st[i]);
            snprintf(num, sizeof num, "%d", i + 1);
            ui_row(i, num, catalog_instruments(NULL)[catalog_find(id)].short_label,
                   id && strcmp(id, g_app.cfg.instrument) == 0);
        }
    }
    if (g_n_regs == 0)
        ui_text(F_MD, BLACK, L->margin, L->height / 2 - L->row_h, L->width - 2 * L->margin, L->row_h,
                "Keine Instrumente zugewiesen.", ALIGN_CENTER);
    ui_footer(g_app.pick_offline
                  ? "Offline: Stand vom letzten Sync, nur Instrumente mit Noten auf dem Ger\xc3\xa4t"
                  : "Nur die im Web zugewiesenen Instrumente   \xc2\xb7   Antippen: w\xc3\xa4hlen");
    FullUpdate();
}

static void choose(const char *id) {
    snprintf(g_app.cfg.instrument, sizeof g_app.cfg.instrument, "%s", id);
    app_save_config();
    app_reload_library();
    if (g_app.pick_offline) {   /* no server: just switch to the notes already here */
        g_app.pick_offline = 0;
        app_show(V_BOOKS);
        return;
    }
    app_start_sync(0);
}

static void back(void) {
    if (g_app.pick_reg >= 0 && g_n_regs > 1) { g_app.pick_reg = -1; app_render(); }
    else app_show(V_SETTINGS);
}

static void on_key(int key) {
    if (key == KEY_HOME) back();
}

static void on_tap(int x, int y) {
    int row, hit = ui_header_hit(x, y);
    if (hit == BTN_CLOSE) { app_close(); return; }
    if (hit == BTN_BACK) { back(); return; }
    refresh();
    row = ui_row_hit(y);
    if (row < 0) return;
    if (g_app.pick_reg < 0) {
        if (row >= g_n_regs) return;
        g_app.pick_reg = g_regs[row];
        refresh();
        if (g_n_st == 1) choose(catalog_id_for(g_app.pick_reg, g_st[0]));
        else app_render();
    } else if (row < g_n_st) {
        choose(catalog_id_for(g_app.pick_reg, g_st[row]));
    }
}

/* Entry point. A single assigned instrument is chosen without asking; a
 * single register skips the register list. */
void instrument_open(void) {
    g_app.pick_reg = -1;
    refresh();
    if (g_n_regs == 1) {
        g_app.pick_reg = g_regs[0];
        refresh();
        if (g_n_st == 1) { choose(catalog_id_for(g_app.pick_reg, g_st[0])); return; }
    }
    app_show(V_INSTRUMENT);
}

const View view_instrument = { render, on_key, on_tap };
