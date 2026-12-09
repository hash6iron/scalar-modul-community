/* SCALAR MODUL Studio: the calculator's own sheet engine (sheet.c) built as a
 * desktop library. The host (Python) supplies evaluation; pictures and the
 * 6x12 font are handled here exactly as in the firmware. */
#include "sheet.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "font1.h"
#include "units.h"
#include "stats.h"

#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API __attribute__((visibility("default")))
#endif

static char base_dir[1024];
static uint8_t bmp_row[1024];

static uint32_t le32(const uint8_t *p) { return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }

/* Same rules as sheet_host_image in the firmware: 4-bit BMP, width <= 304. */
static bool host_image(const char *name, unsigned *width_out, unsigned *height_out, uint16_t palette[16],
                       uint8_t *pixels, size_t capacity)
{
    if (strstr(name, "..") || name[0] == '/') return false;
    char path[1400];
    snprintf(path, sizeof(path), "%s/%s", base_dir, name);
    FILE *file = fopen(path, "rb");
    if (!file) return false;
    uint8_t header[54], colors[64];
    bool valid = fread(header, 1u, 54u, file) == 54u && header[0] == 'B' && header[1] == 'M';
    const uint32_t offset = valid ? le32(header + 10u) : 0u;
    const int32_t width = valid ? (int32_t)le32(header + 18u) : 0;
    const int32_t height = valid ? (int32_t)le32(header + 22u) : 0;
    if (valid && (le32(header + 14u) != 40u || (header[28] | header[29] << 8) != 4u || le32(header + 30u) != 0u)) valid = false;
    const uint32_t count = valid ? le32(header + 46u) : 0u;
    if (width < 1 || width > 304 || height < 1 || height > 400 || count > 16u) valid = false;
    memset(colors, 0, sizeof(colors));
    const size_t entries = (count ? count : 16u) * 4u;
    if (valid) valid = fread(colors, 1u, entries, file) == entries;
    const size_t packed = ((size_t)width + 1u) / 2u, stride = (((size_t)width + 7u) / 8u) * 4u;
    if (valid && packed * (size_t)height > capacity) valid = false;
    for (unsigned i = 0u; i < 16u; ++i)
        palette[i] = (uint16_t)(((colors[i * 4u + 2u] >> 3) << 11) | ((colors[i * 4u + 1u] >> 2) << 5) | (colors[i * 4u] >> 3));
    if (valid) valid = fseek(file, (long)offset, SEEK_SET) == 0;
    for (int32_t row = height - 1; valid && row >= 0; --row) {
        valid = fread(bmp_row, 1u, stride, file) == stride;
        memcpy(pixels + (size_t)row * packed, bmp_row, packed);
    }
    fclose(file);
    if (valid) { *width_out = (unsigned)width; *height_out = (unsigned)height; }
    return valid;
}

/* lcd_glyph_6x12 of the firmware: the 8x12 font with its two emptiest columns removed. */
static void glyph_6x12(const unsigned char *font, unsigned char character, unsigned char rows[12])
{
    for (unsigned row = 0; row < 12u; ++row) rows[row] = 0u;
    if (font[0] != 8 || font[1] != 12 || character < font[2] || character >= font[2] + font[3]) return;
    const unsigned char *source = font + 4u + (size_t)(character - font[2]) * 12u;
    unsigned ink[8] = {0};
    bool removed[8] = {false};
    for (unsigned row = 0; row < 12u; ++row)
        for (unsigned column = 0; column < 8u; ++column) if (source[row] & (0x80u >> column)) ink[column]++;
    for (unsigned n = 0; n < 2u; ++n) {
        int best = -1;
        for (unsigned column = 0; column < 8u; ++column) {
            if (removed[column]) continue;
            const unsigned edge = column < 7u - column ? column : 7u - column;
            const unsigned best_edge = best < 0 ? 8u : (unsigned)best < 7u - (unsigned)best ? (unsigned)best : 7u - (unsigned)best;
            if (best < 0 || ink[column] < ink[best] || (ink[column] == ink[best] && edge < best_edge)) best = (int)column;
        }
        removed[best] = true;
    }
    for (unsigned row = 0; row < 12u; ++row)
        for (unsigned column = 0; column < 8u; ++column)
            if (!removed[column]) rows[row] = (unsigned char)(rows[row] << 1 | (source[row] >> (7u - column) & 1u));
}

typedef bool (*eval_fn)(const char *, double, double *);
typedef bool (*cond_fn)(const char *, bool *);
typedef bool (*set_fn)(const char *, double);
typedef bool (*cas_fn)(const char *, const char *, const char *, char *, size_t);
typedef bool (*num_fn)(const char *, double *);
typedef void (*fmt_fn)(double, int, char *, size_t);

API unsigned studio_version(void) { return 1u; }
API size_t studio_size(void) { return sizeof(sheet_t); }
API sheet_t *studio_new(void) { return (sheet_t *)calloc(1u, sizeof(sheet_t)); }
API void studio_free(sheet_t *s) { free(s); }

/* Returns true if the sheet parses. source is UTF-8, max 12 KB. */
API bool studio_open(sheet_t *s, const char *source, const char *directory, eval_fn e, cond_fn c, set_fn st, cas_fn cs,
                     num_fn n, fmt_fn f, bool english)
{
    memset(s, 0, sizeof(*s));
    snprintf(base_dir, sizeof(base_dir), "%s", directory ? directory : ".");
    s->host = (sheet_host_t){e, c, st, cs, n, f, host_image, english};
    for (unsigned i = 0u; i < 96u; ++i) glyph_6x12((const unsigned char *)font1, (unsigned char)(32u + i), s->glyphs[i]);
    const size_t length = strlen(source);
    if (length >= SHEET_SOURCE - 2u) { snprintf(s->error, sizeof(s->error), "%s", english ? "Sheet larger than 12 KB" : "Hoja de mas de 12 KB"); s->error_line = 1; return false; }
    memcpy(s->source, source, length + 1u);
    return sheet_parse(s);
}

API const uint16_t *studio_render(sheet_t *s, int top, int rows) { sheet_render(s, top, rows); return s->band; }
API bool studio_calculate(sheet_t *s) { return sheet_calculate(s); }
API int studio_key(sheet_t *s, int key) { unsigned dirty[2]; return (int)sheet_key(s, key, dirty); }
API int studio_height(sheet_t *s) { return s->height; }
API int studio_scroll(sheet_t *s) { return s->scroll; }
API void studio_set_scroll(sheet_t *s, int y) { s->scroll = y; }
API const char *studio_error(sheet_t *s) { return s->error; }
API unsigned studio_error_line(sheet_t *s) { return s->error_line; }
API const char *studio_status(sheet_t *s) { return s->status; }
API bool studio_status_error(sheet_t *s) { return s->status_error; }
API const char *studio_title(sheet_t *s) { return s->title; }
API const char *studio_category(sheet_t *s) { return s->category; }
API bool studio_calculated(sheet_t *s) { return s->calculated; }
/* Usage figures for the validator. */
API void studio_usage(sheet_t *s, unsigned out[8])
{
    out[0] = s->item_count; out[1] = SHEET_ITEMS; out[2] = s->field_count; out[3] = SHEET_FIELDS;
    out[4] = s->image_count; out[5] = SHEET_IMAGES; out[6] = (unsigned)s->pixels_used; out[7] = SHEET_PIXELS;
}

/* Unit conversion of the firmware (src/units.c), for CONVERT in the preview. */
API int studio_units_convert(double value, const char *from, const char *to, double *out) { return (int)units_convert(value, from, to, out); }

/* Distributions and combinatorics of the firmware (src/stats.c). 1: ok, 0: wrong arguments, -1: unknown name. */
API int studio_stats(const char *name, const double *arguments, unsigned count, double *result)
{
    unsigned lo, hi;
    const unsigned length = (unsigned)strlen(name);
    if (!stats_arity(name, length, &lo, &hi)) return -1;
    return stats_call(name, length, arguments, count, result) ? 1 : 0;
}
API double studio_ttest(const double *x, unsigned nx, const double *y, unsigned ny, double mu0)
{
    return y ? stats_ttest2(x, nx, y, ny, NULL, NULL) : stats_ttest1(x, nx, mu0, NULL, NULL);
}
