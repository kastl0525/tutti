/* Manifest of one instrument (GET /api/device/manifest/{instrument}) and the
 * on-device paths derived from ids. Book and march names never appear in a
 * path. Pure, host-tested. */
#ifndef TUTTI_MANIFEST_H
#define TUTTI_MANIFEST_H

#include <stddef.h>

#define MAX_BOOKS    24
#define MAX_MARCHES  150
#define MAX_PAGES    16
#define MANIFEST_MAX_BYTES (8 * 1024 * 1024)

typedef struct {
    int  id;
    char name[128];
    char label[32];              /* display number ("31a"), "" = none */
    int  page_ids[MAX_PAGES];
    char hashes[MAX_PAGES][65];  /* SHA-256, lower-case hex */
    int  n_pages;
} March;

typedef struct {
    int   id;
    char  name[128];
    March marches[MAX_MARCHES];
    int   n_marches;
} Book;

/* ~4.6 MB: allocate statically or on the heap, never on the stack. */
typedef struct {
    char generated_at[40];
    Book books[MAX_BOOKS];
    int  n_books;
    int  dropped;  /* entries skipped (invalid) or cut off (over a MAX_*) */
} Manifest;

/* Parses the documented shape. -1 if json is not valid JSON, not an object
 * or has no "books" array (m is then empty). Invalid entries (id not a
 * positive integer, hash not 64 hex digits) are skipped, too many entries
 * are cut off, both counted in m->dropped. Too long strings are cut on a
 * UTF-8 boundary. Order is kept as sent by the server. */
int manifest_parse(const char *json, Manifest *m);
int manifest_load(const char *path, Manifest *m);

int manifest_page_count(const Manifest *m);

/* Paths; instr must be a catalog id, page_id > 0. On error out = "" and -1. */
int instrument_dir(const char *base, const char *instr, char *out, size_t n);
int pages_dir(const char *base, const char *instr, char *out, size_t n);
int manifest_path(const char *base, const char *instr, char *out, size_t n);
int page_path_in(const char *pages_dir_path, int page_id, char *out, size_t n);
/* TUTTI_DIR "/<instr>/pages/<page_id>.png" */
int page_path(const char *instr, int page_id, char *out, size_t n);

#endif
