/* Tutti for PocketBook: event loop, app state, sync orchestration. */
#include <inkview.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "api_client.h"
#include "app.h"
#include "discovery.h"
#include "device.h"
#include "flow.h"
#include "offline.h"
#include "catalog.h"
#include "instruments.h"
#include "ui.h"
#include "util.h"

App g_app;
static Manifest g_lib;  /* ~4.6 MB, static on purpose */

static const View *const k_views[V_COUNT] = {
    &view_books, &view_marches, &view_score, &view_settings,
    &view_numpad, &view_instrument, &view_sync
};

/* ---- app helpers ------------------------------------------------------ */

void app_render(void) { k_views[g_app.view]->render(); }

void app_show(ViewId v) {
    g_app.view = v;
    app_render();
}

void app_save_config(void) {
    mkdirs(TUTTI_DIR);
    config_save(CONFIG_PATH, &g_app.cfg);
}

const Book *app_book(void) {
    if (!g_app.lib || g_app.book < 0 || g_app.book >= g_app.lib->n_books) return NULL;
    return &g_app.lib->books[g_app.book];
}

void app_reload_library(void) {
    char path[128];
    ic_clear(&g_app.cache);
    g_lib.n_books = 0;
    if (manifest_path(TUTTI_DIR, g_app.cfg.instrument, path, sizeof path) == 0)
        manifest_load(path, &g_lib);
    g_app.lib = &g_lib;
    if (g_app.book >= g_lib.n_books) g_app.book = 0;
    if (g_app.grid_page * g_app.L.grid_cols * g_app.L.grid_rows >= g_lib.n_books) g_app.grid_page = 0;
    g_app.pos.march = g_app.pos.page = 0;
    g_app.list_offset = 0;
}

void app_close(void) { CloseApp(); }  /* cleanup happens in EVT_EXIT */

static void refresh_geometry(void) {
    SetPanelType(PANEL_DISABLED);
    SetShowPanelReader(0);
    g_app.dev = device_detect();
    g_app.L = layout_for(g_app.dev.width, g_app.dev.height);
}

/* ---- sync ------------------------------------------------------------- */

static void sync_status(const char *title, const char *detail) {
    snprintf(g_app.sync_title, sizeof g_app.sync_title, "%s", title);
    snprintf(g_app.sync_detail, sizeof g_app.sync_detail, "%s", detail ? detail : "");
    app_show(V_SYNC);
}

static void sync_finish(const char *title, const char *detail, ViewId close_to) {
    g_app.sync_running = 0;
    g_app.sync_close_to = close_to;
    sync_status(title, detail);
}

static void on_progress(void *ctx, int done, int total) {
    (void)ctx;
    g_app.sync_done = done;
    g_app.sync_total = total;
    if (g_app.view == V_SYNC) sync_view_progress();
}

static int wlan_up(void) {
    int i, rc;
    if (device_net_connected(GetNetState())) return 1;
    rc = NetConnect(NULL);
    /* hotspots need a moment after NetConnect before UDP works (v1 finding) */
    for (i = 0; i < 10 && !device_net_connected(GetNetState()); i++) usleep(500000);
    return device_net_connected(GetNetState()) || rc == NET_OK;
}

/* An own part may have been renamed in the web: keep the saved name current. */
static void refresh_instrument_label(void) {
    const char *now;
    if (!g_app.cfg.instrument[0] || catalog_find(g_app.cfg.instrument) >= 0) return;
    now = instrument_label(&g_app.info, g_app.cfg.instrument, g_app.cfg.instrument_label);
    if (strcmp(now, g_app.cfg.instrument) == 0 || strcmp(now, g_app.cfg.instrument_label) == 0) return;
    snprintf(g_app.cfg.instrument_label, sizeof g_app.cfg.instrument_label, "%s", now);
    app_save_config();
}

static void report_done(const SyncReport *r) {
    char detail[360], update[160] = "";
    if (g_app.info_valid && version_newer(TUTTI_VERSION, g_app.info.update_version))
        snprintf(update, sizeof update,
                 "   \xc2\xb7   Neue App-Version %s: im Web unter \xe2\x80\x9eMusiker\xe2\x80\x9c per USB installieren",
                 g_app.info.update_version);
    snprintf(detail, sizeof detail, "%d neu   \xc2\xb7   %d unver\xc3\xa4ndert   \xc2\xb7   %d entfernt%s%s",
             r->downloaded, r->unchanged, r->removed,
             r->dropped ? "   \xc2\xb7   Hinweis: nicht alle Eintr\xc3\xa4ge passen aufs Ger\xc3\xa4t" : "", update);
    sync_finish(api_result_text(API_OK), detail, V_BOOKS);
}

static void wait_for_assignment(int reregistered) {
    char detail[200];
    snprintf(detail, sizeof detail,
             "%sIm Web unter \xe2\x80\x9eMusiker\xe2\x80\x9c dieses Ger\xc3\xa4t einem Musiker zuordnen, dann erneut synchronisieren.   "
             "Seriennummer: %s",
             reregistered ? "Das Ger\xc3\xa4t wurde neu angemeldet. " : "", device_serial());
    sync_finish("Wartet auf Stimmen", detail, V_SETTINGS);
}

static void sync_error(ApiResult r, const char *extra) {
    sync_finish(api_result_text(r), extra, V_SETTINGS);
}

/* ---- offline instrument choice --------------------------------------- */

static void save_assigned(const DeviceInfo *info) {
    char buf[DEVICE_MAX_INSTRUMENTS * CATALOG_ID_MAX];
    if (assigned_format(info, buf, sizeof buf) == 0)
        write_file_atomic(ASSIGNED_PATH, buf, strlen(buf));
}

static int has_local_notes(const char *id, void *ctx) {
    char path[128];
    (void)ctx;
    return manifest_path(TUTTI_DIR, id, path, sizeof path) == 0 && access(path, R_OK) == 0;
}

/* No server: offer the last known assignment, limited to instruments whose
 * notes are already on the device. Returns 1 if the choice was opened. */
static int offline_pick(void) {
    DeviceInfo cached;
    char *text = read_file(ASSIGNED_PATH, 64 * 1024, NULL);
    int ok = assigned_parse(text, &cached) == 0;
    free(text);
    if (!ok || offline_choices(&cached, has_local_notes, NULL, &g_app.info) == 0) return 0;
    g_app.info_valid = 1;
    g_app.pick_offline = 1;
    g_app.sync_running = 0;
    instrument_open();
    return 1;
}

/* want_pick: show the instrument choice even if the current one is fine. */
void app_start_sync(int want_pick) {
    static int depth;   /* choose -> sync -> 403 -> choose ... must end */
    SyncReport rep;
    ApiResult r;
    int attempt, registered = 0, had_token = g_app.cfg.token[0] != '\0';

    if (g_app.sync_running) return;
    if (depth > 2) { sync_error(API_FORBIDDEN, "Stimmen werden gerade ge\xc3\xa4ndert. Erneut synchronisieren."); return; }
    depth++;
    g_app.sync_running = 1;
    g_app.sync_done = g_app.sync_total = 0;
    sync_status("WLAN wird verbunden \xe2\x80\xa6", NULL);
    g_app.pick_offline = 0;
    if (!wlan_up()) {
        if (want_pick && offline_pick()) goto out;
        sync_error(API_NO_NETWORK, "WLAN einschalten und erneut versuchen.");
        goto out;
    }

    sync_status("Server wird gesucht \xe2\x80\xa6", NULL);
    {
        ServerCandidate cand[DISCOVERY_MAX_CANDIDATES];
        ApiResult answers[DISCOVERY_MAX_CANDIDATES];
        const AppConfig home = g_app.cfg;
        int i, pick, found = 0;
        int n = resolve_candidates(&g_app.cfg, discover, DISCOVERY_TIMEOUT_MS, cand, DISCOVERY_MAX_CANDIDATES, &found);
        if (n == 0) {
            if (want_pick && offline_pick()) goto out;
            sync_error(API_UNREACHABLE, "Kein Tutti-Server im WLAN gefunden. L\xc3\xa4uft Tutti am PC?");
            goto out;
        }
        if (found == 0) {
            char note[120];
            snprintf(note, sizeof note, "Suche ohne Treffer \xe2\x80\x93 gespeicherte Adresse %s wird verwendet", cand[0].ip);
            sync_status("Verbindung zum Server \xe2\x80\xa6", note);
        } else {
            sync_status("Verbindung zum Server \xe2\x80\xa6", NULL);
        }
        api_global_init();
        /* A PC with several adapters answers under several addresses; take the first that knows us. */
        for (i = 0; i < n; i++) {
            str_copy(g_app.cfg.server, sizeof g_app.cfg.server, cand[i].ip);
            g_app.cfg.port = cand[i].port;
            str_copy(g_app.cfg.server_name, sizeof g_app.cfg.server_name, cand[i].name);
            answers[i] = r = api_me(&g_app.cfg, &g_app.info);
            if (r != API_UNREACHABLE && (r != API_UNAUTHORIZED || !home.token[0])) { i++; break; }
        }
        pick = flow_pick_server(answers, i, home.token[0] != '\0', home.server[0] != '\0');
        if (pick == SERVER_FOREIGN) {
            g_app.cfg = home;
            if (want_pick && offline_pick()) goto out;
            sync_error(API_UNAUTHORIZED, "Anderer Tutti-Server im WLAN. Zum Wechseln seine Adresse in den Einstellungen eingeben.");
            goto out;
        }
        if (pick == SERVER_NONE) {
            char detail[160];
            g_app.cfg = home;
            if (want_pick && offline_pick()) goto out;
            snprintf(detail, sizeof detail, "%sVersucht: %s%s. Firewall am PC pr\xc3\xbc" "fen (Port %d) oder Adresse in den Einstellungen eingeben.",
                     found == 0 ? "Suche ohne Treffer. " : "", cand[0].ip, n > 1 ? " und weitere" : "", cand[0].port);
            sync_error(API_UNREACHABLE, detail);
            goto out;
        }
        str_copy(g_app.cfg.server, sizeof g_app.cfg.server, cand[pick].ip);
        g_app.cfg.port = cand[pick].port;
        str_copy(g_app.cfg.server_name, sizeof g_app.cfg.server_name, cand[pick].name);
    }
    app_save_config();

    for (attempt = 0; attempt < 4; attempt++) {
        SyncStep step;
        r = api_me(&g_app.cfg, &g_app.info);
        g_app.info_valid = r == API_OK;
        if (r == API_OK) {
            save_assigned(&g_app.info);
            refresh_instrument_label();
        }
        step = flow_next(&g_app.cfg, &g_app.info, r);

        if (step == STEP_REGISTER) {
            if (registered) { sync_error(API_UNAUTHORIZED, "Server lehnt die Anmeldung ab."); goto out; }
            sync_status("Ger\xc3\xa4t wird angemeldet \xe2\x80\xa6", NULL);
            r = api_register(&g_app.cfg);
            if (r != API_OK) { sync_error(r, NULL); goto out; }
            registered = 1;
            app_save_config();
            continue;
        }
        if (step == STEP_WAIT_ASSIGNMENT) { wait_for_assignment(registered && had_token); goto out; }
        if (step == STEP_ERROR) {
            if (want_pick && (r == API_NO_NETWORK || r == API_UNREACHABLE) && offline_pick()) goto out;
            sync_error(r, NULL);
            goto out;
        }
        if (step == STEP_PICK_INSTRUMENT || want_pick) {
            g_app.sync_running = 0;
            instrument_open();
            goto out;
        }

        sync_status("Noten werden geladen \xe2\x80\xa6", NULL);
        r = sync_run(&g_app.cfg, on_progress, NULL, &rep);
        app_reload_library();
        switch (flow_after_sync(r)) {
        case STEP_DONE:
            report_done(&rep);
            goto out;
        case STEP_PICK_INSTRUMENT:      /* revoked between /me and manifest */
            continue;
        case STEP_REGISTER:             /* deleted meanwhile */
            g_app.cfg.token[0] = '\0';
            continue;
        default:
            sync_error(r, rep.bad_hash ? "Eine Seite kam besch\xc3\xa4" "digt an. Erneut synchronisieren."
                                       : "Die bisherigen Noten bleiben erhalten.");
            goto out;
        }
    }
    sync_error(API_SERVER_ERROR, NULL);
out:
    g_app.sync_running = 0;
    depth--;
}

/* ---- events ----------------------------------------------------------- */

static void *load_png(const char *path) { return LoadPNG(path, 0); }
static void free_png(void *p) { free(p); }

static int map_key(int key) {
    if (key == g_app.dev.key_prev) return KEY_PREV;
    if (key == g_app.dev.key_next) return KEY_NEXT;
    if (key == g_app.dev.key_home) return KEY_HOME;
    return 0;
}

static void set_global_orientation(int keep) {
    iconfig *gc = GetGlobalConfig();
    if (!gc) return;
    WriteInt(gc, "keeporient", keep);
    WriteInt(gc, "orientation", keep ? 2 : 0);
    SaveConfig(gc);
}

static int handler(int type, int p1, int p2) {
    int k;
    switch (type) {
    case EVT_INIT:
        refresh_geometry();
        set_global_orientation(1);
        ui_open_fonts(&g_app.L);
        mkdirs(TUTTI_DIR);
        if (config_load(CONFIG_PATH, &g_app.cfg) == CONFIG_MISSING) {
            int fl = GetFrontlightState();
            if (fl >= 0 && fl <= 100) g_app.cfg.brightness = fl;
        } else {
            SetFrontlightState(g_app.cfg.brightness);
        }
        ic_init(&g_app.cache, load_png, free_png);
        app_reload_library();
        g_app.view = V_BOOKS;
        app_render();
        break;
    case EVT_SHOW:
    case EVT_REPAINT:
    case EVT_FOREGROUND:
    case EVT_ORIENTATION: {
        /* after standby the screen can be white: always redraw (v1 fix) */
        Layout old = g_app.L;
        refresh_geometry();
        if (old.width != g_app.L.width || old.height != g_app.L.height) ui_open_fonts(&g_app.L);
        if (!g_app.sync_running) app_render();
        break;
    }
    case EVT_KEYPRESS:
        k = map_key(p1);
        if (k && !g_app.sync_running) k_views[g_app.view]->on_key(k);
        break;
    case EVT_POINTERUP:
        if (!g_app.sync_running) k_views[g_app.view]->on_tap(p1, p2);
        break;
    case EVT_EXIT:
        app_save_config();
        ic_clear(&g_app.cache);
        ui_close_fonts();
        SetPanelType(PANEL_ENABLED);
        set_global_orientation(0);
        break;
    default:
        break;
    }
    return 0;
}

int main(void) {
    memset(&g_app, 0, sizeof g_app);
    config_defaults(&g_app.cfg);
    g_app.pick_reg = -1;
    SetOrientation(2);
    InkViewMain(handler);
    return 0;
}
