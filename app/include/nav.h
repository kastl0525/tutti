/* Page navigation inside a book. Pure, host-tested. */
#ifndef TUTTI_NAV_H
#define TUTTI_NAV_H

#include "manifest.h"

typedef struct { int march, page; } NavPos;

/* Next/previous page; crosses march boundaries and skips marches without
 * pages. At either end the position stays. 1 if moved, 0 otherwise. */
int nav_next(const Book *b, NavPos *p);
int nav_prev(const Book *b, NavPos *p);

/* First page of march, or of the next march with pages. 0 if none. */
int nav_open(const Book *b, int march, NavPos *p);

/* Numpad input -> march index: exact (case-insensitive) label match first,
 * else a 1-based position if input is a number. -1 if nothing matches. */
int nav_by_label(const Book *b, const char *input);

/* Keys the numpad needs besides 0-9 and a-c: every other ASCII letter or sign used in the labels of b,
 * lower case, sorted, each once. Fills out (size n, always terminated), returns the count. */
int nav_extra_keys(const Book *b, char *out, int n);

#endif
