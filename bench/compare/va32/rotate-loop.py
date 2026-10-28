"""m4-visiterm.md §VA32 RA: `tr_rotate` of items of a pointer's size by a loop
of word moves, the one that passes held in a register, with no `memmove`, in a
kept build's copy of the runtime. python3 -I rotate-loop.py BUILD_DIR"""
import pathlib, sys

p = pathlib.Path(sys.argv[1]) / "geng_prim.h"
text = p.read_text()
old = """    char held[64];
    if (front <= sizeof held) {"""
new = """    char held[64];
    if (size == 8 && by == 1) {
        uint64_t *w = (uint64_t *) run, first = w[0];
        for (int32_t k = 0; k + 1 < n; k++) w[k] = w[k + 1];
        w[n - 1] = first;
    } else if (size == 8 && by == n - 1) {
        uint64_t *w = (uint64_t *) run, last = w[n - 1];
        for (int32_t k = n - 1; k > 0; k--) w[k] = w[k - 1];
        w[0] = last;
    } else if (front <= sizeof held) {"""
assert text.count(old) == 1, "geng_prim.h's tr_rotate is not as it was"
p.write_text(text.replace(old, new))
