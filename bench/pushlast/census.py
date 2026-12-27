#!/usr/bin/env python3
"""docs/m3-pushlast.md §PL3: the census of loops that thread an `Array`.

    ./pushlast/census.py build GENG      # GENG: a geng built with census.patch
    ./pushlast/census.py report [-v]

`build` builds bench/memory's `self` and `fmt` and every ported suite of
harness/suites.py on node, with GENG_BIN the census compiler and
GENG_ARRAY_CENSUS writing `census/<program>.tsv` (ignored by git); the
suites are run as well, since suites.py builds and runs in one step.
`report` reads them all, takes each loop once however many programs hold it,
and sorts every parameter that holds an `Array` by what the loop does with
the array (§PL3's table).

`census.patch` is the census, `Core.Pass.ArrayCensus`, against the fork at
a99105d8: a report, not a pass, which leaves the Core as it was.
"""

import collections
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CENSUS = HERE / "census"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def build(geng: str) -> None:
    CENSUS.mkdir(exist_ok=True)
    mem = load("memrun", REPO / "bench" / "memory" / "run.py")
    js = mem.run.TARGETS["geng-hs"]
    for name in ("self", "fmt"):
        out = CENSUS / f"{name}.tsv"
        out.unlink(missing_ok=True)
        p = mem.BY_NAME[name]
        where = p.project("node", js)
        mem.sh(js.gren(binary=True) + ["make", p.module, "--output=program"], where, {**js.env(), "GENG_BIN": geng, "GENG_FRONT": "binary", "GENG_ARRAY_CENSUS": str(out)})
        print(f"{name}: {sum(1 for l in out.read_text().splitlines() if l.startswith('loop'))} loop parameters", flush=True)
    suites = load("suites", REPO / "harness" / "suites.py")
    plain = suites.env
    for suite in suites.SUITES:
        if suite.kind == "beam":
            continue
        out = CENSUS / f"suite-{suite.name}.tsv"
        out.unlink(missing_ok=True)
        suites.env = lambda report=None, out=out: {**plain(report), "GENG_BIN": geng, "GENG_FRONT": "binary", "GENG_ARRAY_CENSUS": str(out)}
        _, ok, lines, secs = suites.run_suite(suite, False)
        n = sum(1 for l in out.read_text().splitlines() if l.startswith("loop")) if out.exists() else 0
        print(f"suite {suite.name}: {'ok' if ok else 'FAILED'} in {secs:.0f} s, {n} loop parameters", flush=True)
        if not ok:
            print("\n".join(lines[:10]))


# What a use's first step means for the array that reaches it: (function,
# argument) of the growth at the end, at the front, and of a read whose answer
# holds no array.
GROW_END = {("Array.pushLast", 1), ("Array.$i$Appendable$Array$append", 0), ("Array.append", 1), ("Array.prepend", 0)}
GROW_FRONT = {("Array.pushFirst", 1), ("Array.$i$Appendable$Array$append", 1), ("Array.append", 0), ("Array.prepend", 1)}
READS = {
    ("Array.length", 0), ("Array.unsafeLength", 0), ("Array.get", 1), ("Array.unsafeGet", 0), ("Array.last", 0),
    ("Array.first", 0), ("Array.isEmpty", 0), ("Array.member", 1), ("Array.foldl", 2), ("Array.foldr", 2),
    ("Array.indexedFoldl", 2), ("Array.any", 1), ("Array.all", 1),
}


def step(chain: list[str], position: int):
    """What the first step of a chain does with the array: ('grow'|'front'|
    'read'|'let'|'back'|'out'|'result'|'escape', detail)."""
    head = chain[0]
    if head == "result":
        return "result", ""
    if head.startswith("let:"):
        return "let", head[4:]
    if head.startswith("rec@"):
        return ("back", "") if int(head[4:]) == position else ("escape", "another parameter")
    if "@" in head and not head.startswith(("prim:", "jump:")):
        fn, _, at = head.rpartition("@")
        key = (fn.split("$s")[0] if "$i$" not in fn else fn, int(at))
        if key in GROW_END:
            return "grow", fn
        if key in GROW_FRONT:
            return "front", fn
        if key in READS:
            return "read", fn
        return "escape", f"{fn}@{at}"
    return "escape", head


def classify(loop, uses):
    """One parameter: a verdict and its reasons. `uses` maps a name to the
    chains of its uses."""
    _, pkg, module, fn, param, position, holder, self_only = loop
    position = int(position)
    if self_only != "self":
        return "not-a-loop", set()
    if holder == "bare":
        return bare(param, position, uses)
    if holder.startswith("record:"):
        return record(param, position, holder[7:].split(","), uses)
    return holder, set()


def bare(param, position, uses):
    grown, back, reasons = False, False, set()
    seen, todo = set(), [param]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for chain in uses.get(name, []):
            kind, detail = step(chain, position)
            if kind == "let":
                todo.append(detail)
            elif kind == "back":
                back = True
            elif kind == "grow":
                grown = True
                after = chain[1:] or ["result"]
                k2, d2 = step(after, position)
                if k2 == "let":
                    todo.append(d2)
                elif k2 == "back":
                    back = True
                elif k2 == "grow":
                    pass  # pushLast (pushLast …): the outer use is its own chain
                elif k2 != "result":
                    reasons.add(f"grown then {k2} {d2}".strip())
            elif kind == "front":
                reasons.add(f"front {detail}")
            elif kind == "escape":
                reasons.add(f"escape {detail}")
    if not grown:
        return "not-grown", reasons
    if not back:
        return "grown-not-threaded", reasons
    return ("push-only" if not reasons else "push+other"), reasons


def record(param, position, fields, uses):
    """A record accumulator: is an array field only grown, field for field, and
    the record otherwise only read, rebuilt and threaded?"""
    grown, reasons = False, set()
    seen, todo = set(), [param]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for chain in uses.get(name, []):
            head = chain[0]
            if head.startswith("let:"):
                todo.append(head[4:])
            elif head.startswith("rec@") or head == "result":
                continue
            elif head.startswith("access."):
                f = head[7:]
                if f not in fields:
                    continue
                rest = chain[1:] or ["result"]
                kind, detail = step(rest, -1)
                if kind == "grow":
                    tail = rest[1:]
                    if tail and tail[0] in (f"record.{f}", f"update.{f}"):
                        grown = True
                    else:
                        reasons.add(f"field {f} grown into {tail[0] if tail else 'result'}")
                elif kind == "read":
                    pass
                elif kind == "let":
                    reasons.add(f"field {f} let-bound")
                else:
                    reasons.add(f"field {f}: {kind} {detail}")
            elif head.startswith("record.") or head == "update-base":
                continue
            else:
                reasons.add(f"record escapes {head}")
    if not grown:
        return "record-not-grown", reasons
    return ("record-push-only" if not reasons else "record-push+other"), reasons


def report(verbose: bool) -> None:
    # Each program's lines, grouped by its loops; a loop is then taken once by
    # what it is, so that the fold pass's copies, named for the program they
    # were made in (`foldlHelp$q545`), count once however many programs hold
    # them, and two copies in one module stay two.
    norm = lambda text: re.sub(r"\$q\d+", "$q", text)
    loops, uses, programs = {}, {}, collections.defaultdict(set)
    locals_ = set()
    for path in sorted(CENSUS.glob("*.tsv")):
        mine, mine_uses = {}, collections.defaultdict(list)
        for line in path.read_text().splitlines():
            r = line.split("\t")
            if r[0] == "loop":
                mine[tuple(r[1:5])] = r
            elif r[0] == "use":
                mine_uses[tuple(r[1:5])].append(line)
            elif r[0] == "local":
                locals_.add(norm("\t".join(r[1:])))
        for key, r in mine.items():
            # The pass's temporaries, `$q1584`, renumbered in the order this
            # loop's lines name them, so that two copies of one loop agree.
            order = {}
            renumber = lambda m: "$t" + str(order.setdefault(m.group(0), len(order)))
            raw = ["\t".join(l.split("\t")[5:]) for l in mine_uses[key]]
            body = tuple(sorted(set(re.sub(r"\$q\d+", renumber, u) for u in raw)))
            # Two copies in one module whose arrays are used alike are told
            # apart by the rest of the loop: its other parameters' uses.
            siblings = sorted(
                re.sub(r"\$q\d+", "$q", "\t".join(l.split("\t")[4:]))
                for k, ls in mine_uses.items() if k[:3] == key[:3] for l in ls
            )
            sig = (norm("\t".join(r[1:])), body, tuple(siblings))
            programs[sig].add(path.stem)
            if sig not in loops:
                loops[sig] = norm("\t".join(r)).split("\t")
                by_name = collections.defaultdict(list)
                for u in body:
                    name, chain = u.split("\t")
                    by_name[name].append(chain.split(" > "))
                uses[sig] = by_name
    verdicts = collections.Counter()
    rows = []
    for sig, loop in sorted(loops.items()):
        verdict, reasons = classify(loop, uses[sig])
        verdicts[(loop[6].split(":")[0], verdict)] += 1
        rows.append((verdict, loop[1:5], loop[6], sorted(reasons), sorted(programs[sig])))
    print(f"{len(loops)} loop parameters holding an Array; {len(locals_)} more in local loops (let rec), not classified")
    for (holder, verdict), n in sorted(verdicts.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {holder:<8} {verdict:<22} {n}")
    for verdict, key, holder, reasons, progs in sorted(rows):
        if verbose or verdict in ("push-only", "push+other", "record-push-only", "record-push+other", "grown-not-threaded"):
            shown = ",".join(progs) if len(progs) < 4 else f"{len(progs)} programs"
            print(f"{verdict:<20} {key[0].replace('github.com/', '')} {key[1]}.{key[2]} ({key[3]}, {holder}) {'; '.join(reasons)}  [{shown}]")


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["build"] and len(args) == 2:
        build(args[1])
    elif args[:1] == ["report"]:
        report("-v" in args)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
