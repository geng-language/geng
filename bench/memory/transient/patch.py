#!/usr/bin/env python3
"""D518's `Dict` transient by hand (docs/m3-inplace.md §IP3): each `Dict`
program's own emitted C, with its loop's `Dict.set` or `Dict.update` call
replaced by `dict_t.h`'s in-place twin and the loop's function wrapped in an
owner, compiled again as `geng make` compiled it.

    ./patch.py                  map_sum, word_count and cache
    ./patch.py --only cache

Run `../run.py build --only map_sum,word_count,cache` first. Each program
gets two variants beside `run.py`'s: `transient`, with the runtime as
`geng make` builds it (the nursery, D561), and `transient-nn`, with
`-DGENG_NO_NURSERY` (Boehm alone, as `run.py`'s `boehm` column is). Time
them with `../run.py time --columns node,stock,transient,boehm,transient-nn`,
which holds each answer to node's first.

The replacements name the specialisations the fork emitted at the time of
writing; a call or a definition that is not found once stops the script.
"""

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
import importlib.util  # noqa: E402

# bench/memory/run.py, which imports the harness's own `run`.
_spec = importlib.util.spec_from_file_location("memrun", HERE.parent / "run.py")
memrun = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(memrun)
run, WORK, sh = memrun.run, memrun.WORK, memrun.sh

I4I4 = "geng_d_core__Dict__Dict__I4I4"
PI4 = "geng_d_core__Dict__Dict__PI4"
MAYBE = "geng_d_core__Maybe__Maybe__I4"


def spec(name, node, key, cmp, update=True):
    """One specialisation of dict_t.h."""
    lines = [
        f"#define T_NAME {name}",
        f"#define T_NODE {node}__c0",
        f"#define T_NEW geng_new_{node}__c0",
        f"#define T_EMPTY geng_static_{node}__c1",
        f"#define T_KEY {key}",
        "#define T_VAL int32_t",
        "#define T_VAL_PTR 0",
        f"#define T_CMP(a, b) ({cmp})",
        "#define T_ALTER(f, m) geng_apply_P_P((f), (m))",
        f"#define T_NOTHING ((void *) &geng_static_{MAYBE}__c1)",
        f"#define T_JUST(v) geng_new_{MAYBE}__c0(v)",
        f"#define T_JUST_VALUE(m) (((struct {MAYBE}__c0 *) (m))->f0)",
        '#define T_REMOVE(k, f, d) (geng_crash("a transient removal (not in the prototype)"), (d))',
        f"#define T_UPDATE {int(update)}",
        '#include "dict_t.h"',
        *(f"#undef {m}" for m in "T_UPDATE T_NAME T_NODE T_NEW T_EMPTY T_KEY T_VAL T_VAL_PTR T_CMP T_ALTER T_NOTHING T_JUST T_JUST_VALUE T_REMOVE".split()),
    ]
    return "\n".join(lines) + "\n"


def owned(fn: str, ret: str, params: str, args: str) -> str:
    """`fn` wrapped in an owner: the loop's entry and exit (§IP3.1)."""
    return (
        f"\nstatic {ret} {fn}(void *geng_self, {params}) {{\n"
        f"    uint32_t outer = geng_t_enter();\n"
        f"    {ret} r = {fn}_body(geng_self, {args});\n"
        f"    geng_t_leave(outer);\n"
        f"    return r;\n"
        f"}}\n"
    )


# For each program: the specialisations to include before `anchor` (a
# function definition line), the calls to replace, and the loop functions to
# wrap: (name, return type, parameters, arguments).
PROGRAMS = {
    "map_sum": {
        "specs": [spec("ms_t", I4I4, "int32_t", "(a) < (b) ? -1 : (a) > (b)", update=False)],
        "calls": [
            (
                "g_core__Dict__setHelp_ds62f97623_dkI4(NULL, v_i_0J0, v__dn2_01221, v_d_0J2)",
                "ms_t_set(v_i_0J0, v__dn2_01221, v_d_0J2)",
            )
        ],
        "loops": [("g_app__Work__fill", "void *", "int32_t a, int32_t b, void *c", "a, b, c")],
    },
    "cache": {
        "specs": [spec("ca_t", I4I4, "int32_t", "(a) < (b) ? -1 : (a) > (b)")],
        "calls": [
            (
                "g_core__Dict__setHelp_ds62f97623_dkI4(NULL, v_i_0J0, v_i_0J0, v_d_0J1)",
                "ca_t_set(v_i_0J0, v_i_0J0, v_d_0J1)",
            ),
            ("g_core__Dict__update_ds90701744_dkI4(NULL, geng_t_v__dn4_012200,", "ca_t_update(geng_t_v__dn4_012200,"),
        ],
        "loops": [
            ("g_app__Cache__build", "void *", "int32_t a, void *b", "a, b"),
            ("g_app__Cache__churn", "void *", "int32_t a, int32_t b, void *c", "a, b, c"),
        ],
    },
    "word_count": {
        "specs": [spec("wc_t", PI4, "void *", "geng_prim_str_cmp((a), (b))")],
        "calls": [
            (
                "return g_core__Dict__update_ds45e19cf8_dkI4(NULL, v_w_10P0, (void *) &geng_clo_g_app__Work__wordCount__l10__l1, v_d_10P1);",
                "return wc_t_update(v_w_10P0, (void *) &geng_clo_g_app__Work__wordCount__l10__l1, v_d_10P1);",
            )
        ],
        # The fold's closure is not inlined into a loop (docs/m3-inplace.md
        # §IP2), so the owner is held over the whole of wordCount, whose fold
        # is the only `Dict` work in it.
        "loops": [("g_app__Work__wordCount", "int32_t", "void *a", "a")],
    },
}


# The same on JavaScript: the key's compare, the calls, and the loops, by
# the text the JavaScript backend emitted.
JS = {
    "map_sum": {
        "cmp": "$core$$Basics$$i$Ord$Int$compare$",
        "calls": [("$temp$d = $core$$Dict$set$s756d999b$(", "$temp$d = ms_set(")],
        "loops": ["var $app$$Work$fill$ = function(i, n, d) {"],
        "prefix": "ms",
    },
    "cache": {
        "cmp": "$core$$Basics$$i$Ord$Int$compare$",
        "calls": [
            ("$temp$d = $core$$Dict$set$s756d999b$(", "$temp$d = ca_set("),
            ("$temp$d = $core$$Dict$update$s90701744$(", "$temp$d = ca_update("),
        ],
        "loops": ["var $app$$Cache$build$ = function(i, d) {", "var $app$$Cache$churn$ = function(k, x, d) {"],
        "prefix": "ca",
    },
    "word_count": {
        "cmp": "$core$$String$$i$Ord$String$compare$",
        "calls": [("return $core$$Dict$update$s45e19cf8$(w, function(found) {", "return wc_update(w, function(found) {")],
        "loops": ["var $app$$Work$wordCount = function(t) {"],
        "prefix": "wc",
    },
}

# Every node carries an owner, 0 for a persistent one, so that one shape
# serves both (§IP4).
JS_NODES = [
    (
        "return { $: 'RBNode_gren_builtin', color: color, key: key, left: left, right: right, value: value };",
        "return { $: 'RBNode_gren_builtin', color: color, key: key, left: left, right: right, value: value, o: 0 };",
    ),
    (
        "return { $: 'RBNode_gren_builtin', color: record.color, key: record.key, left: record.left, right: record.right, value: record.value };",
        "return { $: 'RBNode_gren_builtin', color: record.color, key: record.key, left: record.left, right: record.right, value: record.value, o: 0 };",
    ),
]


def once_in(name: str, source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        sys.exit(f"!! {name}: {old!r} is in the program {source.count(old)} times, not once")
    return source.replace(old, new)


def patch_js(name: str, transient: bool, nodes: bool = True) -> str:
    """The program's JavaScript with an owner on every node (unless not
    `nodes`, when only a transient's nodes have one, and a `Dict` has two
    shapes), and with `transient` its loop on dict_t.js."""
    source = (WORK / name / "node" / "program").read_text()
    for old, new in JS_NODES if nodes else []:
        source = once_in(name, source, old, new)
    if not transient:
        return source
    j = JS[name]
    template = (HERE / "dict_t.js").read_text().replace("T_CMP", j["cmp"])
    template = re.sub(r"\bT_", j["prefix"] + "_", template)
    balance = "var $core$$Dict$balance = F5($core$$Dict$balance$);\n"
    source = once_in(name, source, balance, balance + template)
    for old, new in j["calls"]:
        source = once_in(name, source, old, new)
    for line in j["loops"]:
        fn, params = re.match(r"var (\S+) = function\((.*)\) \{", line).groups()
        wrapper = (
            f"var {fn} = function({params}) {{ var outer = geng_t_enter(); "
            f"var r = {fn}body({params}); geng_t_owner = outer; return r; }};\n"
            f"var {fn}body = function({params}) {{"
        )
        source = once_in(name, source, line, wrapper)
    return source


def owner_bits(name: str) -> str:
    """The program's C, persistent, with every read of a `Dict` node's colour
    masked to its low bit: what keeping the owner in the colour's spare bits
    costs the code that is not a transient's (§IP4)."""
    source = (WORK / name / "native" / "program.native-build" / "program.c").read_text()
    node = PI4 if name == "word_count" else I4I4
    pattern = re.compile(r"(\(\(struct " + node + r"__c0 \*\) [^()]*(?:\([^()]*\)[^()]*)*\)->f0)(?!\s*=[^=])")
    source, n = pattern.subn(r"(\1 & 1)", source)
    if n == 0:
        sys.exit(f"!! {name}: no colour read")
    print(f"{name}: {n} colour reads masked")
    return source


def owner_word(name: str) -> str:
    """The program's C, persistent, with a 32-bit owner field added to every
    `Dict` node and set to 0 by its maker: what an owner costs where the node
    has no spare bits to keep it in (§IP4)."""
    source = (WORK / name / "native" / "program.native-build" / "program.c").read_text()
    node = PI4 if name == "word_count" else I4I4
    source = once_in(name, source, f"struct {node}__c0 {{ /* RBNode_gren_builtin */\n    int32_t tag;\n", f"struct {node}__c0 {{ /* RBNode_gren_builtin */\n    int32_t tag;\n    uint32_t o;\n")
    maker = re.search(rf"static void \*geng_new_{node}__c0\(.*?\n    geng_it->tag = 0;\n", source, re.S)
    if maker is None:
        sys.exit(f"!! {name}: no maker for {node}")
    source = source[: maker.end()] + "    geng_it->o = 0;\n" + source[maker.end() :]
    return source


def patch(name: str) -> str:
    p = PROGRAMS[name]
    source = (WORK / name / "native" / "program.native-build" / "program.c").read_text()

    def once(old: str, new: str) -> None:
        nonlocal source
        if source.count(old) != 1:
            sys.exit(f"!! {name}: {old!r} is in program.c {source.count(old)} times, not once")
        source = source.replace(old, new)

    for old, new in p["calls"]:
        once(old, new)
    wrappers = ""
    first = None
    for fn, ret, params, args in p["loops"]:
        definition = f"\nstatic {ret}{'' if ret.endswith('*') else ' '}{fn}(void *geng_self,"
        definition = definition.replace("void *" + fn, "void * " + fn)
        at = source.find(definition)
        if at < 0 or source.count(definition) != 1:
            sys.exit(f"!! {name}: no one definition of {fn}")
        first = at if first is None else min(first, at)
        once(definition, definition.replace(fn + "(", fn + "_body("))
        wrappers += owned(fn, ret, params, args)
    source = source[:first] + "\n" + "".join(p["specs"]) + source[first:] + wrappers
    return source


def build(name: str, variant: str, flags: list[str], source: str) -> Path:
    original = WORK / name / "native" / "program.native-build"
    where = WORK / name / "variants" / variant
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(original, where)
    shutil.copyfile(HERE / "dict_t.h", where / "dict_t.h")
    (where / "program.c").write_text(source)
    args = (WORK / name / "cc.args").read_text().split("\0")[:-1]
    new, skip = [], False
    for a in args:
        if skip:
            new.append(str(where / "program"))
            skip = False
        elif a == "-o":
            new.append(a)
            skip = True
        elif a == "-g" or a.startswith("-ffile-prefix-map="):
            continue
        elif a == "program.native-build" or a.startswith("program.native-build/"):
            new.append(str(where) + a[len("program.native-build") :])
        else:
            new.append(a)
    sh([str(run.devbox_bin() / "clang"), *flags, *new], where, {**os.environ, **run.c_env()})
    return where / "program"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="comma-separated, of " + ", ".join(PROGRAMS))
    args = parser.parse_args()
    for name in args.only.split(",") if args.only else PROGRAMS:
        build(name, "transient", [], patch(name))
        build(name, "transient-nn", ["-DGENG_NO_NURSERY"], patch(name))
        build(name, "owner-word", [], owner_word(name))
        build(name, "owner-bits", [], owner_bits(name))
        for variant, transient, nodes in (("owner", False, True), ("transient", True, True), ("transient-poly", True, False)):
            where = WORK / name / "node-variants" / variant
            where.mkdir(parents=True, exist_ok=True)
            (where / "program").write_text(patch_js(name, transient, nodes))
        print(f"patched {name}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
