/* Drawing helpers (device build only). Geometry comes from g_app.L. */
#include "ui.h"
#include "app.h"
#include "catalog.h"
#include "logo.h"
#include "instruments.h"

#include <stdlib.h>
#include <string.h>

static ifont *g_fonts[F_COUNT];
static int g_header_buttons;

void ui_open_fonts(const Layout *L) {
    const int size[F_COUNT] = { L->font_hd, L->font_md, L->font_sm, L->font_xs };
    int i;
    ui_close_fonts();
    for (i = 0; i < F_COUNT; i++) g_fonts[i] = OpenFont("Sans", size[i], 1);
}

void ui_close_fonts(void) {
    int i;
    for (i = 0; i < F_COUNT; i++) {
        if (g_fonts[i]) CloseFont(g_fonts[i]);
        g_fonts[i] = NULL;
    }
}

void ui_font(int which, int color) {
    if (!g_fonts[0]) ui_open_fonts(&g_app.L);
    SetFont(g_fonts[which], color);
}

int ui_in(int x, int y, int rx, int ry, int rw, int rh) {
    return x >= rx && x < rx + rw && y >= ry && y < ry + rh;
}

/* Decoded once on first use; NULL if memory is short (the logo is optional). */
static ibitmap *logo_bitmap(void) {
    static ibitmap *bmp;
    static int tried;
    if (!tried) {
        tried = 1;
        bmp = malloc(sizeof(ibitmap) + LOGO_W * LOGO_H);
        if (bmp) {
            bmp->width = LOGO_W;
            bmp->height = LOGO_H;
            bmp->depth = 8;
            bmp->scanline = LOGO_W;
            if (logo_decode(logo_rle, logo_rle_len, bmp->data, LOGO_W * LOGO_H) != LOGO_W * LOGO_H) {
                free(bmp);
                bmp = NULL;
            }
        }
    }
    return bmp;
}

void ui_logo(int x, int y, int w, int h) {
    ibitmap *bmp = logo_bitmap();
    int lw = LOGO_W, lh = LOGO_H;
    if (!bmp || w <= 0 || h <= 0) return;
    if (lw > w) { lh = lh * w / lw; lw = w; }
    if (lh > h) { lw = lw * h / lh; lh = h; }
    if (lw == LOGO_W)
        DrawBitmap(x + (w - lw) / 2, y + (h - lh) / 2, bmp);
    else
        StretchBitmap(x + (w - lw) / 2, y + (h - lh) / 2, lw, lh, bmp, 0);
}

void ui_clear(void) {
    ClearScreen();
    FillArea(0, 0, g_app.L.width, g_app.L.height, WHITE);
}

void ui_fill_round(int x, int y, int w, int h, int r, int color) {
    int i;
    if (w <= 0 || h <= 0) return;
    if (r > h / 2) r = h / 2;
    if (r > w / 2) r = w / 2;
    if (r <= 0) { FillArea(x, y, w, h, color); return; }
    FillArea(x, y + r, w, h - 2 * r, color);
    for (i = 0; i < r; i++) {
        /* inset of a circle of radius r at height i from the top */
        int dy = r - i, dx = r;
        while (dx > 0 && dx * dx + dy * dy > r * r) dx--;
        FillArea(x + r - dx, y + i, w - 2 * (r - dx), 1, color);
        FillArea(x + r - dx, y + h - 1 - i, w - 2 * (r - dx), 1, color);
    }
}

void ui_text(int font, int color, int x, int y, int w, int h, const char *s, int align) {
    ui_font(font, color);
    DrawTextRect(x, y, w, h, s, align | VALIGN_MIDDLE | DOTS);
}

void ui_button(int x, int y, int w, int h, const char *label, int filled) {
    ui_fill_round(x, y, w, h, h / 2, filled ? BLACK : WHITE);
    if (!filled) {
        DrawLine(x + h / 2, y, x + w - h / 2, y, DGRAY);
        DrawLine(x + h / 2, y + h - 1, x + w - h / 2, y + h - 1, DGRAY);
        DrawLine(x, y + h / 2 - h / 4, x, y + h / 2 + h / 4, DGRAY);
        DrawLine(x + w - 1, y + h / 2 - h / 4, x + w - 1, y + h / 2 + h / 4, DGRAY);
    }
    ui_text(F_SM, filled ? WHITE : BLACK, x, y, w, h, label, ALIGN_CENTER);
}

/* x of header button slot n (0 = rightmost) */
static int btn_x(int n) {
    const Layout *L = &g_app.L;
    return L->width - L->btn_r - L->margin - n * (L->btn_r + L->btn_gap);
}

static int btn_slot(int buttons, int btn) {
    static const int order[] = { BTN_CLOSE, BTN_SETTINGS, BTN_NUMPAD, BTN_BACK };
    int i, slot = 0;
    for (i = 0; i < 4; i++) {
        if (!(buttons & order[i])) continue;
        if (order[i] == btn) return slot;
        slot++;
    }
    return -1;
}

void ui_header(const char *title, int buttons) {
    const Layout *L = &g_app.L;
    static const int order[] = { BTN_CLOSE, BTN_SETTINGS, BTN_NUMPAD, BTN_BACK };
    static const char *const label[] = { "X", "=", "123", "<" };
    int i, n = 0, by = (L->header_h - L->btn_r) / 2;
    int text_w;
    const char *badge = g_app.cfg.instrument[0]
                            ? instrument_label(&g_app.info, g_app.cfg.instrument, g_app.cfg.instrument_label)
                            : "Kein Instrument";

    for (i = 0; i < 4; i++) if (buttons & order[i]) n++;
    text_w = (n ? btn_x(n - 1) : L->width) - 2 * L->margin;
    g_header_buttons = buttons;
    FillArea(0, 0, L->width, L->header_h, WHITE);
    DrawLine(0, L->header_h, L->width, L->header_h, DGRAY);

    ui_font(F_XS, BLACK);
    {
        int bw = StringWidth(badge) + 2 * L->margin, bh = L->font_xs + L->margin / 2;
        ui_fill_round(L->margin, L->margin / 2 + 2, bw, bh, bh / 2, LGRAY);
        ui_text(F_XS, BLACK, L->margin, L->margin / 2 + 2, bw, bh, badge, ALIGN_CENTER);
    }
    ui_text(F_HD, BLACK, L->margin, L->header_h / 2 - L->margin / 2, text_w,
            L->header_h / 2, title, ALIGN_LEFT);

    for (i = 0; i < 4; i++) {
        int slot = btn_slot(buttons, order[i]);
        int filled = order[i] == BTN_CLOSE || order[i] == BTN_SETTINGS;
        if (slot < 0) continue;
        ui_fill_round(btn_x(slot), by, L->btn_r, L->btn_r, L->btn_r / 2, filled ? BLACK : WHITE);
        if (!filled) DrawRect(btn_x(slot) + 1, by + 1, L->btn_r - 2, L->btn_r - 2, DGRAY);
        ui_text(F_SM, filled ? WHITE : BLACK, btn_x(slot), by, L->btn_r, L->btn_r, label[i], ALIGN_CENTER);
    }
}

int ui_header_hit(int x, int y) {
    const Layout *L = &g_app.L;
    static const int order[] = { BTN_CLOSE, BTN_SETTINGS, BTN_NUMPAD, BTN_BACK };
    int i, by = (L->header_h - L->btn_r) / 2, pad = L->btn_gap / 2;
    for (i = 0; i < 4; i++) {
        int slot = btn_slot(g_header_buttons, order[i]);
        if (slot >= 0 && ui_in(x, y, btn_x(slot) - pad, by - pad, L->btn_r + 2 * pad, L->btn_r + 2 * pad))
            return order[i];
    }
    return 0;
}

void ui_footer(const char *hint) {
    const Layout *L = &g_app.L;
    int y = L->height - L->footer_h;
    FillArea(0, y, L->width, L->footer_h, WHITE);
    DrawLine(0, y, L->width, y, DGRAY);
    ui_text(F_XS, BLACK, L->margin, y, L->width - 2 * L->margin, L->footer_h, hint, ALIGN_CENTER);
}

void ui_row(int i, const char *num, const char *label, int selected) {
    const Layout *L = &g_app.L;
    int x = L->margin, w = L->width - 2 * L->margin;
    int y = L->list_top + i * L->row_h + L->row_h / 20, h = L->row_h - L->row_h / 10;
    int num_w = L->row_h * 13 / 10;
    int fg = selected ? WHITE : BLACK;
    if (selected) ui_fill_round(x, y, w, h, h / 5, BLACK);
    else DrawRect(x, y, w, h, LGRAY);
    ui_text(F_SM, fg, x + L->margin, y, num_w - L->margin, h, num, ALIGN_LEFT);
    DrawLine(x + num_w + L->margin / 2, y + h / 5, x + num_w + L->margin / 2, y + h - h / 5, LGRAY);
    ui_text(F_SM, fg, x + num_w + L->margin, y, w - num_w - 2 * L->margin, h, label, ALIGN_LEFT);
}

int ui_row_hit(int y) {
    const Layout *L = &g_app.L;
    int i;
    if (y < L->list_top || y >= L->height - L->footer_h) return -1;
    i = (y - L->list_top) / L->row_h;
    return i < L->visible_rows ? i : -1;
}
