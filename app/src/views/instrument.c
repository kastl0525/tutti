/* Instrument choice from the instruments the admin assigned (GET /me):
 * register list, then stimme list. Choosing saves and syncs right away.
 * Going back keeps the previous instrument and its local notes. */
#include <stdio.h>
#include <string.h>

#include "app.h"
#include "catalog.h"
#include "instruments.h"
#include "ui.h"

#define REG_CUSTOM 99   /* pseudo register: the band's own parts ("Eigene Stimmen") */

static int g_regs[16], g_n_regs, g_st[CATALOG_MAX_STIMMEN], g_n_st;
static int g_cust[DEVICE_MAX_INSTRUMENTS], g_n_cust;
static int g_top;        /* first visible row; the keys page through longer lists */

/* C99 does not convert char (*)[N] to const char (*)[N] implicitly. */
#define ASSIGNED ((const char (*)[CATALOG_ID_MAX])g_app.info.instruments)

static void refresh(void) {
    g_n_regs = catalog_filter(ASSIGNED, g_app.info.n_instruments, g_regs);
    g_n_cust = instrument_custom(&g_app.info, g_cust);
    if (g_n_cust > 0) g_regs[g_n_regs++] = REG_CUSTOM;
    if (g_app.pick_reg == REG_CUSTOM) g_n_st = g_n_cust;
    else if (g_app.pick_reg >= 0) g_n_st = catalog_stimmen(g_app.pick_reg, ASSIGNED, g_app.info.n_instruments, g_st);
    else g_n_st = 0;
}

static int n_rows(void) { return g_app.pick_reg < 0 ? g_n_regs : g_n_st; }

static void open_list(int reg) { g_app.pick_reg = reg; g_top = 0; }

static const char *reg_name(int reg) {
    return reg == REG_CUSTOM ? "Eigene Stimmen" : catalog_registers(NULL)[reg].label;
}

/* Instrument id of row i in the current stimme list. */
static const char *entry_id(int i) {
    if (g_app.pick_reg == REG_CUSTOM) return g_app.info.instruments[g_cust[i]];
    return catalog_id_for(g_app.pick_reg, g_st[i]);
}

static void render(void) {
    const Layout *L = &g_app.L;
    char num[8];
    int i;
    refresh();
    ui_clear();
    if (g_app.pick_reg < 0) {
        ui_header("Register w\xc3\xa4hlen", BTN_CLOSE | BTN_BACK);
        for (i = g_top; i < g_n_regs && i - g_top < L->visible_rows; i++) {
            snprintf(num, sizeof num, "%d", i + 1);
            ui_row(i - g_top, num, reg_name(g_regs[i]), 0);
        }
    } else {
        ui_header(reg_name(g_app.pick_reg), BTN_CLOSE | BTN_BACK);
        for (i = g_top; i < g_n_st && i - g_top < L->visible_rows; i++) {
            const char *id = entry_id(i);
            snprintf(num, sizeof num, "%d", i + 1);
            ui_row(i - g_top, num, instrument_label(&g_app.info, id, NULL), id && strcmp(id, g_app.cfg.instrument) == 0);
        }
    }
    if (g_n_regs == 0)
        ui_text(F_MD, BLACK, L->margin, L->height / 2 - L->row_h, L->width - 2 * L->margin, L->row_h,
                "Keine Stimmen zugewiesen.", ALIGN_CENTER);
    if (n_rows() > L->visible_rows) {
        char hint[96];
        int last = g_top + L->visible_rows < n_rows() ? g_top + L->visible_rows : n_rows();
        snprintf(hint, sizeof hint, "%d\xe2\x80\x93%d von %d   \xc2\xb7   Tasten: bl\xc3\xa4ttern   \xc2\xb7   Antippen: w\xc3\xa4hlen",
                 g_top + 1, last, n_rows());
        ui_footer(hint);
    } else
        ui_footer(g_app.pick_offline
                  ? "Offline: Stand vom letzten Synchronisieren, nur Stimmen mit Noten auf dem Ger\xc3\xa4t"
                  : "Im Web zugewiesene Stimmen   \xc2\xb7   Antippen: w\xc3\xa4hlen");
    FullUpdate();
}

static void choose(const char *id) {
    snprintf(g_app.cfg.instrument, sizeof g_app.cfg.instrument, "%s", id);
    /* own parts: keep the name so the header shows it offline too */
    snprintf(g_app.cfg.instrument_label, sizeof g_app.cfg.instrument_label, "%s",
             catalog_find(id) >= 0 ? "" : instrument_label(&g_app.info, id, NULL));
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
    if (g_app.pick_reg >= 0 && g_n_regs > 1) { open_list(-1); app_render(); }
    else app_show(V_SETTINGS);
}

static void on_key(int key) {
    int rows = g_app.L.visible_rows;
    refresh();
    if (key == KEY_HOME) back();
    else if (key == KEY_NEXT && g_top + rows < n_rows()) { g_top += rows; app_render(); }
    else if (key == KEY_PREV && g_top > 0) { g_top = g_top > rows ? g_top - rows : 0; app_render(); }
}

static void on_tap(int x, int y) {
    int row, hit = ui_header_hit(x, y);
    if (hit == BTN_CLOSE) { app_close(); return; }
    if (hit == BTN_BACK) { back(); return; }
    refresh();
    row = ui_row_hit(y);
    if (row < 0) return;
    row += g_top;
    if (g_app.pick_reg < 0) {
        if (row >= g_n_regs) return;
        open_list(g_regs[row]);
        refresh();
        if (g_n_st == 1) choose(entry_id(0));
        else app_render();
    } else if (row < g_n_st) {
        choose(entry_id(row));
    }
}

/* Entry point. A single assigned instrument is chosen without asking; a
 * single register skips the register list. */
void instrument_open(void) {
    open_list(-1);
    refresh();
    if (g_n_regs == 1) {
        open_list(g_regs[0]);
        refresh();
        if (g_n_st == 1) { choose(entry_id(0)); return; }
    }
    app_show(V_INSTRUMENT);
}

const View view_instrument = { render, on_key, on_tap };
