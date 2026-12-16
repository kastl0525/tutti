#include "image_cache.h"

#include <string.h>

void ic_init(ImageCache *c, IcLoadFn load, IcFreeFn release) {
    memset(c, 0, sizeof *c);
    c->load = load;
    c->release = release;
}

void *ic_get(ImageCache *c, int key, const char *path) {
    int i, victim = 0;
    void *img;
    for (i = 0; i < IC_SLOTS; i++)
        if (c->img[i] && c->key[i] == key) {
            c->used[i] = ++c->tick;
            return c->img[i];
        }
    img = c->load(path);
    if (!img) return NULL;
    for (i = 0; i < IC_SLOTS; i++) {
        if (!c->img[i]) { victim = i; break; }
        if (c->used[i] < c->used[victim]) victim = i;
    }
    if (c->img[victim]) c->release(c->img[victim]);
    c->img[victim] = img;
    c->key[victim] = key;
    c->used[victim] = ++c->tick;
    return img;
}

void ic_clear(ImageCache *c) {
    int i;
    for (i = 0; i < IC_SLOTS; i++) {
        if (c->img[i]) c->release(c->img[i]);
        c->img[i] = NULL;
        c->key[i] = 0;
        c->used[i] = 0;
    }
}
