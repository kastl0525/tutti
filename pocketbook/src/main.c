#include <inkview.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include "../include/marsch.h"
#include "loadimg.h"
#include "sync.h"

#define HEADER_H      150
#define FOOTER_H       60
#define ROW_H          95
#define BRIGHTNESS_STEP 10
#define PAD_BTN_W     150
#define PAD_BTN_H     110
#define PAD_GAP        12
#define BTN_R          80   /* Runde Buttons gross */
#define BTN_GAP        14

/* Grid-Ansicht Marschbuecher */
#define GRID_COLS      4
#define GRID_ROWS      2
#define GRID_PER_PAGE  (GRID_COLS * GRID_ROWS)
#define GRID_PAD       20
#define GRID_GAP       16

#define CONFIG_FILE "/mnt/ext1/marschmusik/.config"
#define LOCAL_BASE  "/mnt/ext1/marschmusik"

static int SW = 1680;
static int SH = 1264;
static int VROWS = 0;
#define LIST_TOP (HEADER_H + 12)

typedef enum {
    VIEW_BOOK_SELECT,
    VIEW_MARCH_SELECT,
    VIEW_SCORE,
    VIEW_SETTINGS,
    VIEW_NUMPAD,
    VIEW_INSTR_REGISTER,
    VIEW_INSTR_STIMME,
    VIEW_SYNC
} AppView;

typedef struct {
    const char *name;
    const char *stimmen[8];
    int stimmen_count;
} Register;

static const Register g_register[] = {
    {"Klarinette",  {"Es","1","2","3"},                        4},
    {"Floete",      {"1","2","Pikolo"},                          3},
    {"Fagott",      {"1"},                                        1},
    {"Fluegelhorn", {"1","2","3"},                             3},
    {"Trompete",    {"1","2","3"},                             3},
    {"Horn",        {"1","2","3","4"},                        4},
    {"Posaune",     {"1","2","3"},                             3},
    {"Bass",        {"1","2"},                                   2},
    {"Tenorhorn",   {"1","2","3","Bariton"},                   4},
    {"Schlagwerk",  {"Grosse_Trommel","Kleine_Trommel","Becken"}, 3},
};
#define REGISTER_COUNT 10

static int  g_sel_register  = -1;  /* -1 = noch nicht konfiguriert */
static int  g_sel_stimme    = 0;

/* Zugewiesene Instrumente (vom Server) */
static char g_assigned_instrs[32][64];
static int  g_assigned_count       = 0;
static int  g_filtered_regs[10];
static int  g_filtered_reg_count   = 0;
static int  g_filtered_stimmen[8];
static int  g_filtered_stimme_count= 0;
static int  g_setup_sync_pending   = 0;
static char g_server_ip[32] = "10.117.192.200";
static int  g_server_port   = 5000;

static MarchBook g_books[MAX_BOOKS];
static int       g_book_count  = 0;
static int       g_cur_book    = 0;
static int       g_cur_march   = 0;
static int       g_cur_page    = 0;
static int       g_list_offset = 0;
 static int       g_grid_page   = 0;  /* Aktuelle Seite in Grid-Ansicht */
static AppView   g_view        = VIEW_BOOK_SELECT;
static AppView   g_prev_view   = VIEW_BOOK_SELECT;
static int       g_brightness  = 50;
static char      g_numpad_input[8] = "";
static int       g_instr_sel   = 0;

/* Sync */
static int  g_sync_running    = 0;
static int  g_sync_total      = 0;
static int  g_sync_current    = 0;
static int  g_sync_downloaded = 0;
static int  g_sync_skipped    = 0;
static char g_sync_filename[256] = "";
static char g_sync_result[128]   = "";

static ibitmap *g_img_cache[3] = {NULL, NULL, NULL};
static char     g_img_cache_path[3][MAX_PATH_LEN] = {"","",""};

static ifont *g_font_hd = NULL;
static ifont *g_font_md = NULL;
static ifont *g_font_sm = NULL;
static ifont *g_font_xs = NULL;

static void render_current(void);

/* ═══════════════════════════════════════════
   Konfig
   ═══════════════════════════════════════════ */
static void save_config(void) {
    FILE *f = fopen(CONFIG_FILE, "w");
    if (!f) return;
    fprintf(f, "register=%d\nstimme=%d\nserver=%s\nport=%d\nbrightness=%d\n",
            g_sel_register, g_sel_stimme, g_server_ip, g_server_port, g_brightness);
    fclose(f);
}

static void load_config(void) {
    FILE *f = fopen(CONFIG_FILE, "r");
    if (!f) return;
    char line[64];
    while (fgets(line, sizeof(line), f)) {
        if      (strncmp(line,"register=",9)==0)   g_sel_register=atoi(line+9);
        else if (strncmp(line,"stimme=",7)==0)     g_sel_stimme=atoi(line+7);
        else if (strncmp(line,"brightness=",11)==0) g_brightness=atoi(line+11);
        else if (strncmp(line,"port=",5)==0)       g_server_port=atoi(line+5);
        else if (strncmp(line,"server=",7)==0) {
            strncpy(g_server_ip,line+7,31);
            g_server_ip[31]='\0';
            int l=strlen(g_server_ip);
            /* \r\n stripping — Windows-Editoren speichern mit \r\n */
            while (l>0 && (g_server_ip[l-1]=='\n' || g_server_ip[l-1]=='\r'))
                g_server_ip[--l]='\0';
        }
    }
    fclose(f);
    if (g_sel_register < -1 || g_sel_register >= REGISTER_COUNT) g_sel_register = -1;
    if (g_sel_register >= 0) {
        if (g_sel_stimme < 0 || g_sel_stimme >= g_register[g_sel_register].stimmen_count) g_sel_stimme = 0;
    }
}

static void get_instrument_folder(char *out, int size) {
    if (g_sel_register < 0) { out[0] = '\0'; return; }
    snprintf(out, size, "%s_%s",
             g_register[g_sel_register].name,
             g_register[g_sel_register].stimmen[g_sel_stimme]);
    int i;
    for (i=0; out[i]; i++) {
        if (out[i]==' ') out[i]='_';
        if (out[i]=='.') {
            int j;
            for (j=i; out[j]; j++) out[j]=out[j+1];
            i--;
        }
    }
}

static void build_filtered_regs(void) {
    int i, j, k;
    g_filtered_reg_count = 0;
    if (g_assigned_count == 0) {
        for (i = 0; i < REGISTER_COUNT; i++) g_filtered_regs[g_filtered_reg_count++] = i;
        return;
    }
    for (i = 0; i < REGISTER_COUNT; i++) {
        int has = 0;
        for (j = 0; j < g_register[i].stimmen_count && !has; j++) {
            char folder[64];
            snprintf(folder, sizeof(folder), "%s_%s", g_register[i].name, g_register[i].stimmen[j]);
            for (k = 0; k < g_assigned_count && !has; k++)
                if (strcmp(folder, g_assigned_instrs[k]) == 0) has = 1;
        }
        if (has) g_filtered_regs[g_filtered_reg_count++] = i;
    }
}

static void build_filtered_stimmen(int reg_idx) {
    int j, k;
    const Register *reg = &g_register[reg_idx];
    g_filtered_stimme_count = 0;
    if (g_assigned_count == 0) {
        for (j = 0; j < reg->stimmen_count; j++) g_filtered_stimmen[g_filtered_stimme_count++] = j;
        return;
    }
    for (j = 0; j < reg->stimmen_count; j++) {
        char folder[64];
        snprintf(folder, sizeof(folder), "%s_%s", reg->name, reg->stimmen[j]);
        for (k = 0; k < g_assigned_count; k++)
            if (strcmp(folder, g_assigned_instrs[k]) == 0) {
                g_filtered_stimmen[g_filtered_stimme_count++] = j;
                break;
            }
    }
}

/* ── Bild-Cache ────────────────────────────────── */
static void cache_free(int slot) {
    if (g_img_cache[slot]) { free(g_img_cache[slot]); g_img_cache[slot]=NULL; }
    g_img_cache_path[slot][0]='\0';
}

static ibitmap *cache_get(int slot, const char *path) {
    if (!path||!path[0]) return NULL;
    if (g_img_cache[slot] && strcmp(g_img_cache_path[slot],path)==0)
        return g_img_cache[slot];
    cache_free(slot);
    g_img_cache[slot] = load_image(path);
    if (g_img_cache[slot])
        strncpy(g_img_cache_path[slot], path, MAX_PATH_LEN-1);
    return g_img_cache[slot];
}

static void cache_invalidate(void) {
    cache_free(0); cache_free(1); cache_free(2);
}

static void cache_preload(void) {
    March *m = &g_books[g_cur_book].marches[g_cur_march];
    if (m->page_count == 0) { cache_invalidate(); return; }
    /* m->pages[] enthalten bereits vollstaendige Pfade */
    cache_get(1, m->pages[g_cur_page]);
    if (g_cur_page+1 < m->page_count)
        cache_get(2, m->pages[g_cur_page+1]);
    else cache_free(2);
    if (g_cur_page > 0)
        cache_get(0, m->pages[g_cur_page-1]);
    else cache_free(0);
}

/* ═══════════════════════════════════════════
   Zeichenhilfen
   ═══════════════════════════════════════════ */
static void fill_rounded_rect(int x, int y, int w, int h, int r, int color) {
    if (r<=0||w<=0||h<=0) { FillArea(x,y,w,h,color); return; }
    if (r>h/2) r=h/2;
    if (r>w/2) r=w/2;
    /* Schnelle Naeherung: 3 Rechtecke statt pixel-weiser Berechnung */
    FillArea(x+r, y,   w-2*r, h,   color); /* Mitte */
    FillArea(x,   y+r, r,     h-2*r, color); /* Links */
    FillArea(x+w-r, y+r, r,   h-2*r, color); /* Rechts */
    /* Ecken als kleine gefuellte Quadrate (vereinfacht) */
    int i;
    for (i=0; i<r; i++) {
        int cw = (int)(r * (1.0 - (double)(r-i)*(r-i)/((double)r*r)));
        if (cw<0) cw=0;
        FillArea(x+r-cw,   y+i,       cw, 1, color);
        FillArea(x+w-r,    y+i,       cw, 1, color);
        FillArea(x+r-cw,   y+h-1-i,   cw, 1, color);
        FillArea(x+w-r,    y+h-1-i,   cw, 1, color);
    }
}

static void draw_hline(int y, int color) { DrawLine(0,y,SW,y,color); }

/* Runder Icon-Button (quadratisch) */
static void draw_icon_btn(int x, int y, int size, const char *lbl, int filled) {
    if (filled) {
        fill_rounded_rect(x,y,size,size,size/2,BLACK);
        SetFont(g_font_sm,WHITE);
    } else {
        fill_rounded_rect(x,y,size,size,size/2,WHITE);
        DrawRect(x+1,y+1,size-2,size-2,LGRAY);
        SetFont(g_font_sm,BLACK);
    }
    DrawTextRect(x,y+(size-36)/2,size,36,lbl,ALIGN_CENTER);
}

/* Breiter Pill-Button */
static void draw_pill_btn(int x, int y, int w, int h, const char *lbl, int filled) {
    if (filled) {
        fill_rounded_rect(x,y,w,h,h/2,BLACK);
        SetFont(g_font_sm,WHITE);
    } else {
        fill_rounded_rect(x,y,w,h,h/2,WHITE);
        DrawLine(x+h/2,y,x+w-h/2,y,LGRAY);
        DrawLine(x+h/2,y+h-1,x+w-h/2,y+h-1,LGRAY);
        SetFont(g_font_sm,BLACK);
    }
    DrawTextRect(x,y+(h-36)/2,w,36,lbl,ALIGN_CENTER);
}

/* Kompatibilitaet: alter draw_button */
static void draw_button(int x, int y, int w, int h, const char *lbl, int filled) {
    draw_pill_btn(x,y,w,h,lbl,filled);
}

static int btn_x(int pos) { return SW-BTN_R-16-pos*(BTN_R+BTN_GAP); }
static int btn_y_val(void) { return (HEADER_H-BTN_R)/2; }

static void draw_header(const char *title, int back, int gear, int numpad) {
    FillArea(0,0,SW,HEADER_H,WHITE);
    draw_hline(HEADER_H,LGRAY);

    /* Instrument-Badge links oben */
    char instr[64];
    get_instrument_folder(instr,sizeof(instr));
    SetFont(g_font_sm,BLACK);
    int badge_w = StringWidth(instr) + 32;
    fill_rounded_rect(20, 14, badge_w, 36, 18, LGRAY);
    DrawTextRect(20, 20, badge_w, 26, instr, ALIGN_CENTER);

    /* Titel gross darunter */
    SetFont(g_font_hd,BLACK);
    DrawTextRect(20, 58, SW-500, 64, title, ALIGN_LEFT);

    /* Buttons rechts — gross und rund */
    int by2 = (HEADER_H - BTN_R) / 2;
    draw_icon_btn(btn_x(0), by2, BTN_R, "X", 1);
    if (gear)   draw_icon_btn(btn_x(1), by2, BTN_R, "=", 1);
    if (numpad) draw_icon_btn(btn_x(gear?2:1), by2, BTN_R, "123", 0);
    if (back) {
        int pos=1+(gear?1:0)+(numpad?1:0);
        draw_icon_btn(btn_x(pos), by2, BTN_R, "<", 0);
    }
}

static void draw_footer(const char *hint) {
    draw_hline(SH-FOOTER_H,LGRAY);
    SetFont(g_font_xs,BLACK);
    DrawTextRect(0,SH-FOOTER_H+14,SW,FOOTER_H-14,hint,ALIGN_CENTER);
}

static void draw_row(int y, const char *num, const char *label, int selected) {
    int rx=16,rw=SW-32,rh=ROW_H-10;
    FillArea(rx,y+5,rw,rh,WHITE);
    if (selected) {
        fill_rounded_rect(rx,y+5,rw,rh,16,BLACK);
        SetFont(g_font_sm,WHITE);
        DrawTextRect(rx+16,y+5+(rh-36)/2,60,36,num,ALIGN_LEFT);
        DrawLine(rx+84,y+17,rx+84,y+5+rh-12,LGRAY);
        DrawTextRect(rx+100,y+5+(rh-36)/2,rw-116,36,label,ALIGN_LEFT);
    } else {
        DrawRect(rx,y+5,rw,rh,LGRAY);
        SetFont(g_font_sm,BLACK);
        DrawTextRect(rx+16,y+5+(rh-36)/2,60,36,num,ALIGN_LEFT);
        DrawLine(rx+84,y+17,rx+84,y+5+rh-12,LGRAY);
        DrawTextRect(rx+100,y+5+(rh-36)/2,rw-116,36,label,ALIGN_LEFT);
    }
}

static void ensure_visible(int sel) {
    if (sel<g_list_offset) g_list_offset=sel;
    else if (sel>=g_list_offset+VROWS) g_list_offset=sel-VROWS+1;
}

/* ═══════════════════════════════════════════
   Render
   ═══════════════════════════════════════════ */
static void render_book_select(void) {
    int i;
    int total_pages = (g_book_count + GRID_PER_PAGE - 1) / GRID_PER_PAGE;
    if (total_pages < 1) total_pages = 1;
    if (g_grid_page >= total_pages) g_grid_page = total_pages - 1;

    ClearScreen(); FillArea(0,0,SW,SH,WHITE);
    draw_header("Marschbuecher",0,1,0);

    if (g_book_count == 0) {
        SetFont(g_font_md,BLACK);
        DrawTextRect(20,SH/2-40,SW-40,80,"Keine Marschbuecher gefunden.",ALIGN_CENTER);
        draw_footer("Sync druecken um Noten zu laden");
        FullUpdate(); return;
    }

    /* Kachelgroesse berechnen */
    int area_w = SW - 2*GRID_PAD - (GRID_COLS-1)*GRID_GAP;
    int area_h = SH - HEADER_H - FOOTER_H - 2*GRID_PAD - (GRID_ROWS-1)*GRID_GAP;
    int cell_w = area_w / GRID_COLS;
    int cell_h = area_h / GRID_ROWS;
    /* Quadratisch — kleinere Seite nehmen */
    int cell   = cell_w < cell_h ? cell_w : cell_h;

    int first  = g_grid_page * GRID_PER_PAGE;
    int count  = g_book_count - first;
    if (count > GRID_PER_PAGE) count = GRID_PER_PAGE;

    /* Bei wenigen Buechern zentrieren */
    int cols   = count < GRID_COLS ? count : GRID_COLS;
    int rows   = (count + GRID_COLS - 1) / GRID_COLS;
    int total_w = cols * cell + (cols-1) * GRID_GAP;
    int total_h = rows * cell + (rows-1) * GRID_GAP;
    int start_x = (SW - total_w) / 2;
    int start_y = HEADER_H + (SH - HEADER_H - FOOTER_H - total_h) / 2;

    for (i = 0; i < count; i++) {
        int idx   = first + i;
        int col   = i % GRID_COLS;
        int row   = i / GRID_COLS;
        int x     = start_x + col * (cell + GRID_GAP);
        int y     = start_y + row * (cell + GRID_GAP);
        int sel   = (idx == g_cur_book);

        /* Karte */
        if (sel) {
            fill_rounded_rect(x, y, cell, cell, 20, BLACK);
        } else {
            FillArea(x, y, cell, cell, WHITE);
            DrawRect(x, y, cell, cell, LGRAY);
            /* Ecken abrunden simulieren */
            FillArea(x, y, 4, 4, WHITE); FillArea(x+cell-4, y, 4, 4, WHITE);
            FillArea(x, y+cell-4, 4, 4, WHITE); FillArea(x+cell-4, y+cell-4, 4, 4, WHITE);
        }

        /* Nummer oben links */
        char num[8];
        snprintf(num, sizeof(num), "%02d", idx+1);
        SetFont(g_font_xs, sel ? LGRAY : LGRAY);
        DrawTextRect(x+12, y+10, 60, 28, num, ALIGN_LEFT);

        /* Name mittig */
        SetFont(g_font_sm, sel ? WHITE : BLACK);
        DrawTextRect(x+8, y + cell/2 - 20, cell-16, 80, g_books[idx].name, ALIGN_CENTER);

        /* Maersche-Anzahl unten */
        char cnt[32];
        snprintf(cnt, sizeof(cnt), "%d Maersche", g_books[idx].march_count);
        SetFont(g_font_xs, sel ? LGRAY : LGRAY);
        DrawTextRect(x+8, y+cell-36, cell-16, 28, cnt, ALIGN_CENTER);
    }

    /* Punkte-Navigation unten */
    if (total_pages > 1) {
        int dot_y  = SH - FOOTER_H + (FOOTER_H - 12) / 2;
        int dot_total_w = total_pages * 12 + (total_pages-1) * 6;
        int dot_x  = (SW - dot_total_w) / 2;
        int p;
        for (p = 0; p < total_pages; p++) {
            if (p == g_grid_page) {
                fill_rounded_rect(dot_x, dot_y, 20, 10, 5, BLACK);
                dot_x += 20 + 6;
            } else {
                fill_rounded_rect(dot_x, dot_y, 10, 10, 5, LGRAY);
                dot_x += 10 + 6;
            }
        }
    } else {
        draw_footer("Antippen: Oeffnen");
    }

    FullUpdate();
}

static void render_march_select(void) {
    int i;
    ClearScreen(); FillArea(0,0,SW,SH,WHITE);
    MarchBook *book=&g_books[g_cur_book];
    draw_header(book->name,1,1,1);
    if (book->march_count==0) {
        SetFont(g_font_md,BLACK);
        DrawTextRect(20,SH/2-40,SW-40,80,"Keine Maersche gefunden.",ALIGN_CENTER);
    } else {
        for (i=0;i<VROWS&&(i+g_list_offset)<book->march_count;i++) {
            int idx=i+g_list_offset;
            const char *lbl = book->marches[idx].label[0] ?
                              book->marches[idx].label : NULL;
            /* Anzeigenummer: label wenn gesetzt, sonst idx+1 als Zahl */
            char num[16];
            if (lbl && lbl[0]) strncpy(num, lbl, 15);
            else snprintf(num, sizeof(num), "%02d", idx+1);
            num[15] = '\0';
            draw_row(LIST_TOP+i*ROW_H, num, book->marches[idx].name, idx==g_cur_march);
        }
    }
    draw_footer("Hoch / Runter   |   Antippen: Oeffnen   |   123: Direktwahl");
    FullUpdate();
}

static void render_score(void) {
    char info[MAX_NAME_LEN+32];
    March *m=&g_books[g_cur_book].marches[g_cur_march];
    int img_h=SH-FOOTER_H;
    ClearScreen(); FillArea(0,0,SW,SH,WHITE);
    if (m->page_count>0&&g_cur_page<m->page_count) {
        ibitmap *bmp = g_img_cache[1]; /* aus Cache */
        if (bmp) { StretchBitmap(0,0,SW,img_h,bmp,0); }
        else { SetFont(g_font_md,BLACK); DrawTextRect(0,img_h/2,SW,60,"Bild nicht ladbar.",ALIGN_CENTER); }
    }
    FillArea(0,SH-FOOTER_H,SW,FOOTER_H,WHITE);
    draw_hline(SH-FOOTER_H,LGRAY);
    snprintf(info,sizeof(info),"<   %s   -   %d / %d   >",m->name,g_cur_page+1,m->page_count);
    SetFont(g_font_xs,BLACK);
    DrawTextRect(0,SH-FOOTER_H+14,SW,FOOTER_H-14,info,ALIGN_CENTER);
    FullUpdate();
}

static void render_settings(void) {
    char instr[64];
    if (g_sel_register < 0)
        snprintf(instr, sizeof(instr), "Nicht konfiguriert");
    else
        get_instrument_folder(instr, sizeof(instr));
    ClearScreen(); FillArea(0,0,SW,SH,WHITE);
    draw_header("Einstellungen",1,0,0);

    int row_h  = 140;  /* Hohe Zeilen fuer grosse Fingers */
    int row_x  = 24;
    int row_w  = SW - 48;
    int row_y  = HEADER_H + 20;
    int lbl_w  = 280;
    int gap    = 12;

    /* ── Zeile 1: Helligkeit ── */
    fill_rounded_rect(row_x, row_y, row_w, row_h-gap, 20, WHITE);
    DrawRect(row_x, row_y, row_w, row_h-gap, LGRAY);
    SetFont(g_font_md, BLACK);
    DrawTextRect(row_x+24, row_y+(row_h-gap-42)/2, lbl_w, 42, "Helligkeit", ALIGN_LEFT);
    /* Minus */
    int bsz=80;
    int bby=row_y+(row_h-gap-bsz)/2;
    fill_rounded_rect(row_x+lbl_w+24, bby, bsz, bsz, bsz/2, BLACK);
    SetFont(g_font_hd,WHITE);
    DrawTextRect(row_x+lbl_w+24, bby+(bsz-56)/2, bsz, 56, "-", ALIGN_CENTER);
    /* Balken */
    int bar_x=row_x+lbl_w+24+bsz+20;
    int bar_w=row_w-lbl_w-24-bsz*2-20*3-80;
    int bar_y=row_y+(row_h-gap)/2-8;
    fill_rounded_rect(bar_x, bar_y, bar_w, 16, 8, LGRAY);
    int fw=(bar_w-4)*g_brightness/100;
    if (fw>0) fill_rounded_rect(bar_x+2, bar_y+2, fw, 12, 6, BLACK);
    /* Plus */
    int plus_x=bar_x+bar_w+20;
    fill_rounded_rect(plus_x, bby, bsz, bsz, bsz/2, BLACK);
    SetFont(g_font_hd,WHITE);
    DrawTextRect(plus_x, bby+(bsz-56)/2, bsz, 56, "+", ALIGN_CENTER);
    /* Prozentwert */
    char pct[16];
    snprintf(pct,sizeof(pct),"%d%%",g_brightness);
    SetFont(g_font_md,BLACK);
    DrawTextRect(plus_x+bsz+14, row_y+(row_h-gap-42)/2, 100, 42, pct, ALIGN_LEFT);

    row_y += row_h;

    /* ── Zeile 2: Instrument ── */
    fill_rounded_rect(row_x, row_y, row_w, row_h-gap, 20, WHITE);
    DrawRect(row_x, row_y, row_w, row_h-gap, LGRAY);
    SetFont(g_font_md, BLACK);
    DrawTextRect(row_x+24, row_y+(row_h-gap-42)/2, lbl_w, 42, "Instrument", ALIGN_LEFT);
    SetFont(g_font_md, BLACK);
    DrawTextRect(row_x+lbl_w+24, row_y+(row_h-gap-42)/2, row_w-lbl_w-280, 42, instr, ALIGN_LEFT);
    int chg_w=240;
    fill_rounded_rect(row_x+row_w-chg_w-20, row_y+(row_h-gap-64)/2, chg_w, 64, 32, BLACK);
    SetFont(g_font_sm,WHITE);
    DrawTextRect(row_x+row_w-chg_w-20, row_y+(row_h-gap-64)/2+14, chg_w, 36, "Aendern", ALIGN_CENTER);

    row_y += row_h;

    /* ── Zeile 3: Server ── */
    fill_rounded_rect(row_x, row_y, row_w, row_h-gap, 20, WHITE);
    DrawRect(row_x, row_y, row_w, row_h-gap, LGRAY);
    SetFont(g_font_md, BLACK);
    DrawTextRect(row_x+24, row_y+(row_h-gap-42)/2, lbl_w, 42, "Server", ALIGN_LEFT);
    char server_str[64];
    snprintf(server_str,sizeof(server_str),"%s:%d",g_server_ip,g_server_port);
    SetFont(g_font_md, BLACK);
    DrawTextRect(row_x+lbl_w+24, row_y+(row_h-gap-42)/2, row_w-lbl_w-50, 42, server_str, ALIGN_LEFT);

    row_y += row_h;

    /* ── Zeile 4: Sync (schwarz, gross) ── */
    fill_rounded_rect(row_x, row_y, row_w, row_h-gap, 20, BLACK);
    SetFont(g_font_md, WHITE);
    DrawTextRect(row_x+24, row_y+(row_h-gap-42)/2, row_w-120, 42, "Jetzt synchronisieren  >", ALIGN_LEFT);

    draw_footer("Antippen zum Bearbeiten   |   < Zurueck");
    FullUpdate();
}

static void render_sync(void) {
    int cy=SH/2;
    ClearScreen(); FillArea(0,0,SW,SH,WHITE);
    draw_header("Synchronisierung",0,0,0);

    if (g_sync_running) {
        SetFont(g_font_md,BLACK);
        DrawTextRect(0,cy-160,SW,48,"Synchronisiere...",ALIGN_CENTER);
        SetFont(g_font_xs,BLACK);
        DrawTextRect(20,cy-100,SW-40,40,g_sync_filename,ALIGN_CENTER);
        int bx2=100,bw2=SW-200,bh2=50;
        fill_rounded_rect(bx2,cy-40,bw2,bh2,14,LGRAY);
        if (g_sync_total>0) {
            int fw=(bw2-8)*g_sync_current/g_sync_total;
            if (fw>0) fill_rounded_rect(bx2+4,cy-36,fw,bh2-8,12,BLACK);
        }
        char pct2[32];
        if (g_sync_total>0)
            snprintf(pct2,sizeof(pct2),"%d / %d",g_sync_current,g_sync_total);
        else
            snprintf(pct2,sizeof(pct2),"Verbinde...");
        SetFont(g_font_sm,BLACK);
        DrawTextRect(0,cy+30,SW,40,pct2,ALIGN_CENTER);
    } else {
        SetFont(g_font_hd,BLACK);
        DrawTextRect(0,cy-100,SW,56,g_sync_result,ALIGN_CENTER);
        char detail[128];
        snprintf(detail,sizeof(detail),"%d neu heruntergeladen   |   %d bereits aktuell",
                 g_sync_downloaded,g_sync_skipped);
        SetFont(g_font_sm,BLACK);
        DrawTextRect(0,cy,SW,40,detail,ALIGN_CENTER);
        draw_button(SW/2-150,cy+80,300,70,"Schliessen",1);
    }
    FullUpdate();
}

static void render_instr_register(void) {
    int i;
    ClearScreen(); FillArea(0,0,SW,SH,WHITE);
    draw_header("Register waehlen",1,0,0);
    for (i=0; i<VROWS && (i+g_list_offset)<g_filtered_reg_count; i++) {
        int row = i + g_list_offset;
        int idx = g_filtered_regs[row];
        char num[8]; snprintf(num, sizeof(num), "%02d", row+1);
        draw_row(LIST_TOP+i*ROW_H, num, g_register[idx].name, row==g_instr_sel);
    }
    draw_footer("Hoch / Runter   |   Antippen: Waehlen");
    FullUpdate();
}

static void render_instr_stimme(void) {
    int i;
    int reg_idx = (g_instr_sel >= 0 && g_instr_sel < g_filtered_reg_count)
                  ? g_filtered_regs[g_instr_sel] : 0;
    const Register *reg = &g_register[reg_idx];
    build_filtered_stimmen(reg_idx);
    ClearScreen(); FillArea(0,0,SW,SH,WHITE);
    draw_header(reg->name,1,0,0);
    for (i=0; i<VROWS && (i+g_list_offset)<g_filtered_stimme_count; i++) {
        int row = i + g_list_offset;
        int s = g_filtered_stimmen[row];
        char num[8]; snprintf(num, sizeof(num), "%02d", row+1);
        draw_row(LIST_TOP+i*ROW_H, num, reg->stimmen[s], row==g_sel_stimme);
    }
    draw_footer("Hoch / Runter   |   Antippen: Waehlen");
    FullUpdate();
}

/* ═══════════════════════════════════════════
   Numpad
   ═══════════════════════════════════════════ */
static const char *pad_labels[12]={"1","2","3","4","5","6","7","8","9","<=","0","OK"};
static int pad_pw(void){return 3*(PAD_BTN_W+PAD_GAP)+PAD_GAP;}
static int pad_ph(void){return 80+4*(PAD_BTN_H+PAD_GAP)+PAD_GAP;}
static int pad_px(void){return (SW-pad_pw())/2;}
static int pad_py(void){return (SH-pad_ph())/2;}

static void render_numpad(void) {
    int i,row,col;
    int px=pad_px(),py=pad_py(),pw=pad_pw(),ph=pad_ph();
    char disp[32];
    FillArea(px-6,py-6,pw+12,ph+12,BLACK);
    FillArea(px,py,pw,ph,WHITE);
    snprintf(disp,sizeof(disp),"Nr:  %s_",g_numpad_input);
    SetFont(g_font_hd,BLACK);
    DrawTextRect(px+10,py+12,pw-20,56,disp,ALIGN_CENTER);
    DrawLine(px+20,py+74,px+pw-20,py+74,BLACK);
    for (i=0;i<12;i++) {
        row=i/3; col=i%3;
        int bx=px+PAD_GAP+col*(PAD_BTN_W+PAD_GAP);
        int by=py+84+PAD_GAP+row*(PAD_BTN_H+PAD_GAP);
        draw_button(bx,by,PAD_BTN_W,PAD_BTN_H,pad_labels[i],i==11);
    }
    FullUpdate();
}

static void reload_books(void) {
    char instr_path[MAX_PATH_LEN];
    char instr[64];
    get_instrument_folder(instr,sizeof(instr));
    snprintf(instr_path,sizeof(instr_path),"%s/%s",BASE_PATH,instr);
    load_books(g_books,&g_book_count,instr_path);
    g_cur_book=0; g_cur_march=0; g_cur_page=0; g_list_offset=0; g_grid_page=0;
}

static void render_current(void) {
    SW=ScreenWidth(); SH=ScreenHeight();
    VROWS=(SH-FOOTER_H-LIST_TOP)/ROW_H;
    switch (g_view) {
        case VIEW_BOOK_SELECT:    render_book_select();    break;
        case VIEW_MARCH_SELECT:   render_march_select();   break;
        case VIEW_SCORE:          render_score();          break;
        case VIEW_SETTINGS:       render_settings();       break;
        case VIEW_SYNC:           render_sync();           break;
        case VIEW_INSTR_REGISTER: render_instr_register(); break;
        case VIEW_INSTR_STIMME:   render_instr_stimme();   break;
        case VIEW_NUMPAD:         render_march_select(); render_numpad(); break;
    }
}

/* ═══════════════════════════════════════════
   Sync Callback
   ═══════════════════════════════════════════ */
static void sync_progress(int current, int total, const char *filename) {
    g_sync_current=current;
    g_sync_total=total;
    strncpy(g_sync_filename,filename,255);
    render_sync();
}

/* ═══════════════════════════════════════════
   Touch
   ═══════════════════════════════════════════ */
static void close_app(void) {
    save_config();
    iconfig *cfg=GetGlobalConfig();
    if (cfg) { WriteInt(cfg,"keeporient",0); WriteInt(cfg,"orientation",0); SaveConfig(cfg); }
    CloseFont(g_font_hd); CloseFont(g_font_md);
    CloseFont(g_font_sm); CloseFont(g_font_xs);
    SetPanelType(PANEL_ENABLED);
    CloseApp();
}

static void handle_numpad_touch(int x, int y) {
    int i,row,col;
    int px=pad_px(),py=pad_py(),pw=pad_pw(),ph=pad_ph();
    if (x<px-6||x>px+pw+6||y<py-6||y>py+ph+6) {
        g_numpad_input[0]='\0'; g_view=VIEW_MARCH_SELECT; render_current(); return;
    }
    for (i=0;i<12;i++) {
        row=i/3; col=i%3;
        int bx=px+PAD_GAP+col*(PAD_BTN_W+PAD_GAP);
        int by=py+84+PAD_GAP+row*(PAD_BTN_H+PAD_GAP);
        if (x>=bx&&x<=bx+PAD_BTN_W&&y>=by&&y<=by+PAD_BTN_H) {
            if (i==9) {
                int len=strlen(g_numpad_input);
                if (len>0) g_numpad_input[len-1]='\0';
                render_numpad(); return;
            } else if (i==11) {
                if (strlen(g_numpad_input)>0) {
                    int nr=atoi(g_numpad_input)-1;
                    MarchBook *book=&g_books[g_cur_book];
                    if (nr>=0&&nr<book->march_count) {
                        g_cur_march=nr; g_cur_page=0;
                        g_list_offset=0; ensure_visible(g_cur_march);
                        g_numpad_input[0]='\0'; g_view=VIEW_SCORE;
                    } else {
                        g_numpad_input[0]='\0'; g_view=VIEW_MARCH_SELECT;
                    }
                } else { g_view=VIEW_MARCH_SELECT; }
                render_current(); return;
            } else {
                if (strlen(g_numpad_input)<4) strncat(g_numpad_input,pad_labels[i],1);
                render_numpad(); return;
            }
        }
    }
}

static void do_sync(void) {
    g_sync_running=1;
    g_sync_current=0; g_sync_total=0;
    g_sync_downloaded=0; g_sync_skipped=0;
    g_sync_filename[0]='\0'; g_sync_result[0]='\0';
    g_view=VIEW_SYNC;
    render_current();

    /* WLAN verbinden und auf Stabilisierung warten (bis zu 5s),
       bevor UDP-Discovery startet — Hotspot-Verbindungen brauchen länger */
    if (GetNetState()!=NET_CONNECTED) NetConnect(NULL);
    {
        int wait;
        for (wait = 0; wait < 10 && GetNetState()!=NET_CONNECTED; wait++)
            usleep(500000); /* 500ms pro Schritt, max 5s gesamt */
    }
    char disc_ip[32];
    if (discover_server(disc_ip, sizeof(disc_ip))) {
        strncpy(g_server_ip, disc_ip, sizeof(g_server_ip)-1);
        save_config();
    }

    if (g_sel_register < 0) {
        /* Erstregistrierung: Gerät anmelden, zugewiesene Instrumente abfragen */
        register_device(g_server_ip, g_server_port);
        g_assigned_count = fetch_assigned_instruments(g_server_ip, g_server_port,
                                                       g_assigned_instrs, 32);
        build_filtered_regs();
        g_sync_running = 0;
        if (g_filtered_reg_count > 0) {
            g_setup_sync_pending = 1;
            g_instr_sel = 0; g_list_offset = 0;
            g_view = VIEW_INSTR_REGISTER;
        } else {
            snprintf(g_sync_result, sizeof(g_sync_result),
                     "Geraet registriert. Bitte im Web Instrumente zuweisen.");
        }
        render_current();
        return;
    }

    /* Normaler Sync: zugewiesene Instrumente aktualisieren */
    g_assigned_count = fetch_assigned_instruments(g_server_ip, g_server_port,
                                                   g_assigned_instrs, 32);
    build_filtered_regs();

    char instr_folder[64];
    get_instrument_folder(instr_folder, sizeof(instr_folder));
    SyncResult r=sync_start(
        g_server_ip, g_server_port,
        instr_folder, LOCAL_BASE,
        sync_progress,
        &g_sync_downloaded, &g_sync_skipped
    );
    g_sync_running=0;
    if (r==SYNC_OK)
        snprintf(g_sync_result,sizeof(g_sync_result),"Sync erfolgreich!");
    else if (r==SYNC_NO_NETWORK)
        snprintf(g_sync_result,sizeof(g_sync_result),"Kein Netzwerk!");
    else
        snprintf(g_sync_result,sizeof(g_sync_result),"Server nicht erreichbar!");
    reload_books();
    render_current();
}

static void handle_touch(int x, int y) {
    int by=btn_y_val();
    if (x<0||x>=SW||y<0||y>=SH) return;
    if (g_view==VIEW_NUMPAD) { handle_numpad_touch(x,y); return; }

    /* X immer */
    if (x>=btn_x(0)&&x<=btn_x(0)+BTN_R&&y>=by&&y<=by+BTN_R) { close_app(); return; }

    switch (g_view) {
        case VIEW_BOOK_SELECT:
            if (x>=btn_x(1)&&x<=btn_x(1)+BTN_R&&y>=by&&y<=by+BTN_R) {
                g_prev_view=g_view; g_view=VIEW_SETTINGS; render_current(); return;
            }
            if (y>=HEADER_H&&y<SH-FOOTER_H) {
                /* Welche Kachel wurde angeklickt? */
                int area_w=SW-2*GRID_PAD-(GRID_COLS-1)*GRID_GAP;
                int area_h=SH-HEADER_H-FOOTER_H-2*GRID_PAD-(GRID_ROWS-1)*GRID_GAP;
                int cell_w=area_w/GRID_COLS;
                int cell_h=area_h/GRID_ROWS;
                int cell=cell_w<cell_h?cell_w:cell_h;
                int first=g_grid_page*GRID_PER_PAGE;
                int count=g_book_count-first;
                if (count>GRID_PER_PAGE) count=GRID_PER_PAGE;
                int cols=count<GRID_COLS?count:GRID_COLS;
                int rows=(count+GRID_COLS-1)/GRID_COLS;
                int total_w=cols*cell+(cols-1)*GRID_GAP;
                int total_h=rows*cell+(rows-1)*GRID_GAP;
                int start_x=(SW-total_w)/2;
                int start_y=HEADER_H+(SH-HEADER_H-FOOTER_H-total_h)/2;
                int ci;
                for (ci=0;ci<count;ci++) {
                    int col=ci%GRID_COLS;
                    int row=ci/GRID_COLS;
                    int cx=start_x+col*(cell+GRID_GAP);
                    int cy2=start_y+row*(cell+GRID_GAP);
                    if (x>=cx&&x<=cx+cell&&y>=cy2&&y<=cy2+cell) {
                        int idx=first+ci;
                        if (idx==g_cur_book) {
                            /* Zweites Antippen oeffnet */
                            g_cur_march=0; g_list_offset=0;
                            g_view=VIEW_MARCH_SELECT; render_current();
                        } else {
                            g_cur_book=idx; render_current();
                        }
                        return;
                    }
                }
            }
            break;

        case VIEW_MARCH_SELECT:
            if (x>=btn_x(1)&&x<=btn_x(1)+BTN_R&&y>=by&&y<=by+BTN_R) {
                g_prev_view=g_view; g_view=VIEW_SETTINGS; render_current(); return;
            }
            if (x>=btn_x(2)&&x<=btn_x(2)+BTN_R&&y>=by&&y<=by+BTN_R) {
                g_numpad_input[0]='\0'; g_view=VIEW_NUMPAD; render_current(); return;
            }
            if (x>=btn_x(3)&&x<=btn_x(3)+BTN_R&&y>=by&&y<=by+BTN_R) {
                g_list_offset=0; g_view=VIEW_BOOK_SELECT; render_current(); return;
            }
            if (y>=LIST_TOP&&y<SH-FOOTER_H) {
                int idx=(y-LIST_TOP)/ROW_H+g_list_offset;
                MarchBook *book=&g_books[g_cur_book];
                if (idx>=0&&idx<book->march_count) {
                    g_cur_march=idx; g_cur_page=0;
                    g_view=VIEW_SCORE;
                    cache_invalidate(); cache_preload();
                    render_current();
                }
            }
            break;

        case VIEW_SCORE: {
            March *m=&g_books[g_cur_book].marches[g_cur_march];
            if (y>=SH-FOOTER_H) {
                g_prev_view=g_view; g_view=VIEW_SETTINGS; render_current();
            } else if (x<SW/2) {
                if (g_cur_page>0) {
                    g_cur_page--;
                    /* Cache rotieren: next=cur, cur=prev, prev neu laden */
                    ibitmap *tmp = g_img_cache[2];
                    g_img_cache[2] = g_img_cache[1];
                    strncpy(g_img_cache_path[2], g_img_cache_path[1], MAX_PATH_LEN-1);
                    g_img_cache[1] = g_img_cache[0];
                    strncpy(g_img_cache_path[1], g_img_cache_path[0], MAX_PATH_LEN-1);
                    g_img_cache[0] = NULL; g_img_cache_path[0][0]='\0';
                    if (tmp) free(tmp);
                    cache_preload();
                    render_current();
                } else if (g_cur_march > 0) {
                    /* Erste Seite — vorherigen Marsch laden */
                    g_cur_march--;
                    g_cur_page = g_books[g_cur_book].marches[g_cur_march].page_count - 1;
                    if (g_cur_page < 0) g_cur_page = 0;
                    cache_invalidate(); cache_preload();
                    render_current();
                }
            } else {
                if (g_cur_page<m->page_count-1) {
                    g_cur_page++;
                    /* Cache rotieren: prev=cur, cur=next, next neu laden */
                    ibitmap *tmp = g_img_cache[0];
                    g_img_cache[0] = g_img_cache[1];
                    strncpy(g_img_cache_path[0], g_img_cache_path[1], MAX_PATH_LEN-1);
                    g_img_cache[1] = g_img_cache[2];
                    strncpy(g_img_cache_path[1], g_img_cache_path[2], MAX_PATH_LEN-1);
                    g_img_cache[2] = NULL; g_img_cache_path[2][0]='\0';
                    if (tmp) free(tmp);
                    cache_preload();
                    render_current();
                } else if (g_cur_march < g_books[g_cur_book].march_count - 1) {
                    /* Letzte Seite — naechsten Marsch laden */
                    g_cur_march++;
                    g_cur_page = 0;
                    cache_invalidate(); cache_preload();
                    render_current();
                }
            }
            break;
        }

        case VIEW_SETTINGS: {
            int row_h=140,row_x=24,row_w=SW-48,row_y=HEADER_H+20,lbl_w=280,gap=12;
            int bsz=80;
            /* Zurueck */
            if (x>=btn_x(1)&&x<=btn_x(1)+BTN_R&&y>=(HEADER_H-BTN_R)/2&&y<=(HEADER_H-BTN_R)/2+BTN_R) {
                save_config(); g_view=g_prev_view; render_current(); return;
            }
            /* Helligkeit - */
            {
                int bby2=row_y+(row_h-gap-bsz)/2;
                int minus_x=row_x+lbl_w+24;
                if (x>=minus_x&&x<=minus_x+bsz&&y>=bby2&&y<=bby2+bsz) {
                    g_brightness-=BRIGHTNESS_STEP;
                    if (g_brightness<0) g_brightness=0;
                    SetFrontlightState(g_brightness); render_current(); return;
                }
                int bar_w2=row_w-lbl_w-24-bsz*2-20*3-80;
                int plus_x=row_x+lbl_w+24+bsz+20+bar_w2+20;
                if (x>=plus_x&&x<=plus_x+bsz&&y>=bby2&&y<=bby2+bsz) {
                    g_brightness+=BRIGHTNESS_STEP;
                    if (g_brightness>100) g_brightness=100;
                    SetFrontlightState(g_brightness); render_current(); return;
                }
            }
            /* Instrument aendern */
            row_y+=row_h;
            {
                int chg_w=240;
                int chg_x=row_x+row_w-chg_w-20;
                int chg_y2=row_y+(row_h-gap-64)/2;
                if (x>=chg_x&&x<=chg_x+chg_w&&y>=chg_y2&&y<=chg_y2+64) {
                    g_instr_sel=(g_sel_register>=0)?g_sel_register:0; g_list_offset=0;
                    g_view=VIEW_INSTR_REGISTER; render_current(); return;
                }
            }
            /* Sync */
            row_y+=row_h*2;
            if (y>=row_y&&y<=row_y+row_h-gap&&x>=row_x&&x<=row_x+row_w) {
                do_sync(); return;
            }
            break;
        }

        case VIEW_SYNC:
            if (!g_sync_running &&
                x>=SW/2-150&&x<=SW/2+150&&y>=SH/2+80&&y<=SH/2+150) {
                g_view=VIEW_SETTINGS; render_current();
            }
            break;

        case VIEW_INSTR_REGISTER:
            if (x>=btn_x(1)&&x<=btn_x(1)+BTN_R&&y>=by&&y<=by+BTN_R) {
                if (!g_setup_sync_pending) { g_view=VIEW_SETTINGS; render_current(); }
                return;
            }
            if (y>=LIST_TOP&&y<SH-FOOTER_H) {
                int idx=(y-LIST_TOP)/ROW_H+g_list_offset;
                if (idx>=0&&idx<g_filtered_reg_count) {
                    g_instr_sel=idx; g_sel_stimme=0;
                    g_list_offset=0;
                    build_filtered_stimmen(g_filtered_regs[idx]);
                    g_view=VIEW_INSTR_STIMME; render_current();
                }
            }
            break;

        case VIEW_INSTR_STIMME:
            if (x>=btn_x(1)&&x<=btn_x(1)+BTN_R&&y>=by&&y<=by+BTN_R) {
                g_view=VIEW_INSTR_REGISTER; render_current(); return;
            }
            if (y>=LIST_TOP&&y<SH-FOOTER_H) {
                int idx=(y-LIST_TOP)/ROW_H+g_list_offset;
                if (idx>=0&&idx<g_filtered_stimme_count) {
                    if (g_instr_sel<0||g_instr_sel>=g_filtered_reg_count) break;
                    g_sel_register=g_filtered_regs[g_instr_sel];
                    g_sel_stimme=g_filtered_stimmen[idx];
                    save_config();
                    cache_invalidate();
                    if (g_setup_sync_pending) {
                        g_setup_sync_pending=0;
                        do_sync();
                    } else {
                        reload_books();
                        g_view=VIEW_BOOK_SELECT; render_current();
                    }
                }
            }
            break;

        default: break;
    }
}

/* ═══════════════════════════════════════════
   Tasten
   ═══════════════════════════════════════════ */
static void handle_key(int key) {
    switch (g_view) {
        case VIEW_BOOK_SELECT:
            if (key==24) {
                /* Hoch = vorherige Seite */
                if (g_grid_page>0) { g_grid_page--; g_cur_book=g_grid_page*GRID_PER_PAGE; render_current(); }
            } else if (key==25) {
                /* Runter = naechste Seite */
                int total_pages=(g_book_count+GRID_PER_PAGE-1)/GRID_PER_PAGE;
                if (g_grid_page<total_pages-1) { g_grid_page++; g_cur_book=g_grid_page*GRID_PER_PAGE; render_current(); }
            }
            break;
        case VIEW_MARCH_SELECT:
            if (key==24&&g_cur_march>0) { g_cur_march--; ensure_visible(g_cur_march); render_current(); }
            else if (key==25&&g_cur_march<g_books[g_cur_book].march_count-1) { g_cur_march++; ensure_visible(g_cur_march); render_current(); }
            else if (key==IV_KEY_HOME) { g_list_offset=0; g_view=VIEW_BOOK_SELECT; render_current(); }
            break;
        case VIEW_SCORE: {
            March *m=&g_books[g_cur_book].marches[g_cur_march];
            if (key==25) {
                if (g_cur_page<m->page_count-1) {
                    g_cur_page++;
                    ibitmap *tmp=g_img_cache[0];
                    g_img_cache[0]=g_img_cache[1]; strncpy(g_img_cache_path[0],g_img_cache_path[1],MAX_PATH_LEN-1);
                    g_img_cache[1]=g_img_cache[2]; strncpy(g_img_cache_path[1],g_img_cache_path[2],MAX_PATH_LEN-1);
                    g_img_cache[2]=NULL; g_img_cache_path[2][0]='\0';
                    if (tmp) free(tmp);
                    cache_preload(); render_current();
                } else if (g_cur_march<g_books[g_cur_book].march_count-1) {
                    g_cur_march++; g_cur_page=0;
                    cache_invalidate(); cache_preload(); render_current();
                }
            } else if (key==24) {
                if (g_cur_page>0) {
                    g_cur_page--;
                    ibitmap *tmp=g_img_cache[2];
                    g_img_cache[2]=g_img_cache[1]; strncpy(g_img_cache_path[2],g_img_cache_path[1],MAX_PATH_LEN-1);
                    g_img_cache[1]=g_img_cache[0]; strncpy(g_img_cache_path[1],g_img_cache_path[0],MAX_PATH_LEN-1);
                    g_img_cache[0]=NULL; g_img_cache_path[0][0]='\0';
                    if (tmp) free(tmp);
                    cache_preload(); render_current();
                } else if (g_cur_march>0) {
                    g_cur_march--;
                    g_cur_page=g_books[g_cur_book].marches[g_cur_march].page_count-1;
                    if (g_cur_page<0) g_cur_page=0;
                    cache_invalidate(); cache_preload(); render_current();
                }
            }
            else if (key==IV_KEY_HOME) { g_list_offset=0; g_view=VIEW_MARCH_SELECT; render_current(); }
            break;
        }
        case VIEW_SETTINGS:
            if (key==IV_KEY_HOME) { save_config(); g_view=g_prev_view; render_current(); }
            break;
        case VIEW_INSTR_REGISTER:
            if (key==24&&g_instr_sel>0) { g_instr_sel--; ensure_visible(g_instr_sel); render_current(); }
            else if (key==25&&g_instr_sel<g_filtered_reg_count-1) { g_instr_sel++; ensure_visible(g_instr_sel); render_current(); }
            else if (key==IV_KEY_HOME&&!g_setup_sync_pending) { g_view=VIEW_SETTINGS; render_current(); }
            break;
        case VIEW_INSTR_STIMME: {
            if (key==24&&g_sel_stimme>0) { g_sel_stimme--; render_current(); }
            else if (key==25&&g_sel_stimme<g_filtered_stimme_count-1) { g_sel_stimme++; render_current(); }
            else if (key==IV_KEY_HOME) { g_view=VIEW_INSTR_REGISTER; render_current(); }
            break;
        }
        case VIEW_NUMPAD:
            if (key==IV_KEY_HOME) { g_numpad_input[0]='\0'; g_view=VIEW_MARCH_SELECT; render_current(); }
            break;
        default: break;
    }
}

/* ═══════════════════════════════════════════
   Haupt-Handler
   ═══════════════════════════════════════════ */
static int app_handler(int event, int param1, int param2) {
    switch (event) {
        case EVT_INIT:
            SetPanelType(PANEL_DISABLED); SetShowPanelReader(0); SetOrientation(2);
            SW=ScreenWidth(); SH=ScreenHeight(); VROWS=(SH-FOOTER_H-LIST_TOP)/ROW_H;
            { iconfig *cfg=GetGlobalConfig(); if (cfg) { WriteInt(cfg,"keeporient",1); WriteInt(cfg,"orientation",2); SaveConfig(cfg); } }
            g_font_hd=OpenFont("Sans",52,1); g_font_md=OpenFont("Sans",42,1);
            g_font_sm=OpenFont("Sans",36,0); g_font_xs=OpenFont("Sans",28,0);
            load_config();
            build_filtered_regs();
            reload_books();
            render_current(); break;

        case EVT_SHOW:
        case EVT_REPAINT:
        case EVT_FOREGROUND:
            SetPanelType(PANEL_DISABLED); SetShowPanelReader(0); SetOrientation(2);
            SW=ScreenWidth(); SH=ScreenHeight(); VROWS=(SH-FOOTER_H-LIST_TOP)/ROW_H;
            if (!g_font_hd) g_font_hd=OpenFont("Sans",52,1);
            if (!g_font_md) g_font_md=OpenFont("Sans",42,1);
            if (!g_font_sm) g_font_sm=OpenFont("Sans",36,0);
            if (!g_font_xs) g_font_xs=OpenFont("Sans",28,0);
            render_current(); break;

        case EVT_ORIENTATION:
            SetOrientation(2); SW=ScreenWidth(); SH=ScreenHeight();
            VROWS=(SH-FOOTER_H-LIST_TOP)/ROW_H; render_current(); break;

        case EVT_KEYPRESS:  handle_key(param1);         break;
        case EVT_POINTERUP: handle_touch(param1,param2); break;

        case EVT_EXIT:
            save_config();
            SetPanelType(PANEL_ENABLED);
            CloseFont(g_font_hd); CloseFont(g_font_md);
            CloseFont(g_font_sm); CloseFont(g_font_xs);
            g_font_hd=NULL; g_font_md=NULL; g_font_sm=NULL; g_font_xs=NULL;
            { iconfig *cfg=GetGlobalConfig(); if (cfg) { WriteInt(cfg,"keeporient",0); WriteInt(cfg,"orientation",0); SaveConfig(cfg); } }
            break;
    }
    return 0;
}

int main(void) {
    SetOrientation(2);
    InkViewMain(app_handler);
    return 0;
}
