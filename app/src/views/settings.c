/* Settings: brightness, instrument, server, device serial, sync. */
#include <stdio.h>
#include <string.h>

#include "api_client.h"
#include "app.h"
#include "catalog.h"
#include "config.h"
#include "instruments.h"
#include "ui.h"

#define BRIGHTNESS_STEP 10


/* Row n of the settings card list. */
static Rect row(int n) {
    const Layout *L = &g_app.L;
    Rect b;
    int h = L->row_h * 3 / 2;
    b.x = L->margin * 2;
    b.w = L->width - 4 * L->margin;
    b.h = h - L->margin;
    b.y = L->header_h + L->margin * 2 + n * h;
    return b;
}

static Rect btn_minus(void) { Rect r = row(0), b; b.w = b.h = r.h * 7 / 10; b.x = r.x + r.w * 3 / 10; b.y = r.y + (r.h - b.h) / 2; return b; }
static Rect btn_plus(void)  { Rect r = row(0), b = btn_minus(); b.x = r.x + r.w - b.w - r.w / 8; return b; }
static Rect btn_change(void) { Rect r = row(1), b; b.w = r.w / 5; b.h = r.h * 6 / 10; b.x = r.x + r.w - b.w - r.h / 4; b.y = r.y + (r.h - b.h) / 2; return b; }

static Rect btn_server(void) { Rect r = row(2), b = btn_change(); b.y = r.y + (r.h - b.h) / 2; return b; }

static void card(Rect b, const char *label) {
    const Layout *L = &g_app.L;
    ui_frame(b.x, b.y, b.w, b.h, L->radius_lg, DGRAY);
    ui_text(F_MD, BLACK, b.x + L->margin * 2, b.y, b.w * 3 / 10 - L->margin * 2, b.h, label, ALIGN_LEFT);
}

static void render(void) {
    const Layout *L = &g_app.L;
    Rect r, m = btn_minus(), p = btn_plus(), c = btn_change(), sv = btn_server();
    char buf[160];
    const char *instr = g_app.cfg.instrument[0]
                            ? instrument_label(&g_app.info, g_app.cfg.instrument, g_app.cfg.instrument_label)
                            : NULL;

    ui_clear();
    ui_header("Einstellungen", BTN_CLOSE | BTN_BACK);

    r = row(0);
    card(r, "Helligkeit");
    ui_button(m.x, m.y, m.w, m.h, "\xe2\x80\x93", 1);
    ui_button(p.x, p.y, p.w, p.h, "+", 1);
    {
        int bx = m.x + m.w + L->margin * 2, bw = p.x - bx - L->margin * 2, bh = L->margin;
        int by = r.y + (r.h - bh) / 2;
        ui_fill_round(bx, by, bw, bh, bh / 2, LGRAY);
        ui_fill_round(bx, by, bw * g_app.cfg.brightness / 100, bh, bh / 2, BLACK);
        snprintf(buf, sizeof buf, "%d %%", g_app.cfg.brightness);
        ui_text(F_SM, BLACK, p.x + p.w + L->margin, r.y, r.x + r.w - p.x - p.w - 2 * L->margin, r.h, buf, ALIGN_LEFT);
    }

    r = row(1);
    card(r, "Stimme");
    ui_text(F_MD, BLACK, r.x + r.w * 3 / 10, r.y, c.x - r.x - r.w * 3 / 10 - L->margin, r.h,
            instr ? instr : "keine gew\xc3\xa4hlt", ALIGN_LEFT);
    ui_button(c.x, c.y, c.w, c.h, "\xc3\x84ndern", 0);

    r = row(2);
    card(r, "Server");
    if (g_app.cfg.server[0])
        snprintf(buf, sizeof buf, "%s%s%s:%d%s", g_app.cfg.server_name, g_app.cfg.server_name[0] ? "  (" : "",
                 g_app.cfg.server, g_app.cfg.port, g_app.cfg.server_name[0] ? ")" : "");
    else
        snprintf(buf, sizeof buf, "wird beim Synchronisieren gesucht");
    ui_text(F_SM, BLACK, r.x + r.w * 3 / 10, r.y, sv.x - r.x - r.w * 3 / 10 - L->margin, r.h, buf, ALIGN_LEFT);
    ui_button(sv.x, sv.y, sv.w, sv.h, "Eingeben", 0);

    r = row(3);
    card(r, "Ger\xc3\xa4t");
    snprintf(buf, sizeof buf, "%s  \xc2\xb7  %s  \xc2\xb7  Tutti %s", device_serial(), g_app.dev.model, TUTTI_VERSION);
    ui_text(F_SM, BLACK, r.x + r.w * 3 / 10, r.y, r.w * 7 / 10 - L->margin, r.h, buf, ALIGN_LEFT);

    r = row(4);
    ui_box(r.x, r.y, r.w, r.h, L->radius, 1, BLACK);
    ui_text(F_MD, WHITE, r.x, r.y, r.w, r.h, "Jetzt synchronisieren  \xe2\x80\xba", ALIGN_CENTER);

    ui_footer("Antippen zum \xc3\x84ndern   \xc2\xb7   < zur\xc3\xbc" "ck");
    FullUpdate();
}

static void set_brightness(int v) {
    g_app.cfg.brightness = v < 0 ? 0 : v > 100 ? 100 : v;
    SetFrontlightState(g_app.cfg.brightness);
    app_save_config();
    app_render();
}

/* Manual server address, for networks where discovery is blocked. */
static char g_addr[96];

static void on_address(char *text) {
    char host[sizeof g_app.cfg.server];
    int port;
    if (!text || !text[0]) { app_render(); return; }  /* cancelled */
    if (!config_parse_address(text, host, sizeof host, &port)) {
        Message(ICON_WARNING, "Server",
                "Ung\xc3\xbcltige Adresse. Beispiel: 192.168.1.20 oder 192.168.1.20:5000", 5000);
        app_render();
        return;
    }
    strcpy(g_app.cfg.server, host);
    g_app.cfg.port = port;
    g_app.cfg.server_name[0] = '\0';
    app_save_config();
    app_render();
}

static void enter_address(void) {
    if (g_app.cfg.server[0])
        snprintf(g_addr, sizeof g_addr, "%s:%d", g_app.cfg.server, g_app.cfg.port);
    else
        g_addr[0] = '\0';
    OpenKeyboard("Server-Adresse (z. B. 192.168.1.20:5000)", g_addr, (int)sizeof g_addr - 1, KBD_NORMAL, on_address);
}

static void go_back(void) { app_show(g_app.back_view == V_SETTINGS ? V_BOOKS : g_app.back_view); }

static void on_key(int key) {
    if (key == KEY_HOME) go_back();
}

static void on_tap(int x, int y) {
    Rect m = btn_minus(), p = btn_plus(), c = btn_change(), sv = btn_server(), s = row(4);
    int hit = ui_header_hit(x, y);
    if (hit == BTN_CLOSE) { app_close(); return; }
    if (hit == BTN_BACK) { go_back(); return; }
    if (ui_in(x, y, m.x, m.y, m.w, m.h)) set_brightness(g_app.cfg.brightness - BRIGHTNESS_STEP);
    else if (ui_in(x, y, p.x, p.y, p.w, p.h)) set_brightness(g_app.cfg.brightness + BRIGHTNESS_STEP);
    else if (ui_in(x, y, c.x, c.y, c.w, c.h)) app_start_sync(1);  /* fresh list of assigned instruments */
    else if (ui_in(x, y, sv.x, sv.y, sv.w, sv.h)) enter_address();
    else if (ui_in(x, y, s.x, s.y, s.w, s.h)) app_start_sync(0);
}

const View view_settings = { render, on_key, on_tap };
