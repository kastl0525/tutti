#ifndef LOADIMG_H
#define LOADIMG_H
#include <inkview.h>
#include <string.h>

static ibitmap *load_image(const char *path) {
    const char *dot = strrchr(path, '.');
    if (!dot) return NULL;
    if (strcasecmp(dot, ".png") == 0)
        return LoadPNG(path, 0);
    if (strcasecmp(dot, ".jpg") == 0 || strcasecmp(dot, ".jpeg") == 0)
        return LoadJPEG(path, 1264, 1680, 0, 0, 1);
    return LoadPNG(path, 0);
}
#endif
