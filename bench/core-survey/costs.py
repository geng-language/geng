#!/usr/bin/env python3
"""A callgrind run of the builder probe, each instruction's self cost charged
to one kind of cost by its inline chain (docs/m4-visiterm.md §VA21).

    valgrind --tool=callgrind --dump-instr=yes --callgrind-out-file=F PROBE INPUT
    python3 -I costs.py F PROBE N                   # the kinds
    python3 -I costs.py F PROBE N --functions       # kinds by probe function
    python3 -I costs.py F PROBE N --lines FN SRC    # one function by source line
    python3 -I costs.py F PROBE N --checks          # the checks by call site

N is how many operations INPUT holds, and every figure is per operation. The
probe must be built with --debug-info, and PROBE.native-build/ must hold the
C it was built from, whose geng.h and geng_prim.h say which lines are which.
Each instruction's chain (addr2line -i, innermost first) is read for the
first frame that says what it is:

  ownership  geng_transient_owns/_writable/_run/_copy: whether a builder owns
             its buffer as it is, and copying it when it does not
  barrier    geng_young, geng_write_barrier, geng_remember, geng_array_written
  alloc      the inline allocation in geng.h, geng.c's allocation functions
  collect    anything under the minor collector or Boehm
  memory     libc (memcpy, memmove, memset)
  core       a line of a library's Geng source: core's bounds checks, the
             arithmetic and Maybe they inline
  probe      a line of Hot.geng
  prim       a primitive's own body otherwise: the load or store of an item
  other      the rest

clang's line table drops the inline frames of some instructions; those are
charged by the header line they name. The inputs' start-up (one byte of
input) is about 22 a line of 200,000 and is in the figures.
"""
import collections
import os
import re
import subprocess
import sys

OWN = ("geng_transient_owns", "geng_transient_writable", "geng_transient_run", "geng_transient_copy")
BARRIER = ("geng_young", "geng_write_barrier", "geng_remember", "geng_array_written")
ALLOC = ("geng_alloc", "geng_alloc_atomic", "geng_alloc_slow", "geng_array_alloc",
         "geng_array_alloc_unset", "geng_array_shrink")
COLLECT = ("minor", "minor_scan", "forward", "scan", "consider", "copy_alloc")
KINDS = ["probe", "core", "ownership", "barrier", "alloc", "collect", "prim", "memory", "other"]


def parse(path):
    """(object, address) -> self Ir, from a --dump-instr=yes file."""
    names = {}
    cost = collections.Counter()
    ob, addr, line, skip = None, 0, 0, False

    def name(kind, v):
        m = re.match(r"\((\d+)\)(?: (.*))?", v)
        if not m:
            return v
        if m.group(2) is not None:
            names[(kind, m.group(1))] = m.group(2)
        return names.get((kind, m.group(1)), v)

    def pos(p, cur, base):
        if p[0] == "+":
            return cur + int(p[1:], base)
        if p[0] == "-":
            return cur - int(p[1:], base)
        if p == "*":
            return cur
        return int(p, base)

    for raw in open(path):
        s = raw.rstrip("\n")
        if not s or s[0] == "#":
            continue
        if s[0].isalpha() and "=" in s:
            key, _, v = s.partition("=")
            if key in ("ob", "cob"):
                v = name("ob", v)
                if key == "ob":
                    ob = v
            elif key in ("fl", "fi", "fe", "cfi", "cfl"):
                name("fl", v)
            elif key in ("fn", "cfn"):
                name("fn", v)
            elif key == "calls":
                skip = True
            continue
        if not (s[0].isdigit() or s[0] in "+-*"):
            continue
        parts = s.split()
        a = parts[0]
        addr = pos(a[2:] if a.startswith("0x") else a, addr, 16)
        line = pos(parts[1], line, 10)
        if skip:  # the inclusive cost of a call, not this line's
            skip = False
            continue
        cost[(ob, addr)] += int(parts[2]) if len(parts) > 2 else 0
    return cost


def chains(binary, addrs):
    """address -> [(function, file, line)], innermost first."""
    p = subprocess.run(["addr2line", "-e", binary, "-i", "-f", "-a"],
                       input="".join(hex(a) + "\n" for a in addrs), capture_output=True, text=True)
    out, cur, lines, i = {}, None, p.stdout.split("\n"), 0
    while i < len(lines):
        s = lines[i]
        if s.startswith("0x"):
            cur = int(s, 16)
            out[cur] = []
            i += 1
        elif cur is not None and i + 1 < len(lines):
            f, _, l = lines[i + 1].rpartition(":")
            l = l.split()[0] if l else "0"
            out[cur].append((s, f, int(l) if l.isdigit() else 0))
            i += 2
        else:
            i += 1
    return out


def spans(build):
    """file -> [(first, last, kind)]: the runtime functions' lines in the build's headers."""
    out = {}
    for header in ("geng_prim.h", "geng.h"):
        try:
            text = open(os.path.join(build, header)).read().split("\n")
        except OSError:
            continue
        found, start, kind = [], None, None
        for n, s in enumerate(text, 1):
            m = re.match(r"^(?:static|GENG_TR_INLINE)[^(]*?\b(\w+)\(", s)
            if m and start is None:
                fn = m.group(1)
                kind = "ownership" if fn in OWN else "barrier" if fn in BARRIER else "alloc" if fn in ALLOC else None
                if kind:
                    start = n
                    if s.rstrip().endswith("}"):
                        found.append((n, n, kind))
                        start = None
            elif start is not None and s.startswith("}"):
                found.append((start, n, kind))
                start = None
            if re.match(r"^#define GENG_ALLOC_INLINE", s):
                start, kind = n, "alloc"
            elif start is not None and kind == "alloc" and "while (0)" in s:
                found.append((start, n, kind))
                start = None
        out[header] = found
    return out


def kind(chain, obname, spans_):
    if obname and "libc" in obname:
        return "memory"
    if chain and chain[-1][0] in COLLECT:
        return "collect"
    for fn, f, l in chain:
        base = f.split("/")[-1]
        if fn in OWN:
            return "ownership"
        if fn in BARRIER:
            return "barrier"
        if fn in ALLOC:
            return "alloc"
        if fn in COLLECT or fn.startswith("GC_") or "boehm" in f:
            return "collect"
        if base.endswith(".geng"):
            return "probe" if base == "Hot.geng" else "core"
    if chain:
        fn, f, l = chain[0]
        base = f.split("/")[-1]
        for lo, hi, k in spans_.get(base, []):
            if lo <= l <= hi:
                return k
        if base in ("geng_prim.h", "geng.h", "program.c"):
            return "prim"
    return "other"


def load(path, binary):
    cost = parse(path)
    mine = os.path.basename(binary)
    addrs = sorted(a for (ob, a) in cost if ob and os.path.basename(ob) == mine)
    return cost, mine, chains(binary, addrs), spans(binary + ".native-build")


def main():
    path, binary, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    mode = sys.argv[4] if len(sys.argv) > 4 else None
    cost, mine, ch, sp = load(path, binary)
    table = collections.defaultdict(collections.Counter)
    text = open(sys.argv[6]).read().split("\n") if mode == "--lines" else []
    checks = ("core", "ownership", "alloc", "barrier")
    for (ob, a), c in cost.items():
        own = ob and os.path.basename(ob) == mine
        frames = ch.get(a, []) if own else []
        k = kind(frames, ob, sp) if own else ("memory" if ob and "libc" in ob else "other")
        hot = next(((fn, l) for fn, f, l in frames if f.endswith("Hot.geng")), None)
        if mode == "--checks":
            # The probe line a check is inlined into and the function called
            # there: the frame just inside the first Hot.geng one (§VA25).
            if k in checks:
                at = next((i for i, (fn, f, l) in enumerate(frames) if f.endswith("Hot.geng")), None)
                if at is None:
                    site, callee = "(out of line)", frames[-1][0] if frames else "?"
                else:
                    fn, f, l = frames[at]
                    site = f"{fn.replace('g_app__Hot__', '')}:{l}"
                    callee = frames[at - 1][0] if at > 0 else "(the probe's own)"
                callee = callee.replace("g_core__", "core:").replace("_dk", "/")
                table[(site, callee)][k] += c
            continue
        if mode == "--lines":
            if hot and sys.argv[5] in hot[0]:
                table[hot[1]][k] += c
            continue
        if mode == "--functions":
            fn = hot[0] if hot else (frames[-1][0] if frames else "(libc)" if k == "memory" else "(other)")
            fn = fn.replace("geng_step_", "").replace("g_app__Hot__", "").replace("g_core__", "core:")
            table[fn][k] += c
        else:
            table["all"][k] += c
    if mode == "--lines":
        for l, row in sorted(table.items(), key=lambda x: -sum(x[1].values()))[:30]:
            kinds = " ".join(f"{k}={v / n:.0f}" for k, v in row.most_common())
            print(f"{sum(row.values()) / n:7.1f} {l:5d}  {kinds[:56]:56s} {text[l - 1].strip()[:70] if 0 < l <= len(text) else ''}")
        return
    if mode == "--checks":
        print(f"{'site':28s}{'called':34s}" + "".join(f"{k:>10s}" for k in checks) + f"{'total':>8s}")
        for (site, callee), row in sorted(table.items(), key=lambda x: -sum(x[1].values())):
            if sum(row.values()) / n >= 1:
                print(f"{site[:28]:28s}{callee[:34]:34s}" + "".join(f"{row[k] / n:10.1f}" for k in checks) + f"{sum(row.values()) / n:8.1f}")
        return
    if mode == "--functions":
        print(f"{'function':28s}" + "".join(f"{k:>10s}" for k in KINDS) + f"{'total':>10s}")
        for fn, row in sorted(table.items(), key=lambda x: -sum(x[1].values())):
            if sum(row.values()) / n >= 0.5:
                print(f"{fn[:28]:28s}" + "".join(f"{row[k] / n:10.1f}" for k in KINDS) + f"{sum(row.values()) / n:10.1f}")
        return
    row = table["all"]
    total = sum(row.values())
    print(f"total {total / n:8.1f}")
    for k, c in row.most_common():
        print(f"  {k:10s} {c / n:8.1f}  {100 * c / total:5.1f}%")


if __name__ == "__main__":
    main()
