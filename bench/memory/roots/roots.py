#!/usr/bin/env python3
"""The stack's roots, measured (`docs/m4-roots.md`, D915's survey).

    ./roots.py build [--only P,...]                  each program natively, once, recording its C compiler's command
    ./roots.py variants [--only P,...] [--variants V,...]
    ./roots.py run [--only P,...] [--variants V,...] [--runs N]

The programs are `bench/memory`'s (`run.py`): `map_sum`, `word_count`,
`cache`, `seen`, `undo`, `records`, `self` and `fmt`. A variant is the
program's C compiled again:

| variant | what |
|---|---|
| `base` | the C as `geng make` compiled it, compiled again: the control |
| `attr` | `geng.c` patched to pin the stack's candidates first, scan those objects first and drain the copies they reach before any other root, and count: objects the stack pins, their bytes, and what copying from them promotes (§RT2) |
| `clear` | `geng.c` patched to clear the stack's dead words below the stack pointer, down to the deepest point seen, at each chunk the nursery takes, with `attr`'s counters (§RT4) |
| `O1`, `O3`, `noinline`, `fp` | `attr` with the C compiled at `-O1`, `-O3`, `-fno-inline-functions`, or `-fno-omit-frame-pointer`: the same program with other frames, so other stale words (§RT3) |
| `shadowclear` | `shadow`'s frames with `clear`'s runtime: clearing tried on a layout that has PR17.1's stale word (§RT4) |
| `shadow` | the program's C rewritten so that each function takes a slot on a root stack for each pointer variable, writes the variable's address there, and gives the slots back before each return: a shadow stack's cost, without a collector that reads it (§RT5) |

`run` runs each under `perf stat -e instructions:u` with
`GENG_NURSERY_STATS`, in a capped scope, and checks each answer against
`base`'s. Results go to `.harness-work/roots/`, one TSV a run.
"""

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
spec = importlib.util.spec_from_file_location("memrun", HERE.parent / "run.py")
memrun = importlib.util.module_from_spec(spec)
sys.modules["memrun"] = memrun
spec.loader.exec_module(memrun)
run = memrun.run

WORK = REPO / ".harness-work" / "roots"
PURITTY = Path.home() / "prj" / "puritty"
PURITTY_PASSES = "specialize,foldspec,transient,arraypop,mono,inline,float,floatin,mutual,case,tailcall,inplace,drop,appends"


class Case:
    """One run of puritty's core-bench (its `harness/perf.py`), which is
    built once as `puritty` and run on each case's input."""

    def __init__(self, name: str, args: list[str]):
        self.name = name
        self.args = args
        self.env = {}
        self.out = None
        self.module = "Main"


INPUTS = PURITTY / ".harness-work" / "perf"
CASES = [
    Case("puritty-resize-long", [str(INPUTS / "resize" / "long-10000"), "resizes", "20", "80", "50"]),
    Case("puritty-ls", [str(INPUTS / "inputs" / "ls.txt")]),
    Case("puritty-gitlog", [str(INPUTS / "inputs" / "gitlog.txt")]),
    Case("puritty-dense", [str(INPUTS / "inputs" / "vte-dense_cells.txt")]),
]
NAMES = ["map_sum", "word_count", "cache", "seen", "undo", "records", "self", "fmt", "puritty"]


def programs(only: list[str]) -> list:
    """bench/memory's programs named, and puritty's cases for `puritty`."""
    found = [p for p in memrun.PROGRAMS if p.name in only]
    return found + (CASES if "puritty" in only else [])


def home_of(p) -> str:
    """Where a program's build and variants are: puritty's cases share one."""
    return "puritty" if p.name.startswith("puritty") else p.name
VARIANTS = ["base", "attr", "clear", "O1", "O3", "noinline", "fp", "shadow", "shadowclear"]
FLAGS = {"O1": ["-O1"], "O3": ["-O3"], "noinline": ["-fno-inline-functions"], "fp": ["-fno-omit-frame-pointer"]}
STATS = ["minors", "promoted_bytes", "pinned", "stack_pinned", "stack_pinned_bytes", "stack_reached_bytes",
         "static_pinned", "kept_chunks", "cleared_bytes", "allocated_bytes"]


# ---- the runtime's patches -------------------------------------------------

ATTR_GLOBALS = """
/* roots.py attr: what the stack pins, and what copying from it promotes */
static unsigned long long rt_stack_pinned, rt_stack_pinned_bytes, rt_stack_reached, rt_static_pinned, rt_kept_chunks, rt_cleared;
static char **rt_stack_set;
static size_t rt_stack_count, rt_stack_cap;
static int rt_by_address(const void *a, const void *b) {
    const char *x = *(char *const *) a, *y = *(char *const *) b;
    return x < y ? -1 : x > y;
}
static int rt_in_stack_set(const char *object) {
    size_t low = 0, high = rt_stack_count;
    while (low < high) {
        size_t mid = (low + high) / 2;
        if (rt_stack_set[mid] < object) low = mid + 1;
        else high = mid;
    }
    return low < rt_stack_count && rt_stack_set[low] == object;
}
"""

ATTR_STEP1_OLD = """    consider_range(__builtin_frame_address(0), N.stack_high);
    for (size_t r = 0; r < N.statics.count; r += 2) {"""
ATTR_STEP1_NEW = """    consider_range(__builtin_frame_address(0), N.stack_high);
    pin_candidates();
    rt_stack_count = 0;
    if (rt_stack_cap < N.pinned.count) {
        rt_stack_cap = N.pinned.count * 2 + 64;
        rt_stack_set = realloc(rt_stack_set, rt_stack_cap * sizeof *rt_stack_set);
    }
    for (size_t i = 0; i < N.pinned.count; i++) rt_stack_set[rt_stack_count++] = N.pinned.items[i];
    rt_stack_pinned += rt_stack_count;
    for (size_t r = 0; r < N.statics.count; r += 2) {"""

ATTR_PIN_OLD = """    pin_candidates();
    N.pinned_total += N.pinned.count;
"""
ATTR_PIN_NEW = """    pin_candidates();
    /* two runs of candidates, each in address order: one order again, and
     * an object both pinned once */
    if (N.pinned.count > 1) qsort(N.pinned.items, N.pinned.count, sizeof *N.pinned.items, rt_by_address);
    {
        size_t kept = 0;
        for (size_t i = 0; i < N.pinned.count; i++)
            if (kept == 0 || N.pinned.items[kept - 1] != N.pinned.items[i]) N.pinned.items[kept++] = N.pinned.items[i];
        N.pinned.count = kept;
    }
    rt_static_pinned += N.pinned.count - rt_stack_count;
    N.pinned_total += N.pinned.count;
"""

ATTR_SCAN_OLD = """    for (size_t i = 0; i < N.pinned.count; i++) {
        char *object = N.pinned.items[i];
        pinned_bytes += 8 + body_of(((geng_header *) object)[-1], object);
#ifdef GENG_GC_STRESS
        scanning_from = "pinned";
#endif
        scan(object, ((geng_header *) object)[-1], 0);
    }"""
ATTR_SCAN_NEW = """    /* the stack's pins first, and every copy they reach, then the rest */
    unsigned long long rt_before = N.promoted;
    for (size_t i = 0; i < rt_stack_count; i++) {
        char *object = rt_stack_set[i];
        size_t b = 8 + body_of(((geng_header *) object)[-1], object);
        pinned_bytes += b;
        rt_stack_pinned_bytes += b;
        scan(object, ((geng_header *) object)[-1], 0);
    }
    while (N.copied.count > 0) {
        old_object o = N.copied.items[--N.copied.count];
        reading = o.object;
        int young = scan(o.object, o.header, 1);
        reading = NULL;
        if (young) remember_again(o.object, o.header);
    }
    rt_stack_reached += N.promoted - rt_before;
    for (size_t i = 0; i < N.pinned.count; i++) {
        char *object = N.pinned.items[i];
        if (rt_in_stack_set(object)) continue;
        pinned_bytes += 8 + body_of(((geng_header *) object)[-1], object);
        scan(object, ((geng_header *) object)[-1], 0);
    }"""

ATTR_KEPT_OLD = """        if (N.pins[k]) {
            neutralize(k, &cursor);"""
ATTR_KEPT_NEW = """        if (N.pins[k]) {
            rt_kept_chunks++;
            neutralize(k, &cursor);"""

ATTR_STATS_OLD = """    fprintf(out, "weak_dropped %llu\\ncells_most %llu\\nweak_most %llu\\nweak_read %llu\\n", N.weak_dropped, N.cells_most, N.weak_most, N.weak_read);"""
ATTR_STATS_NEW = """    fprintf(out, "weak_dropped %llu\\ncells_most %llu\\nweak_most %llu\\nweak_read %llu\\n", N.weak_dropped, N.cells_most, N.weak_most, N.weak_read);
    fprintf(out, "stack_pinned %llu\\nstack_pinned_bytes %llu\\nstack_reached_bytes %llu\\nstatic_pinned %llu\\nkept_chunks %llu\\ncleared_bytes %llu\\n",
            rt_stack_pinned, rt_stack_pinned_bytes, rt_stack_reached, rt_static_pinned, rt_kept_chunks, rt_cleared);"""

CLEAR_FN = """
/* roots.py clear: the dead words below the stack pointer made zero, down to
 * the deepest point the program has been seen at, so that a frame laid over
 * them later finds no stale pointer in a slot it has not written. The
 * buffer is the frame of this function's own alloca, so nothing below the
 * stack pointer is written. */
static char *rt_deepest;
static __attribute__((noinline)) void rt_zero(size_t n) {
    volatile char *buf = __builtin_alloca(n);
    memset((char *) buf, 0, n);
    __asm__ volatile("" : : "r"(buf) : "memory");
}
static __attribute__((noinline)) void rt_clear_dead(void) {
    char *sp = __builtin_frame_address(0);
    /* past the deepest frame seen, a margin for frames deeper than any
     * allocation's slow path */
    char *low = (rt_deepest != NULL && rt_deepest < sp ? rt_deepest : sp) - 16384;
    size_t n = (size_t) (sp - low) - 512;
    rt_zero(n);
    rt_cleared += n;
    rt_deepest = sp;
}
"""

CLEAR_OLD = """        close_chunk();
        if (take_chunk()) continue;"""
CLEAR_NEW = """        close_chunk();
        rt_clear_dead_hook();
        if (take_chunk()) continue;"""


def patch_runtime(source: str, variant: str) -> str:
    """`geng.c` as `variant` needs it; `base` and `shadow` leave it."""
    if variant in ("base", "shadow"):
        return source

    def swap(text: str, old: str, new: str) -> str:
        if text.count(old) != 1:
            sys.exit(f"!! geng.c no longer has one {old[:60]!r}")
        return text.replace(old, new)

    anchor = "/* PINNING */"
    extra = ATTR_GLOBALS + (CLEAR_FN + "static void rt_clear_dead_hook(void) { rt_clear_dead(); }\n" if variant == "clear" else "")
    source = swap(source, anchor, extra + "\n" + anchor)
    if variant == "clear":
        # the slow path comes before the pinning code: declared ahead of it
        source = swap(source, "static void *alloc_slow(size_t bytes, geng_header header, int atomic) {\n",
                      "static void rt_clear_dead_hook(void);\nstatic void *alloc_slow(size_t bytes, geng_header header, int atomic) {\n")
    for old, new in ((ATTR_STEP1_OLD, ATTR_STEP1_NEW), (ATTR_PIN_OLD, ATTR_PIN_NEW), (ATTR_SCAN_OLD, ATTR_SCAN_NEW),
                     (ATTR_KEPT_OLD, ATTR_KEPT_NEW), (ATTR_STATS_OLD, ATTR_STATS_NEW)):
        source = swap(source, old, new)
    if variant == "clear":
        source = swap(source, CLEAR_OLD, CLEAR_NEW)
    return source


# ---- the shadow stack's cost model ------------------------------------------

SHADOW_HEADER = """
/* roots.py shadow: a root stack of variables' addresses, which nothing
 * reads; what writing it costs is the measurement. */
DEFINE void ***geng_rt_roots;
DEFINE long geng_rt_nroots;
"""

# The root stack in malloc's memory, not the program's statics, which every
# minor scans conservatively: 32 MB there would grow the nursery's budget
# with the roots scanned and change the collections it is compared on.
SHADOW_INIT = """
#include <stdlib.h>
__attribute__((constructor)) static void geng_rt_init(void) { geng_rt_roots = malloc(sizeof(void **) << 22); }
"""

DEF = re.compile(r"^(?:GENG_UNUSED )?static [^;{]*\b(g_[A-Za-z0-9_]+|geng_[A-Za-z0-9_]+)\((.*)\) \{$")
DECL = re.compile(r"^(\s+)void \*([A-Za-z_][A-Za-z0-9_]*)( = .*)?;$")
PARAM = re.compile(r"void \*([A-Za-z_][A-Za-z0-9_]*)")
RETURN = re.compile(r"^(\s*)(?:GENG_MUSTTAIL )?return\b.*;$")


def shadow_c(text: str, defines: bool) -> tuple[str, int, int]:
    """Each function's pointer parameters and `void *` locals given a slot of
    the root stack, taken at entry and given back before each return, and
    the variable's address written into its
    slot where it is declared. Taking the address keeps the variable in
    memory, so every write of it is a store and every read after a call a
    load: what a shadow stack with roots that move costs in the frame. Two
    numbers: functions rewritten, variables registered."""
    lines = text.split("\n")
    out = []
    i = 0
    functions = variables = 0
    while i < len(lines):
        line = lines[i]
        m = DEF.match(line)
        if not m:
            out.append(line)
            i += 1
            continue
        # the function's body, to its closing brace at column 0
        j = i + 1
        while j < len(lines) and lines[j] != "}":
            j += 1
        body = lines[i + 1:j]
        params = [p for p in PARAM.findall(m.group(2)) if p != "geng_self"]
        locals_ = [DECL.match(b).group(2) for b in body if DECL.match(b)]
        names = params + locals_
        out.append(line)
        if names:
            functions += 1
            variables += len(names)
            slot = {n: k for k, n in enumerate(names)}
            out.append(f"    long geng_rt_saved = geng_rt_nroots;")
            out.append(f"    void ***geng_rt_frame = &geng_rt_roots[geng_rt_nroots];")
            out.append(f"    geng_rt_nroots += {len(names)};")
            for p in params:
                out.append(f"    geng_rt_frame[{slot[p]}] = &{p};")
            for b in body:
                d = DECL.match(b)
                r = RETURN.match(b)
                if r:
                    # the frame given back before the return: nothing of this
                    # function's is live after it, and a `musttail` call,
                    # which Geng's tail calls are, allows no cleanup after
                    out.append(f"{r.group(1)}{{ geng_rt_nroots = geng_rt_saved; {b.strip()} }}")
                    continue
                out.append(b)
                if d:
                    out.append(f"{d.group(1)}geng_rt_frame[{slot[d.group(2)]}] = &{d.group(2)};")
        else:
            out.extend(body)
        out.append(lines[j] if j < len(lines) else "")
        i = j + 1
    head = SHADOW_HEADER.replace("DEFINE ", "" if defines else "extern ") + (SHADOW_INIT if defines else "")
    return head + "\n".join(out), functions, variables


# ---- building ----------------------------------------------------------------

def built(name: str) -> Path:
    return WORK / name / "native"


def build(only: list[str]) -> None:
    native = run.TARGETS["geng-c"]
    for p in memrun.PROGRAMS:
        if p.name not in only:
            continue
        home = built(p.name)
        shutil.rmtree(home, ignore_errors=True)
        log = WORK / p.name / "cc.args"
        log.parent.mkdir(parents=True, exist_ok=True)
        # bench/memory's project, made where this survey keeps it
        memrun.WORK = WORK
        where = p.project("native", native)
        if p.name == "self":
            stage = WORK / "self" / "stage"
            shutil.rmtree(stage, ignore_errors=True)
            memrun.sh(native.gren() + ["make", "Main"], where, {**memrun.native_env(log), "GENG_STAGE_WRITE": f"passed:{stage}"})
        memrun.sh(native.gren() + ["make", p.module, "--output=program", "--debug-info"], where, memrun.native_env(log))
        print(f"built {p.name}", flush=True)
    if "puritty" in only:
        # puritty's core-bench as its harness/bench/build.sh makes it, into
        # this survey's directory, so that perf.py's own is left alone
        home = built("puritty")
        shutil.rmtree(home, ignore_errors=True)
        home.mkdir(parents=True)
        log = WORK / "puritty" / "cc.args"
        memrun.WORK = WORK
        env = {**memrun.native_env(log), "GENG_CORE_PASSES": PURITTY_PASSES}
        memrun.sh(native.gren() + ["make", "Main", f"--output={home / 'program'}", "--debug-info"], PURITTY / "harness" / "bench", env)
        print("built puritty", flush=True)


def variant(name: str, v: str) -> Path:
    """`name`'s C compiled again as `v`: a bench/memory program's, or
    `puritty`'s core-bench."""
    args = (WORK / name / "cc.args").read_text().split("\0")[:-1]
    original = built(name) / "program.native-build"
    relative = "program.native-build"
    if name == "puritty":
        # geng make named it by the absolute --output
        relative = str(built(name) / "program.native-build")
    where = WORK / name / "v" / v
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(original, where)
    runtime = "attr" if v in FLAGS else "clear" if v == "shadowclear" else v
    (where / "geng.c").write_text(patch_runtime((original / "geng.c").read_text(), runtime))
    note = ""
    if v in ("shadow", "shadowclear"):
        for c in sorted(where.glob("*.c")):
            if c.name in ("geng.c",) or c.parent != where:
                continue
            text, f, n = shadow_c(c.read_text(), c.name == "program.c")
            c.write_text(text)
            if c.name == "program.c":
                note = f" ({f} functions, {n} variables)"
    new, skip = [], False
    for a in args:
        if skip:
            new.append(str(where / "program"))
            skip = False
        elif a == "-o":
            new.append(a)
            skip = True
        elif a == "-g":
            continue
        elif a == relative or a.startswith(relative + "/"):
            new.append(str(where) + a[len(relative):])
        elif a.startswith("-ffile-prefix-map="):
            continue
        elif v in FLAGS and v.startswith("O") and re.fullmatch(r"-O[0-3s]", a):
            continue
        else:
            new.append(a)
    memrun.sh([str(run.devbox_bin() / "clang"), *FLAGS.get(v, []), *new], where, {**os.environ, **run.c_env()})
    print(f"  {name} {v}{note}", flush=True)
    return where / "program"


# ---- running -----------------------------------------------------------------

def measure(p, v: str) -> dict:
    exe = WORK / home_of(p) / "v" / v / "program"
    (WORK / p.name).mkdir(parents=True, exist_ok=True)
    out = WORK / p.name / f"out-{v}"
    stats = WORK / p.name / f"stats-{v}"
    stats.unlink(missing_ok=True)
    env = {**os.environ, "GENG_NURSERY_STATS": str(stats),
           **{k: x.replace("{out}", str(out)) for k, x in p.env.items()}}
    perf = WORK / p.name / f"perf-{v}"
    cmd = memrun.capped(["perf", "stat", "-x,", "-e", "instructions:u", "-o", str(perf), str(exe),
                         *[a.replace("{out}", str(out)) for a in p.args]], "8G")
    start = time.perf_counter()
    done = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True)
    wall = time.perf_counter() - start
    answer = re.sub(rb"\d+ ms", b"N ms", done.stdout)
    if p.out and out.exists():
        answer += out.read_bytes()
    instructions = None
    for line in perf.read_text().splitlines() if perf.exists() else []:
        parts = line.split(",")
        if len(parts) > 2 and "instructions" in parts[2]:
            instructions = int(parts[0])
    found = memrun.read_stats(stats)
    return {"code": done.returncode, "answer": answer, "wall": wall, "instructions": instructions, **found}


def run_all(only: list[str], variants: list[str], runs: int) -> None:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    table = WORK / f"run-{stamp}.tsv"
    with table.open("w") as t:
        t.write("\t".join(["program", "variant", "run", "ok", "wall", "instructions", *STATS]) + "\n")
        for p in programs(only):
            control = None
            for v in variants:
                for r in range(runs):
                    got = measure(p, v)
                    if v == "base" and control is None:
                        control = got["answer"]
                    ok = got["code"] == 0 and (control is None or got["answer"] == control)
                    row = [p.name, v, str(r), "ok" if ok else f"DIFF(code {got['code']})", f"{got['wall']:.3f}",
                           str(got["instructions"]), *[str(got.get(s, "")) for s in STATS]]
                    t.write("\t".join(row) + "\n")
                    t.flush()
                    print("\t".join(row), flush=True)
    print(f"-> {table}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["build", "variants", "run"])
    ap.add_argument("--only", default=",".join(NAMES))
    ap.add_argument("--variants", default=",".join(VARIANTS))
    ap.add_argument("--runs", type=int, default=3)
    a = ap.parse_args()
    only = a.only.split(",")
    variants = a.variants.split(",")
    WORK.mkdir(parents=True, exist_ok=True)
    if a.what == "build":
        build(only)
    elif a.what == "variants":
        for name in [n for n in NAMES if n in only]:
            for v in variants:
                variant(name, v)
    else:
        run_all(only, variants, a.runs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
