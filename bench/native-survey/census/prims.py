#!/usr/bin/env python3
"""Which primitives each accept case's linked program reaches (M3 survey,
census 2).

Builds every accept case with `geng-hs` (the fork as it ships, JavaScript's
passes) and `GENG_DUMP_PRIMS`, the file `harness/beam.py`'s prim-table check
reads (D337): the live primitives the emitted program reaches and the ones it
does not. Writes `prims.tsv` (case, primitive) beside this script's work
directory and prints the reach by group.

    systemd-run --user --scope -p MemoryMax=8G -q \\
        ./bench/native-survey/census/prims.py [-j 4] [-f name]

Needs the fork built (`devbox run build` in vendor/gren-lang/compiler).
Cases are compiled, never run.
"""
import argparse
import concurrent.futures
import queue
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "harness"))

import run as harness  # noqa: E402

WORK = REPO / ".harness-work" / "native-census"
OUT = WORK / "prims.tsv"

GROUPS = [
    ("i32_clz", "IntOp"),
    ("str_", "StrOp"),
    ("arr_", "ArrOp"),
    ("tr_", "TransientOp"),
    ("bytes_", "BytesOp"),
    ("bt_", "BytesOp"),
    ("task_", "TaskOp"),
    ("source_", "TaskOp"),
    ("debug_log", "DebugLog"),
]


def group(name: str) -> str:
    for prefix, g in GROUPS:
        if name.startswith(prefix):
            return g
    head = name.split("_", 1)[0]
    if head in ("i32", "i64", "u32", "u64") and "_to_" not in name and "_as_" not in name:
        return "IntOp"
    if head in ("f64", "f32") and "_to_" not in name and "bits" not in name \
            and "word" not in name and "from" not in name:
        return "FloatOp"
    return "ConvOp"


def parse(text: str) -> tuple[list[str], list[str]]:
    if "== as emitted\n" in text:
        text = text.split("== as emitted\n", 1)[1]
    hit, miss, section = [], [], ""
    for line in text.splitlines():
        if not line.startswith("  "):
            section = line.split(" ")[0]
        elif section == "reached":
            hit.append(line.strip())
        elif section == "unreached":
            miss.append(line.strip())
    return hit, miss


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", type=int, default=4)
    ap.add_argument("-f", default="")
    args = ap.parse_args()
    target = harness.TARGETS["geng-hs"]
    cases = [c for c in harness.load_cases(["accept"]) if args.f in c.name]
    WORK.mkdir(parents=True, exist_ok=True)
    pool: queue.Queue = queue.Queue()
    for i in range(args.j):
        pool.put(harness.Workspace(target, i, WORK))

    def one(case):
        ws = pool.get()
        try:
            ws.stage(case)
            dump = ws.dir / "prims.txt"
            dump.unlink(missing_ok=True)
            steps = target.compile_steps(case.entry_module, "app")
            proc = None
            for step in steps:
                proc = ws.sh(step.cmd, 900, {**step.env, "GENG_DUMP_PRIMS": str(dump)})
                if proc.returncode != 0:
                    break
            if proc.returncode != 0 or not dump.exists():
                return case.name, None, None
            hit, miss = parse(dump.read_text())
            return case.name, hit, miss
        finally:
            pool.put(ws)

    rows, live, failed = {}, set(), []
    with concurrent.futures.ThreadPoolExecutor(args.j) as ex:
        for name, hit, miss in ex.map(one, cases):
            if hit is None:
                failed.append(name)
                continue
            rows[name] = hit
            live |= set(hit) | set(miss)
            print(f"{name}: {len(hit)}", file=sys.stderr)
    with OUT.open("w") as f:
        for name in sorted(rows):
            for p in rows[name]:
                f.write(f"{name}\t{p}\n")
    print(f"wrote {OUT}; {len(rows)} cases built, failed: {failed or 'none'}")
    reached = Counter(p for hit in rows.values() for p in set(hit))
    by = defaultdict(lambda: [0, 0])
    for p in live:
        by[group(p)][0] += 1
        if reached[p]:
            by[group(p)][1] += 1
    print(f"live primitives {len(live)}, reached by some case {len(reached)}")
    for g in sorted(by):
        print(f"  {g:12} live {by[g][0]:4}  reached {by[g][1]:4}")


if __name__ == "__main__":
    main()
