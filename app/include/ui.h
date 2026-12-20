/* Drawing helpers on top of inkview (device build only). */
#ifndef TUTTI_UI_H
#define TUTTI_UI_H

#include <inkview.h>

#include "layout.h"

enum { BTN_CLOSE = 1, BTN_SETTINGS = 2, BTN_NUMPAD = 4, BTN_BACK = 8 };
enum { F_HD, F_MD, F_SM, F_XS, F_COUNT };

void ui_open_fonts(const Layout *L);
void ui_close_fonts(void);
void ui_font(int which, int color);

void ui_clear(void);
/* Tutti logo, centred and scaled down to fit the box. */
void ui_logo(int x, int y, int w, int h);
void ui_fill_round(int x, int y, int w, int h, int r, int color);
/* Text in a box, vertically centred, cut with "..." if too long. */
void ui_text(int font, int color, int x, int y, int w, int h, const char *s, int align);
void ui_button(int x, int y, int w, int h, const char *label, int filled);
/* Formensprache: ein Kasten ist entweder gefüllt (schwarz, aktiv/gewählt) oder umrandet (Linie stroke).
 * r = L.radius für Buttons und Zeilen, L.radius_lg für Karten, Kacheln, Panels; Pillen nur für Abzeichen und Balken. */
void ui_frame(int x, int y, int w, int h, int r, int color);
void ui_box(int x, int y, int w, int h, int r, int filled, int frame_color);

/* Header with instrument badge, title and round buttons (mask of BTN_*),
 * right to left: close, settings, numpad, back. */
void ui_header(const char *title, int buttons);
/* BTN_* hit in the last drawn header, 0 if none. */
int ui_header_hit(int x, int y);
void ui_footer(const char *hint);

/* List row i (0 = first visible) with number column and label. */
void ui_row(int i, const char *num, const char *label, int selected);
/* Visible row index at y, -1 if none. */
int ui_row_hit(int y);

int ui_in(int x, int y, int rx, int ry, int rw, int rh);

#endif
