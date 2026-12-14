/* WTF-8 (geng-lang docs/m4-windows.md D1076): how a Windows name, UTF-16
 * units that need not pair, crosses to Geng as bytes and back. A name that is
 * valid UTF-16 is its UTF-8; a lone surrogate is the three bytes UTF-8 would
 * give it, which no UTF-8 has, so `Bytes.toStringLossy` shows it as U+FFFD
 * and the bytes still name the file. A surrogate pair is always the four
 * bytes of its code point, so one name has one spelling. */

#include "geng_os.h"

geng_bytes *geng_os_wtf8(const wchar_t *units, ptrdiff_t count) {
    if (count < 0) count = (ptrdiff_t) wcslen(units);
    size_t n = 0;
    for (ptrdiff_t k = 0; k < count; k++) {
        uint32_t u = units[k];
        if (u < 0x80) n += 1;
        else if (u < 0x800) n += 2;
        else if (u >= 0xD800 && u < 0xDC00 && k + 1 < count && units[k + 1] >= 0xDC00 && units[k + 1] < 0xE000) {
            n += 4;
            k++;
        } else n += 3;
    }
    geng_bytes *b = geng_os_bytes_alloc(n);
    uint8_t *out = b->data;
    for (ptrdiff_t k = 0; k < count; k++) {
        uint32_t c = units[k];
        if (c >= 0xD800 && c < 0xDC00 && k + 1 < count && units[k + 1] >= 0xDC00 && units[k + 1] < 0xE000) {
            c = 0x10000 + ((c - 0xD800) << 10) + ((uint32_t) units[k + 1] - 0xDC00);
            k++;
        }
        if (c < 0x80) *out++ = (uint8_t) c;
        else if (c < 0x800) {
            *out++ = (uint8_t) (0xC0 | (c >> 6));
            *out++ = (uint8_t) (0x80 | (c & 0x3F));
        } else if (c < 0x10000) {
            *out++ = (uint8_t) (0xE0 | (c >> 12));
            *out++ = (uint8_t) (0x80 | ((c >> 6) & 0x3F));
            *out++ = (uint8_t) (0x80 | (c & 0x3F));
        } else {
            *out++ = (uint8_t) (0xF0 | (c >> 18));
            *out++ = (uint8_t) (0x80 | ((c >> 12) & 0x3F));
            *out++ = (uint8_t) (0x80 | ((c >> 6) & 0x3F));
            *out++ = (uint8_t) (0x80 | (c & 0x3F));
        }
    }
    return b;
}

/* The code point at `*at`, moving past it, or -1 when the bytes there are not
 * WTF-8: UTF-8's rules, with a surrogate's three bytes allowed, since a lone
 * one is how a lone unit is spelled. */
static int32_t next_point(const uint8_t *s, size_t n, size_t *at) {
    size_t k = *at;
    uint8_t b = s[k];
    int32_t c;
    size_t more;
    if (b < 0x80) {
        *at = k + 1;
        return b;
    }
    if (b >= 0xC2 && b <= 0xDF) c = b & 0x1F, more = 1;
    else if (b >= 0xE0 && b <= 0xEF) c = b & 0x0F, more = 2;
    else if (b >= 0xF0 && b <= 0xF4) c = b & 0x07, more = 3;
    else return -1;
    for (size_t j = 1; j <= more; j++) {
        if (k + j >= n || (s[k + j] & 0xC0) != 0x80) return -1;
        c = (c << 6) | (s[k + j] & 0x3F);
    }
    if ((more == 2 && c < 0x800) || (more == 3 && (c < 0x10000 || c > 0x10FFFF))) return -1;
    *at = k + 1 + more;
    return c;
}

wchar_t *geng_os_wide(geng_bytes *bytes, int *code) {
    const uint8_t *s = bytes->data;
    size_t n = (size_t) bytes->length;
    /* At most a unit a byte, and the NUL. */
    wchar_t *w = geng_alloc_atomic((n + 1) * sizeof *w, GENG_HEADER_RAW((n + 1) * sizeof *w));
    size_t used = 0;
    int high_before = 0;
    for (size_t at = 0; at < n;) {
        size_t start = at;
        int32_t c = next_point(s, n, &at);
        if (c < 0) {
            *code = GENG_OS_NOT_WTF8;
            return NULL;
        }
        if (c == 0) {
            *code = GENG_OS_NUL_IN_PATH;
            return NULL;
        }
        /* A high surrogate's bytes then a low one's are a pair spelled as two,
         * which WTF-8 spells as one code point's four. */
        int low = c >= 0xDC00 && c < 0xE000;
        if (low && high_before) {
            *code = GENG_OS_NOT_WTF8;
            return NULL;
        }
        high_before = c >= 0xD800 && c < 0xDC00 && at - start == 3;
        if (c >= 0x10000) {
            c -= 0x10000;
            w[used++] = (wchar_t) (0xD800 + (c >> 10));
            w[used++] = (wchar_t) (0xDC00 + (c & 0x3FF));
        } else {
            w[used++] = (wchar_t) c;
        }
    }
    w[used] = 0;
    return w;
}
