/* Three-slot LRU cache for page bitmaps (current, next, previous). Generic
 * over the loader so it is host-tested; the device passes LoadPNG/free. */
#ifndef TUTTI_IMAGE_CACHE_H
#define TUTTI_IMAGE_CACHE_H

#define IC_SLOTS 3

typedef void *(*IcLoadFn)(const char *path);
typedef void (*IcFreeFn)(void *img);

typedef struct {
    int key[IC_SLOTS];             /* page id, 0 = empty */
    void *img[IC_SLOTS];
    unsigned long used[IC_SLOTS];
    unsigned long tick;
    IcLoadFn load;
    IcFreeFn release;
} ImageCache;

void ic_init(ImageCache *c, IcLoadFn load, IcFreeFn release);
/* Cached image for key, loading path on a miss (evicts the least recently
 * used slot). NULL if loading fails; failures are not cached. */
void *ic_get(ImageCache *c, int key, const char *path);
void ic_clear(ImageCache *c);

#endif
