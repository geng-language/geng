#!/usr/bin/env python3
"""The compiler as the program under test (`docs/m4-self-host.md` §SH96,
Dgmk145).

    ./harness/self.py                     # every part
    ./harness/self.py -p proofs           # one part: proofs, limits, ubsan or gc
    ./harness/self.py -p proofs --record  # write the lists from this build
    ./harness/self.py -p gc -f PATTERN    # only cases whose name contains PATTERN

The compiler is a Geng program, natively, and the other gates look at what it
answers. This one looks at the compiler itself:

- **proofs**: `geng report proofs` and `geng report overflow` on
  `compiler/native`. What is open is held to `harness/self/open.txt`, and
  each result that does not fit to `harness/self/overflow.txt`, a line each,
  without rows, so that a line moved is the same line. A line in neither
  fails: write the sum so that it cannot wrap, or, when no program could
  reach it, record it. A line that is gone is said, and `--record` takes it
  out.
- **limits**: the peak memory and the CPU time of the compiler on programs of
  one large shape each, and of `report overflow` on itself, held to
  `harness/self/limits.tsv`, or to the machine's own `limits-<host>.tsv` where
  there is one, as CPU time is a machine's. A shape is built at a size and at four times it,
  and the second may take at most eight times the first's CPU time.
- **ubsan**: the compiler built under UBSan, and **gc**: built with
  `GENG_GC_STRESS`, its nursery collected every so many allocations and its
  heap every fourth of those. Each builds corpus cases to JavaScript, and
  must answer as the plain compiler does, byte for byte.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import json
import os
import queue
import random
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run  # noqa: E402

REPO = HERE.parent
NATIVE = REPO / "compiler" / "native"
APP = REPO / "compiler" / "app"
WORK = REPO / ".harness-work" / "self"
LISTS = HERE / "self"
PARTS = ("proofs", "limits", "ubsan", "gc")
CLANG = REPO / ".devbox" / "nix" / "profile" / "default" / "bin" / "clang"

# Allocations between two whole-heap collections in the `gc` build. The
# corpus is held at 1,000 (`geng-c-gc`), which the compiler, with its larger
# heap and its millions of allocations, does not finish at (§SH96).
GC_STRESS = 1_000_000
# Every `gc` or `ubsan` run takes this many of the corpus's cases, the same
# ones each time: the first of a shuffle by a fixed seed.
SAMPLE = {"accept": 80, "reject": 40}
UBSAN = "-O1 -g -fsanitize=undefined,float-cast-overflow -fno-sanitize-recover=all -Wno-unused-command-line-argument"


def environment(home: Path) -> dict[str, str]:
    home.mkdir(parents=True, exist_ok=True)
    e = {k: v for k, v in os.environ.items() if not k.startswith("GENG_")}
    return {**e, "GENG_HOME": str(home), "GENG_STD": str(REPO / "std"), "NO_COLOR": "1",
            "PATH": f"{CLANG.parent}:{e['PATH']}"}  # fmt: skip


def quietly(out: bytes) -> str:
    """What the compiler printed, without its progress."""
    text = re.sub(r"[^\n]*\r", "", out.decode("utf-8", "replace"))
    return re.sub(r"Compiling[ .()\d]*", "", text).strip()


# PROOFS


def key(goal: dict, module: str) -> str:
    about = re.sub(r"\s+", " ", f"{goal['about']}: {goal['reason']}")
    about = re.sub(r", when .*?(?=, so |$)", "", about)
    about = re.sub(r"\d+:\d+", "_", about)
    about = re.sub(r"\b(element|member) \d+", r"\1", about)
    return f"{module}.{goal['def']}\t{about}"


def report(which: str) -> dict:
    out = WORK / f"{which}.json"
    out.unlink(missing_ok=True)
    done = subprocess.run([str(APP), "report", which, "Main", "--json", str(out)], cwd=NATIVE,
                          env=environment(WORK / f"home-{which}"), capture_output=True, timeout=1500)  # fmt: skip
    if not out.exists():
        sys.exit(f"self: geng report {which} wrote no report:\n{quietly(done.stdout + done.stderr)[-3000:]}")
    return json.loads(out.read_text())


def held(name: str, now: list[str], record: bool) -> bool:
    """NOW against the recorded list NAME, as a bag: two sums of a definition
    may read alike."""
    path = LISTS / name
    now = sorted(now)
    if record:
        path.write_text("".join(line + "\n" for line in now))
        print(f"{name}: {len(now)} recorded")
        return True
    was = path.read_text().splitlines() if path.exists() else []
    new, gone = list(now), []
    for line in was:
        if line in new:
            new.remove(line)
        else:
            gone.append(line)
    for line in new:
        print(f"NEW   {name}: {line}")
    for line in gone:
        print(f"gone  {name}: {line}")
    print(f"{name}: {len(now)} lines, {len(new)} new, {len(gone)} gone")
    return not new


def proofs(a: argparse.Namespace) -> bool:
    with concurrent.futures.ThreadPoolExecutor(2) as ex:
        checked, large = ex.map(report, ["proofs", "overflow"])
    opened = [key(g, m["name"]) for m in checked["modules"] for g in m["goals"] if g["verdict"] == "open"]
    if len(opened) != checked["totals"]["open"]:
        sys.exit(f"self: {len(opened)} open goals listed and {checked['totals']['open']} counted")
    wide = [re.sub(r"\d+:\d+", "_", f"{o['module']}.{o['definition']}\t{o['sum']}") for o in large["overflows"]]
    return all([held("open.txt", opened, a.record), held("overflow.txt", wide, a.record)])


# LIMITS


def branches(n: int, pattern: str) -> str:
    return "".join(f"        {pattern.format(i)} ->\n            {i}\n\n" for i in range(n))


def record_uses(n: int) -> str:
    """N functions over a record of 60 fields, each a record of 20 or an array
    of them: each use wrote the record's type out again before §SH95, and
    four times this N took twice the memory it does since."""
    inner = "type alias In =\n    { " + "\n    , ".join(f"g{i} : Maybe (Array Int)" for i in range(20)) + "\n    }\n\n\n"
    outer = "type alias R =\n    { " + "\n    , ".join(f"f{i} : {'In' if i % 2 else 'Array In'}" for i in range(60)) + "\n    }\n\n\n"
    pick = "step : R -> R\nstep r =\n    r\n\n\npick : Int -> R -> Maybe R\npick n r =\n    if n == 0 then\n        Nothing\n\n    else\n        Just r\n\n\n"
    uses = "".join(
        f"use{i} : R -> R\nuse{i} r =\n    when pick {i} (step r) is\n        Just s ->\n            step (step {{ s | f0 = [] }})\n\n"
        f"        Nothing ->\n            step r\n\n\n"
        for i in range(n)
    )
    return inner + outer + pick + uses + "value : R -> R\nvalue =\n    use1\n"


SHAPES = {
    "sum": (2000, lambda n: "value = 1" + " + 1" * n + "\n"),
    "list": (4000, lambda n: "value = [" + ", ".join(f'"a{i}"' for i in range(n)) + "]\n"),
    "definitions": (2000, lambda n: "".join(f"v{i} =\n    {i}\n\n\n" for i in range(n)) + "value = v1\n"),
    "number-branches": (2000, lambda n: "value : Int -> Int\nvalue n =\n    when n is\n" + branches(n, "{}") + "        _ ->\n            0\n"),
    "string-branches": (2000, lambda n: "value : String -> Int\nvalue n =\n    when n is\n" + branches(n, '"k{}"') + "        _ ->\n            0\n"),
    "constructors": (1000, lambda n: "type T\n    = " + "\n    | ".join(f"C{i}" for i in range(n)) + "\n\n\nvalue : T -> Int\nvalue t =\n    when t is\n" + branches(n, "C{}")),
    "pipes": (1000, lambda n: "value = 1" + "\n    |> (\\x -> x)" * n + "\n"),
    "record": (1000, lambda n: "value = { " + ", ".join(f"f{i} = {i}" for i in range(n)) + " }\n"),
    "record-uses": (50, lambda n: record_uses(n)),
}  # fmt: skip


def measured(command: list[str], cwd: Path, home: Path) -> tuple[float, int, str]:
    """CPU seconds, peak MB and what it printed."""
    with open(cwd / "out.txt", "wb") as out:
        child = subprocess.Popen(command, cwd=cwd, env=environment(home), stdout=out, stderr=subprocess.STDOUT)
        _, status, used = os.wait4(child.pid, 0)
    child.returncode = os.waitstatus_to_exitcode(status)
    text = quietly((cwd / "out.txt").read_bytes())
    if child.returncode < 0:
        text = f"signal {-child.returncode}\n{text}"
    return used.ru_utime + used.ru_stime, used.ru_maxrss // 1024, text


def project(where: Path, source: str) -> Path:
    shutil.rmtree(where, ignore_errors=True)
    (where / "src").mkdir(parents=True)
    (where / "geng.toml").write_text('[application]\ngeng = "0.1.0 <= v"\nruntime = "node"\n')
    (where / "src" / "Main.geng").write_text(source)
    return where


def limits(a: argparse.Namespace) -> bool:
    home = WORK / "home-limits"
    measured([str(APP), "make", "Main"], project(WORK / "limits" / "warm", "module Main exposing (value)\n\n\nvalue =\n    1\n"), home)
    ok, rows, was = True, [], {}
    own = LISTS / f"limits-{socket.gethostname().lower()}.tsv"
    path = own if own.exists() else LISTS / "limits.tsv"
    if path.exists():
        was = {n: (float(s), int(m)) for n, s, m in (l.split("\t") for l in path.read_text().splitlines()[1:])}

    def shape(name: str) -> tuple[str, float, float, int, str]:
        size, source = SHAPES[name]
        small, large = (
            measured([str(APP), "make", "Main"], project(WORK / "limits" / f"{name}-{n}", "module Main exposing (value)\n\n\n" + source(n)), home)
            for n in (size, 4 * size)
        )
        bad = next((t for t in (small[2], large[2]) if "Success!" not in t), "")
        return name, small[0], large[0], large[1], bad

    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        shapes = list(ex.map(shape, SHAPES))
    for name, small, cpu, peak, bad in shapes:
        if bad:
            print(f"FAIL  {name}: did not build: {bad[:600]}")
            ok = False
        # below a tenth of a second the first run is the process starting
        if cpu > 8 * max(small, 0.25):
            print(f"FAIL  {name}: four times the size takes {cpu:.2f} s, from {small:.2f} s: more than in proportion")
            ok = False
        rows.append((name, cpu, peak))
    itself = WORK / "limits" / "itself"
    itself.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(WORK / "home-itself", ignore_errors=True)
    cpu, peak, _ = measured(["sh", "-c", f'cd "{NATIVE}" && exec "{APP}" report overflow Main'], itself, WORK / "home-itself")
    rows.append(("itself", cpu, peak))
    for name, cpu, peak in rows:
        s, m = was.get(name, (0.0, 0))
        note = ""
        if not a.record and (peak > m * 1.3 or cpu > s * 2.5 + 0.5):
            note, ok = "  FAIL: over the limit (memory 1.3 times what is recorded, CPU time 2.5)", False
        print(f"{name:16} {cpu:7.2f} s {peak:6} MB   recorded {s:7.2f} s {m:6} MB{note}")
    if a.record:
        path.write_text("shape\tcpu s\tpeak MB\n" + "".join(f"{n}\t{c:.2f}\t{p}\n" for n, c, p in rows))
    return ok


# THE COMPILER BUILT TO CATCH ITS OWN FAULTS


def built(name: str, cflags: str) -> Path:
    """The compiler built with CFLAGS by the one that is there, kept while
    `compiler/app` is the same file."""
    out, stamp = WORK / f"app-{name}", WORK / f"app-{name}.of"
    now = f"{cflags}\n{APP.stat().st_mtime_ns} {APP.stat().st_size}\n"
    if out.exists() and stamp.exists() and stamp.read_text() == now:
        return out
    e = {**environment(WORK / f"home-build-{name}"), "GENG_CC": str(CLANG), "GENG_CFLAGS": cflags,
         "GENG_C_PARTS": "4", "NIX_HARDENING_ENABLE": ""}  # fmt: skip
    done = subprocess.run([str(APP), "make", "Main", f"--output={out}"], cwd=NATIVE, env=e, capture_output=True, timeout=1500)
    if done.returncode != 0:
        sys.exit(f"self: the {name} compiler did not build:\n{quietly(done.stdout + done.stderr)[-3000:]}")
    stamp.write_text(now)
    return out


def answer(app: Path, case: run.Case, ws: run.Workspace, home: Path) -> tuple[str, bytes]:
    """What APP says of CASE, staged and built as `run.py`'s `geng-hs` does,
    from no cache of the project's, and the program it wrote."""
    ws.stage(case)
    shutil.rmtree(ws.dir / ".geng", ignore_errors=True)
    command = ws.target.compile_cmd(case.entry_module if case.kind == "accept" else case.root_module, "app")
    try:
        done = subprocess.run([str(app), *command[1:]], cwd=ws.dir, env=environment(home), capture_output=True, timeout=600)
    except subprocess.TimeoutExpired:
        return "no answer in 600 s", b""
    js = ws.dir / "app"
    return f"exit {done.returncode}\n{quietly(done.stdout + done.stderr)}", js.read_bytes() if js.exists() else b""


def against(name: str, app: Path, a: argparse.Namespace) -> bool:
    """APP held to the plain compiler over the sample."""
    target = run.TARGETS["geng-hs"]
    target.prepare()
    # A case with packages of its own needs a manifest of its own.
    cases = [c for c in run.load_cases(["accept", "reject"]) if not c.packages and not c.requires]
    random.Random(1).shuffle(cases)
    cases = [c for c in cases if a.filter in c.name] if a.filter else [c for kind, n in SAMPLE.items() for c in [c for c in cases if c.kind == kind][:n]]
    homes = {"plain": WORK / "home-plain", name: WORK / f"home-{name}"}
    spaces: queue.Queue[run.Workspace] = queue.Queue()
    for i in range(a.jobs):
        spaces.put(run.Workspace(target, i, root=WORK / "cases" / name))
    seen: list[str] = []

    def one(case: run.Case) -> str | None:
        ws = spaces.get()
        try:
            plain, other = answer(APP, case, ws, homes["plain"]), answer(app, case, ws, homes[name])
        finally:
            spaces.put(ws)
        seen.append("built" if plain[0].startswith("exit 0") else "refused")
        if plain == other:
            return None
        diff = "\n".join(list(difflib.unified_diff(plain[0].splitlines(), other[0].splitlines(), "plain", name, lineterm=""))[:40])
        return f"FAIL  {name} {case.id}: {'the text differs' if plain[0] != other[0] else 'the JavaScript differs'}\n{diff}"

    started = time.time()
    # `core` compiles once in each home, before the workers.
    first = one(cases[0])
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
        failed = [f for f in [first, *ex.map(one, cases[1:])] if f]
    print("\n".join(failed), end="\n" if failed else "")
    print(f"{name}: {len(cases) - len(failed)} of {len(cases)} cases as the plain compiler "
          f"({seen.count('built')} built, {seen.count('refused')} refused) in {time.time() - started:.0f} s")  # fmt: skip
    return not failed


def ubsan(a: argparse.Namespace) -> bool:
    return against("ubsan", built("ubsan", UBSAN), a)


def gc(a: argparse.Namespace) -> bool:
    return against("gc", built("gc", f"-O1 -g -DGENG_GC_STRESS={GC_STRESS}"), a)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-p", "--part", action="append", choices=PARTS, help="only this part (default: all)")
    ap.add_argument("-f", "--filter", default="", help="only cases whose name contains this")
    ap.add_argument("-j", "--jobs", type=int, default=4)
    ap.add_argument("--record", action="store_true", help="write proofs' and limits' lists from this build")
    a = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    LISTS.mkdir(exist_ok=True)
    parts = a.part or list(PARTS)
    good = [p for p in parts if globals()[p](a)]
    print(f"self: {len(good)} of {len(parts)} parts pass" + ("" if len(good) == len(parts) else f"; failed: {', '.join(p for p in parts if p not in good)}"))
    return 0 if len(good) == len(parts) else 1


if __name__ == "__main__":
    sys.exit(main())
