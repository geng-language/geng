#!/usr/bin/env python3
"""Puts exp.inc's frees into a build's copy of the runtime and its C.

    ./exp.py DIR.native-build
    sh DIR.native-build/compile.sh OUT
    GENG_EXP=0|1|2|3 [GENG_EXP_STATS=1] OUT ...

Mode 1 is the runtime's alone (geng_transient_copy). Mode 2 needs the sites
below, the appends whose first operand is an accumulator threaded once
through its loop and started empty or from a value of its own: the
stand-in for a proof, as bench/owned-free's set was (m4-free.md §FR3).
Every site is checked to be read before nothing else after the append, in
m4-dies-old.md.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# (what, regex of the call's text up to its first argument's end)
SITES = [
    # visiterm Vt.Resize.joinLines: `j.line ++ kept ++ ...`, j threaded once
    ("joinLines' line", r"geng_prim_arr_append\(\(\(struct geng_r_cursor_P__line_P__lineMarks_P__lines_P__marks_P__saved_P \*\) v_j_\w+\)->f_line,"),
    # visiterm Vt.View.evict: `Array.pushLast n w.work`, w moved
    ("evict's work", r"geng_prim_arr_append\(\(\(struct geng_r_cells_P__work_P \*\) \w+\)->f_work,"),
    # c-backend Geng.C.Print.lineDirectives: `acc.out ++ ...` in Array.foldl
    ("lineDirectives' out", r"geng_prim_str_append\(\(\(struct geng_r_geng_I4__lines_I4__out_P__want_P \*\) \w+\)->f_out,"),
]


def edit(text: str, old: str, new: str, count: int = 1) -> str:
    found = text.count(old)
    if found != count:
        sys.exit(f"!! expected {count} of {old!r}, found {found}")
    return text.replace(old, new)


def function_text(text: str, name: str) -> tuple[int, int]:
    start = text.index(f"static inline void *{name}(")
    end = text.index("\n}\n", start) + 3
    return start, end


def main() -> None:
    build = Path(sys.argv[1])
    prim = (build / "geng_prim.h").read_text()
    if "geng_exp_mode" in prim:
        sys.exit(f"!! {build} already has the experiment")
    decls = "extern unsigned long long geng_exp_tag, geng_exp_join_epoch;\nint geng_exp_mode(void);\nvoid geng_exp_u_made(void *block);\nvoid geng_exp_outgrown(void *buffer);\nvoid geng_exp_u_outgrown(void *block);\n"
    # Mode 1, in geng_transient_copy.
    prim = decls + prim
    prim = edit(prim, "static GENG_UNUSED geng_array *geng_transient_copy(geng_transient *t, int32_t end, size_t size, int pointers) {\n",
                "static GENG_UNUSED geng_array *geng_transient_copy(geng_transient *t, int32_t end, size_t size, int pointers) {\n    int exp_mine = t->state == GENG_TR_MINE;\n")
    prim = edit(prim, "    t->link = fresh;\n    t->items = (char *) GENG_ITEMS(fresh);\n",
                "    t->link = fresh;\n    t->items = (char *) GENG_ITEMS(fresh);\n    if (exp_mine && old != fresh) geng_exp_outgrown(old);\n")
    # Mode 2's appends, copies of the two that note what they make.
    s, e = function_text(prim, "geng_prim_arr_append")
    arr = prim[s:e].replace("geng_prim_arr_append(", "geng_exp_arr_append_u(")
    arr = edit(arr, "        memcpy(data + (size_t) a->length * size, GENG_ITEMS(b), (size_t) b->length * size);\n    }\n",
               "        memcpy(data + (size_t) a->length * size, GENG_ITEMS(b), (size_t) b->length * size);\n"
               "        if (geng_exp_mode() & 2) {\n            geng_exp_u_made(buf);\n"
               "            if (ablock->form == GENG_ARRAY_BUFFER && !ablock->pointers) geng_exp_u_outgrown(ablock);\n        }\n    }\n")
    s2, e2 = function_text(prim, "geng_prim_str_append")
    st = prim[s2:e2].replace("geng_prim_str_append(", "geng_exp_str_append_u(")
    st = edit(st, "        memcpy(data + x->length, y->data, (size_t) y->length);\n    }\n",
              "        memcpy(data + x->length, y->data, (size_t) y->length);\n"
              "        if (geng_exp_mode() & 2) {\n            geng_exp_u_made(buf);\n            if (x->buffer) geng_exp_u_outgrown(x->buffer);\n        }\n    }\n")
    at = max(e, e2)
    prim = prim[:at] + "\n" + arr + "\n" + st + prim[at:]
    (build / "geng_prim.h").write_text(prim)

    c = (build / "geng.c").read_text()
    (build / "geng.c").write_text(c + "\n" + (HERE / "exp.inc").read_text())

    p = (build / "program.c").read_text()
    for k, (what, pattern) in enumerate(SITES, 1):
        tagged = lambda m: (m.group(0).replace("geng_prim_arr_append(", f"(geng_exp_tag = {k}ull << 32, geng_exp_arr_append_u)(")
                            .replace("geng_prim_str_append(", f"(geng_exp_tag = {k}ull << 32, geng_exp_str_append_u)("))
        p, n = re.subn(pattern, tagged, p)
        print(f"{what}: {n}")
    # core's String.join: the fold it calls threads `acc ++ sep ++ string`.
    m = re.search(r"\nstatic void \* g_core__String__join\([^;{]*\) \{\n.*?\n\}\n", p, re.S)
    if m:
        helper = re.search(r"(g_core__String__foldlHelp_dq\d+)\(", m.group(0))
        if helper:
            name = helper.group(1)
            fm = re.search(r"\nstatic void \* " + name + r"\([^;{]*\) \{\n.*?\n\}\n", p, re.S)
            body = fm.group(0)
            k = len(SITES) + 1
            new, n = re.subn(r"geng_prim_str_append\(", f"(geng_exp_tag = ({k}ull << 32) | geng_exp_join_epoch, geng_exp_str_append_u)(", body)
            p = p.replace(body, new)
            join = m.group(0)
            opened = join.index("{\n") + 2
            p = p.replace(join, join[:opened] + "    geng_exp_join_epoch++;\n" + join[opened:])
            print(f"String.join's fold {name}: {n}")
    (build / "program.c").write_text(p)


if __name__ == "__main__":
    main()
