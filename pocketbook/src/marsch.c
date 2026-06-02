#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dirent.h>
#include <sys/stat.h>
#include "../include/marsch.h"

static int cmp_names(const void *a, const void *b) {
    return strcmp((const char *)a, (const char *)b);
}

static int is_image(const char *name) {
    const char *dot = strrchr(name, '.');
    if (!dot) return 0;
    if (strcasecmp(dot, ".hash") == 0) return 0;
    return strcasecmp(dot, ".png")  == 0 ||
           strcasecmp(dot, ".jpg")  == 0 ||
           strcasecmp(dot, ".jpeg") == 0;
}

static void load_pages(March *m, const char *path) {
    DIR *d = opendir(path);
    if (!d) return;
    char names[MAX_PAGES][MAX_NAME_LEN];
    int cnt = 0, i;
    struct dirent *e;
    while ((e = readdir(d)) && cnt < MAX_PAGES)
        if (is_image(e->d_name))
            strncpy(names[cnt++], e->d_name, MAX_NAME_LEN - 1);
    closedir(d);
    qsort(names, cnt, MAX_NAME_LEN, cmp_names);
    m->page_count = cnt;
    for (i = 0; i < cnt; i++)
        snprintf(m->pages[i], MAX_PATH_LEN, "%s/%s", path, names[i]);
}

static void load_marches(MarchBook *book) {
    DIR *d = opendir(book->path);
    if (!d) return;
    char mnames[MAX_MARCHES][MAX_NAME_LEN];
    int cnt = 0, i;
    struct dirent *e;
    struct stat st;
    char tmp[MAX_PATH_LEN];
    while ((e = readdir(d)) && cnt < MAX_MARCHES) {
        if (e->d_name[0] == '.') continue;
        if (strcmp(e->d_name, "order.txt") == 0) continue;
        snprintf(tmp, MAX_PATH_LEN, "%s/%s", book->path, e->d_name);
        if (stat(tmp, &st) == 0 && S_ISDIR(st.st_mode))
            strncpy(mnames[cnt++], e->d_name, MAX_NAME_LEN - 1);
    }
    closedir(d);

    /* order.txt lesen falls vorhanden */
    char order_path[MAX_PATH_LEN];
    snprintf(order_path, sizeof(order_path), "%s/order.txt", book->path);
    FILE *of = fopen(order_path, "r");
    if (of) {
        /* Maersche in der Reihenfolge aus order.txt sortieren */
        char ordered[MAX_MARCHES][MAX_NAME_LEN];
        int ocnt = 0;
        char line[MAX_NAME_LEN];
        while (fgets(line, sizeof(line), of) && ocnt < MAX_MARCHES) {
            /* Zeilenende entfernen */
            int len = strlen(line);
            while (len > 0 && (line[len-1]=='\n'||line[len-1]=='\r')) line[--len]='\0';
            if (len == 0) continue;
            /* Pruefen ob dieser Marsch lokal vorhanden */
            for (i = 0; i < cnt; i++) {
                if (strcmp(mnames[i], line) == 0) {
                    strncpy(ordered[ocnt++], line, MAX_NAME_LEN-1);
                    break;
                }
            }
        }
        fclose(of);
        /* Maersche die nicht in order.txt sind ans Ende anhaengen */
        for (i = 0; i < cnt; i++) {
            int found = 0, j;
            for (j = 0; j < ocnt; j++)
                if (strcmp(ordered[j], mnames[i])==0) { found=1; break; }
            if (!found && ocnt < MAX_MARCHES)
                strncpy(ordered[ocnt++], mnames[i], MAX_NAME_LEN-1);
        }
        book->march_count = ocnt;
        for (i = 0; i < ocnt; i++) {
            char mpath[MAX_PATH_LEN];
            strncpy(book->marches[i].name, ordered[i], MAX_NAME_LEN-1);
            book->marches[i].label[0] = '\0';
            snprintf(mpath, MAX_PATH_LEN, "%s/%s", book->path, ordered[i]);
            load_pages(&book->marches[i], mpath);
        }
        /* labels.txt lesen */
        char labels_path[MAX_PATH_LEN];
        snprintf(labels_path, sizeof(labels_path), "%s/labels.txt", book->path);
        FILE *lf = fopen(labels_path, "r");
        if (lf) {
            char lline[MAX_NAME_LEN];
            int li = 0;
            while (li < ocnt && fgets(lline, sizeof(lline), lf)) {
                int llen = strlen(lline);
                while (llen>0&&(lline[llen-1]=='\n'||lline[llen-1]=='\r')) lline[--llen]='\0';
                strncpy(book->marches[li].label, lline, MAX_NAME_LEN-1);
                li++;
            }
            fclose(lf);
        }
    } else {
        /* Kein order.txt — alphabetisch sortieren */
        qsort(mnames, cnt, MAX_NAME_LEN, cmp_names);
        book->march_count = cnt;
        for (i = 0; i < cnt; i++) {
            char mpath[MAX_PATH_LEN];
            strncpy(book->marches[i].name, mnames[i], MAX_NAME_LEN - 1);
            book->marches[i].label[0] = '\0';
            snprintf(mpath, MAX_PATH_LEN, "%s/%s", book->path, mnames[i]);
            load_pages(&book->marches[i], mpath);
        }
    }
}

/*
 * Neue Struktur:
 * BASE_PATH/Instrument/Marschbuch/Marsch/seite1.png
 * instrument_path = BASE_PATH/Instrument  z.B. /mnt/ext1/marschmusik/Horn_1
 */
void load_books(MarchBook *books, int *book_count, const char *instrument_path) {
    DIR *d = opendir(instrument_path);
    if (!d) { *book_count = 0; return; }
    char bnames[MAX_BOOKS][MAX_NAME_LEN];
    int cnt = 0, i;
    struct dirent *e;
    struct stat st;
    char tmp[MAX_PATH_LEN];
    while ((e = readdir(d)) && cnt < MAX_BOOKS) {
        if (e->d_name[0] == '.') continue;
        snprintf(tmp, MAX_PATH_LEN, "%s/%s", instrument_path, e->d_name);
        if (stat(tmp, &st) == 0 && S_ISDIR(st.st_mode))
            strncpy(bnames[cnt++], e->d_name, MAX_NAME_LEN - 1);
    }
    closedir(d);
    qsort(bnames, cnt, MAX_NAME_LEN, cmp_names);
    *book_count = cnt;
    for (i = 0; i < cnt; i++) {
        strncpy(books[i].name, bnames[i], MAX_NAME_LEN - 1);
        snprintf(books[i].path, MAX_PATH_LEN, "%s/%s", instrument_path, bnames[i]);
        load_marches(&books[i]);
    }
}
