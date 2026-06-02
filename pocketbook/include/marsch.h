#ifndef MARSCH_H
#define MARSCH_H

#define BASE_PATH      "/mnt/ext1/marschmusik"
#define MAX_BOOKS      32
#define MAX_MARCHES    128
#define MAX_PAGES      32
#define MAX_NAME_LEN   128
#define MAX_PATH_LEN   512

typedef struct {
    char name[MAX_NAME_LEN];
    char label[MAX_NAME_LEN];  /* Anzeigenummer vom Web-Interface, z.B. "31a" */
    char pages[MAX_PAGES][MAX_PATH_LEN];
    int  page_count;
} March;

typedef struct {
    char  name[MAX_NAME_LEN];
    char  path[MAX_PATH_LEN];
    March marches[MAX_MARCHES];
    int   march_count;
} MarchBook;

/* instrument_path = vollstaendiger Pfad z.B. /mnt/ext1/marschmusik/Horn_1 */
void load_books(MarchBook *books, int *book_count, const char *instrument_path);

#endif
