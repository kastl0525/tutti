#include "nav.h"
#include "util.h"

#include <ctype.h>
#include <string.h>

int nav_open(const Book *b, int march, NavPos *p) {
    int m;
    for (m = march < 0 ? 0 : march; m < b->n_marches; m++)
        if (b->marches[m].n_pages > 0) { p->march = m; p->page = 0; return 1; }
    return 0;
}

int nav_next(const Book *b, NavPos *p) {
    if (p->march < 0 || p->march >= b->n_marches) return 0;
    if (p->page + 1 < b->marches[p->march].n_pages) { p->page++; return 1; }
    {
        NavPos q;
        if (!nav_open(b, p->march + 1, &q)) return 0;
        *p = q;
        return 1;
    }
}

int nav_prev(const Book *b, NavPos *p) {
    int m;
    if (p->march < 0 || p->march >= b->n_marches) return 0;
    if (p->page > 0) { p->page--; return 1; }
    for (m = p->march - 1; m >= 0; m--)
        if (b->marches[m].n_pages > 0) {
            p->march = m;
            p->page = b->marches[m].n_pages - 1;
            return 1;
        }
    return 0;
}

static int eq_nocase(const char *a, const char *b) {
    /* spaces do not count: "31 d" is typed as 31d */
    for (;; a++, b++) {
        while (*a == ' ') a++;
        while (*b == ' ') b++;
        if (tolower((unsigned char)*a) != tolower((unsigned char)*b)) return 0;
        if (!*a) return 1;
    }
}

int nav_by_label(const Book *b, const char *input) {
    int i, pos;
    if (!input || !input[0]) return -1;
    for (i = 0; i < b->n_marches; i++)
        if (b->marches[i].label[0] && eq_nocase(b->marches[i].label, input)) return i;
    pos = parse_pos_int(input, strlen(input), 100000);
    return (pos >= 1 && pos <= b->n_marches) ? pos - 1 : -1;
}

int nav_extra_keys(const Book *b, char *out, int n) {
    char used[128];
    int i, c, count = 0;
    memset(used, 0, sizeof used);
    for (i = 0; i < b->n_marches; i++) {
        const char *s;
        for (s = b->marches[i].label; *s; s++)
            if ((unsigned char)*s < 128) used[tolower((unsigned char)*s)] = 1;
    }
    for (c = '!'; c < 127 && count < n - 1; c++)
        if (used[c] && !isdigit(c) && !(c >= 'a' && c <= 'c')) out[count++] = (char)c;
    out[count] = '\0';
    return count;
}
