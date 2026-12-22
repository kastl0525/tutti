/* Application state shared by main.c and the views (device build only). */
#ifndef TUTTI_APP_H
#define TUTTI_APP_H

#include "api.h"
#include "config.h"
#include "device.h"
#include "image_cache.h"
#include "layout.h"
#include "manifest.h"
#include "nav.h"

typedef enum {
    V_BOOKS, V_MARCHES, V_SCORE, V_SETTINGS, V_NUMPAD, V_INSTRUMENT, V_SYNC, V_COUNT
} ViewId;

typedef struct {
    void (*render)(void);
    void (*on_key)(int key);      /* key already mapped: KEY_PREV/KEY_NEXT/KEY_HOME */
    void (*on_tap)(int x, int y);
} View;

enum { KEY_PREV = 1, KEY_NEXT, KEY_HOME };

typedef struct {
    AppConfig cfg;
    DeviceProfile dev;
    Layout L;

    Manifest *lib;          /* local manifest of cfg.instrument */
    DeviceInfo info;        /* last GET /me */
    int info_valid;

    ViewId view, back_view; /* back_view: where settings returns to */
    int book;               /* index into lib->books */
    int grid_page;
    int list_offset;        /* first visible march row */
    NavPos pos;
    char numpad[17]; /* labels have up to 16 characters */
    char numpad_msg[48];

    int pick_reg;           /* -1: register list, else stimme list of that register (99: own parts) */
    int pick_then_sync;
    int pick_offline;       /* choice from the saved list, no sync afterwards */

    int sync_running;
    int sync_done, sync_total;
    char sync_title[96];
    char sync_detail[360];
    ViewId sync_close_to;

    ImageCache cache;
} App;

extern App g_app;

extern const View view_books, view_marches, view_score, view_settings,
                  view_numpad, view_instrument, view_sync;

void app_show(ViewId v);         /* switch and render */
void app_render(void);
void app_save_config(void);
void app_reload_library(void);   /* after instrument change or sync */
void app_start_sync(int want_pick);
const Book *app_book(void);      /* current book or NULL */
void app_close(void);

/* Draws the march list without screen update (numpad overlays it). */
void marches_draw(void);
/* Opens the instrument choice for g_app.info. */
void instrument_open(void);
/* Redraws only the progress bar of the sync screen. */
void sync_view_progress(void);

#endif
