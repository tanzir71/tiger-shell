// cc -O3 -ffast-math -fopenmp weave.c -o weave -lpng -lm
// Reuse the supplied height field and lighting; encode directly to a lossless PNG.
#define TIGER_WEAVE
#include <stdio.h>
#include <stdlib.h>

// One byte per percent completed across the two passes. Reserve the end for PNG encoding.
static FILE *progress;
static void woven_row(int height) {
    static int rows, percent;
    if (!progress) return;
    #pragma omp critical
    {
        int done = ++rows * 49 / height;
        while (percent < done) {
            fputc('.', progress);
            fflush(progress);
            percent++;
        }
    }
}

#include "delta.c"
#include <png.h>
#include <stdint.h>

static int valid_number(const char *text, double max, int decimal) {
    char *end = NULL;
    const char *allowed = decimal ? "-.0123456789" : "0123456789";
    if (!*text || text[strspn(text, allowed)] || strlen(text) > 24) return 0;
    double value = strtod(text, &end);
    return !*end && value >= -max && value <= max;
}

int main(int argc, char **argv) {
    if (argc != 21 || !valid_number(argv[2], 16384, 0) ||
        !valid_number(argv[3], 16384, 0) || !valid_number(argv[4], UINT32_MAX, 0) ||
        !valid_number(argv[18], 1000, 0)) return 2;
    int width = atoi(argv[2]), height = atoi(argv[3]);
    if (width < 64 || height < 64 || width * height > 40000000) return 2;
    for (int i = 5; i < argc; i++) {
        if (i >= 11 && i <= 15) {
            if (strlen(argv[i]) != 6 || strspn(argv[i], "0123456789ABCDEFabcdef") != 6) return 2;
        } else if (i != 18 && !valid_number(argv[i], 10, 1)) return 2;
    }
    const char *file = getenv("TIGER_WEAVE_PROGRESS");
    if (file) progress = fopen(file, "wx");
    unsigned char *pixels = render(argc, argv, width, height);
    if (progress) fclose(progress);
    if (!pixels) {
        fputs("Could not draw the wallpaper. Check available memory.\n", stderr);
        return 1;
    }
    png_image image = {0};
    image.version = PNG_IMAGE_VERSION;
    image.width = width;
    image.height = height;
    image.format = PNG_FORMAT_RGB;
    int ok = png_image_write_to_file(&image, argv[1], 0, pixels, 0, NULL);
    if (!ok) fprintf(stderr, "Could not save the wallpaper: %s\n", image.message);
    png_image_free(&image);
    free(pixels);
    return ok ? 0 : 1;
}
