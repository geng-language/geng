/* The eight `str_` primitives whose offsets are the backend's (§Z3), which
 * `gen.js`'s table cannot carry: a byte offset here and on the BEAM, a code
 * unit offset on JavaScript. Each row is `geng_prim_rules.erl`'s, which pinned
 * the BEAM's byte offsets (§BM19.8), so the two UTF-8 backends answer the same
 * number; what pins them to JavaScript is the corpus, which compares the
 * compositions a program can observe (docs/m3-native.md §NA22).
 */

#define GENG_TRUE 0
#define GENG_FALSE 1

#include <stdio.h>
#include <string.h>

#include "geng_prim.h"

static int failures, rows;

static void *s(const char *bytes, int32_t n) {
    geng_bytes *b = geng_bytes_new(n);
    memcpy(b->data, bytes, (size_t) n);
    return b;
}

#define S(lit) s(lit, (int32_t) (sizeof lit - 1))

static void row(const char *name, long want, long got) {
    rows++;
    if (want != got) {
        failures++;
        printf("FAIL %s: wanted %ld, got %ld\n", name, want, got);
    }
}

int main(void) {
    void *cafe = S("caf\xC3\xA9");
    void *astral = S("a\xF0\x9F\x99\x82" "b");

    row("str_end: is a byte offset and not a length in characters", 5, geng_prim_str_end(cafe));
    row("str_end: an astral character is four bytes", 6, geng_prim_str_end(astral));

    int32_t a = geng_prim_str_next(astral, 0), b = geng_prim_str_next(astral, a);
    row("str_next: over an ASCII byte", 1, a);
    row("str_next: over an astral character", 5, b);
    row("str_next: to the end", 6, geng_prim_str_next(astral, b));
    a = geng_prim_str_prev(astral, 6);
    b = geng_prim_str_prev(astral, a);
    row("str_prev: is str_next backwards", 5, a);
    row("str_prev: over an astral character", 1, b);
    row("str_prev: to the start", 0, geng_prim_str_prev(astral, b));

    row("str_char_at: decodes the sequence at the offset", 0x1F642, geng_prim_str_char_at(astral, 1));
    row("str_char_at: an ASCII byte", 'a', geng_prim_str_char_at(astral, 0));

    row("str_offset_to_index: counts characters before the offset", 2, geng_prim_str_offset_to_index(astral, 5));
    row("str_offset_to_index: of the end is the length", 4, geng_prim_str_offset_to_index(cafe, 5));

    row("str_slice: is a byte slice", 1, geng_string_equal(geng_prim_str_slice(astral, 1, 5), S("\xF0\x9F\x99\x82")));
    row("str_slice: the whole string", 1, geng_string_equal(geng_prim_str_slice(S("abc"), 0, 3), S("abc")));
    row("str_slice: an empty run", 0, geng_prim_str_end(geng_prim_str_slice(S("abc"), 1, 1)));

    row("str_find: the bytes inside a character are found as bytes", 1,
        geng_prim_str_find(S("\xF0\x9F\x99\x82"), S("\x9F\x99\x82"), 0));
    row("str_find: but they are not a String, which is what makes it moot", GENG_FALSE,
        geng_prim_str_utf8_valid(S("\x9F\x99\x82")));
    row("str_find: a character is found at its own offset and no other", 1,
        geng_prim_str_find(S("a\xC3\xA9" "a"), S("\xC3\xA9"), 0));
    row("str_find: from an offset past the first match", 3, geng_prim_str_find(S("abcabc"), S("abc"), 1));
    row("str_find: absent is -1", -1, geng_prim_str_find(S("abc"), S("d"), 0));
    row("str_find: the empty needle is found at the offset", 1, geng_prim_str_find(S("abc"), S(""), 1));
    row("str_find: the empty needle, past the end, at the end", 3, geng_prim_str_find(S("abc"), S(""), 9));

    row("str_find_last: overlapping matches are matches", 1, geng_prim_str_find_last(S("aaa"), S("aa"), 1));
    row("str_find_last: a match may end past the offset", 3, geng_prim_str_find_last(S("abcabc"), S("abc"), 3));
    row("str_find_last: nothing at or before the offset is -1", -1, geng_prim_str_find_last(S("abc"), S("c"), 0));

    printf("%d rows: %d failed\n", rows, failures);
    return failures ? 1 : 0;
}
