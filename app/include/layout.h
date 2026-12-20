/* Screen layout derived from the screen size. Pure, host-tested. */
#ifndef TUTTI_LAYOUT_H
#define TUTTI_LAYOUT_H

/* Reference device: PocketBook Era (U700), landscape. */
#define LAYOUT_REF_W 1680
#define LAYOUT_REF_H 1264

typedef struct {
    int width, height;
    int header_h, footer_h, row_h;
    int btn_r, btn_gap;            /* round header buttons */
    int grid_cols, grid_rows;      /* book tiles; fixed raster */
    int grid_pad, grid_gap;
    int pad_btn_w, pad_btn_h, pad_gap; /* numpad */
    int margin;                    /* generic outer margin */
    int radius, radius_lg;         /* Ecken: Buttons/Zeilen bzw. Karten/Kacheln/Panels */
    int stroke;                    /* Rahmenstärke */
    int list_top;                  /* y of the first list row */
    int visible_rows;              /* list rows that fit, >= 1 */
    int font_hd, font_md, font_sm, font_xs; /* point sizes */
} Layout;

/* Layout for a w x h screen. The Era size yields the v1 constants; other
 * sizes scale by min(w/1680, h/1264), rounded. Non-positive sizes are
 * treated as the reference size. */
Layout layout_for(int w, int h);

typedef struct { int x, y, w, h; } Rect;

/* Largest rect with the aspect ratio of img_w x img_h inside box_w x box_h,
 * centred. Non-positive image sizes yield the whole box. */
Rect fit_rect(int img_w, int img_h, int box_w, int box_h);

#endif
