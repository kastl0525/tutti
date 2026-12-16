#include "layout.h"

/* Scale factor as a fraction num/den = min(w/REF_W, h/REF_H). */
typedef struct { long num, den; } Scale;

static int scaled(Scale s, int v) {
    long r = ((long)v * s.num + s.den / 2) / s.den;
    return r < 1 ? 1 : (int)r;
}

Layout layout_for(int w, int h) {
    Layout l;
    Scale s;

    if (w <= 0 || h <= 0) { w = LAYOUT_REF_W; h = LAYOUT_REF_H; }
    if ((long)w * LAYOUT_REF_H <= (long)h * LAYOUT_REF_W) { s.num = w; s.den = LAYOUT_REF_W; }
    else                                                  { s.num = h; s.den = LAYOUT_REF_H; }

    l.width = w;
    l.height = h;
    l.header_h  = scaled(s, 150);
    l.footer_h  = scaled(s, 60);
    l.row_h     = scaled(s, 95);
    l.btn_r     = scaled(s, 80);
    l.btn_gap   = scaled(s, 14);
    l.grid_cols = 4;
    l.grid_rows = 2;
    l.grid_pad  = scaled(s, 20);
    l.grid_gap  = scaled(s, 16);
    l.pad_btn_w = scaled(s, 150);
    l.pad_btn_h = scaled(s, 110);
    l.pad_gap   = scaled(s, 12);
    l.margin    = scaled(s, 16);
    l.list_top  = l.header_h + scaled(s, 12);
    l.font_hd   = scaled(s, 52);
    l.font_md   = scaled(s, 42);
    l.font_sm   = scaled(s, 36);
    l.font_xs   = scaled(s, 28);

    l.visible_rows = (h - l.footer_h - l.list_top) / l.row_h;
    if (l.visible_rows < 1) l.visible_rows = 1;
    return l;
}
