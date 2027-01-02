#!/usr/bin/env python3
"""Random programs put to the compiler, for a time (`docs/m4-self-host.md`
§SH97, Dgmk146).

    ./harness/fuzz.py                        # every part, five minutes each, a seed of today's
    ./harness/fuzz.py -p sound --seconds 60  # one part: damage, edits, sound, data, layout, promises, widths, predicates, recursion, elements, mutants, programs or rewrites
    ./harness/fuzz.py -p edits --seed 41     # the seed a failure named

The nightly gate that looks for what nobody wrote a case for. The seed is the
day's, so each night's programs are new, and it is printed.

- **damage**: corpus sources with tokens removed, moved, doubled and made up.
  The compiler answers with a report or a program: a signal, a hang, or an
  exit with neither is a failure. One in eight is also put to `app-node`,
  the same command line on node, which must say and write the same.
- **edits**: a corpus program of several modules, edited again and again. The
  build that has the last one's cache must say and write what a build
  with none does.
- **sound**: functions whose result has a refinement, over arithmetic,
  tests and loops. One the compiler accepts is proved, and is then evaluated
  here at the edges of `Int`: an answer its refinement refuses is a proof of
  something false. The oracle gate holds the solver to Z3; this holds what the
  solver is asked.

- **data**: the same over arrays, lists, bytes, dictionaries, sets, records and
  wide integers, measures of them, lemmas, and functions that call themselves,
  each other and what they are given, and rely on what each promises
  (`fuzz_data.py`).
- **programs**: whole programs of every kind of value (`fuzz_programs.py`), on
  node with no pass but `tailcall`, with all, with one left out and with `--optimize`, on
  the BEAM, and natively under UBSan, with the collector stressed and with a
  pass left out. All print the same (§SH106).
- **rewrites**: a corpus program, or a random one, and the same with its locals
  named again, its declarations in another order, its values wrapped, or a
  random one split over several modules (`fuzz_rewrites.py`), which must answer
  the same and be refused the same (§SH107, §SH112).
- **layout**: programs that hand records to code that knows some of their
  fields (`fuzz_layout.py`), which must print natively what they print on node.
  They are built with `GENG_CORE_LINT`, whose `Geng.Pass.Layout` names the
  place a wrong layout first is.
- **promises**: what `core`'s signatures promise, which the checker takes from
  a primitive and a `@trusted` function with no proof, evaluated on node, the
  BEAM and natively (`fuzz_promises.py`).
- **widths**: claims about arithmetic, bits and conversions at every integer
  type, made of what a program answered and held to all it answered
  (`fuzz_widths.py`).
- **predicates**: refinements of sums, products, divisions and bits at every
  integer type, each an integer of any size, evaluated here at the types' ends
  (`fuzz_predicates.py`, `docs/m4-lemmas.md` §LM61).
- **recursion**: functions and lemmas that call themselves and each other and
  promise mostly what is not so, followed call by call where the checker takes
  them (`fuzz_recursion.py`, `docs/m4-lemmas.md` §LM65), and the same over trees,
  arrays and measures that call themselves (`fuzz_shapes.py`, §LM66).
- **elements**: the same of what is in arrays, sets, dictionaries, builders and
  `Maybe`s that went through `core`'s functions (`fuzz_elements.py`).
- **mutants**: `core`'s proved functions with a change in each, what the checker
  then refuses changed back, and what it still proves run (`fuzz_mutants.py`).

A failure is written to `.harness-work/fuzz/failures/`, whole. Keep it as a
corpus case with its fix."""

from __future__ import annotations

import argparse
import collections
import concurrent.futures
import datetime
import json
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fuzz_data  # noqa: E402
import fuzz_elements  # noqa: E402
import fuzz_layout  # noqa: E402
import fuzz_mutants  # noqa: E402
import fuzz_predicates  # noqa: E402
import fuzz_programs  # noqa: E402
import fuzz_promises  # noqa: E402
import fuzz_recursion  # noqa: E402
import fuzz_rewrites  # noqa: E402
import fuzz_shapes  # noqa: E402
import fuzz_widths  # noqa: E402
import run  # noqa: E402

REPO = HERE.parent
APP = REPO / "compiler" / "app"
APP_NODE = REPO / "compiler" / "app-node"
NODE = REPO / "compiler" / ".devbox" / "nix" / "profile" / "default" / "bin" / "node"
WORK = REPO / ".harness-work" / "fuzz"
FAILURES = WORK / "failures"
PARTS = ("damage", "edits", "sound", "data", "layout", "promises", "widths", "predicates", "recursion", "elements", "mutants", "programs", "rewrites")
MANIFEST = '[application]\ngeng = "0.1.0 <= v"\nruntime = "node"\n'


def environment(home: str) -> dict[str, str]:
    e = {k: v for k, v in os.environ.items() if not k.startswith("GENG_")}
    # devbox's Erlang and clang, whatever shell this is started from; and, under
    # `devbox run`, clang without the `-fwrapv` its hardening adds, which hides
    # a signed overflow from UBSan
    path = f"{run.devbox_bin()}:{e.get('PATH', '')}"
    return {**e, **run.c_env(), "PATH": path, "GENG_HOME": str(WORK / home), "GENG_STD": str(REPO / "std"), "NO_COLOR": "1"}


def fresh(where: Path) -> Path:
    shutil.rmtree(where, ignore_errors=True)
    (where / "src").mkdir(parents=True)
    (where / "geng.toml").write_text(MANIFEST)
    return where


def build(command: list[str], where: Path, home: str, main: str = "Main") -> tuple[str, str, bytes]:
    """How it ended, what it said without its progress, and what it wrote."""
    out = where / "out.js"
    out.unlink(missing_ok=True)
    try:
        done = subprocess.run([*command, "make", main, "--output=out.js"], cwd=where, env=environment(home), capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "hang", "", b""
    text = re.sub(r"[^\n]*\r", "", (done.stdout + done.stderr).decode("utf-8", "replace"))
    text = re.sub(r"Compiling[ .()\d]*", "", text)
    text = re.sub(r"Success! Compiled \d+ modules?\.", "Success!", text)
    return f"exit {done.returncode}", text.strip(), out.read_bytes() if out.exists() else b""


def failure(part: str, seed: str, what: str, body: str) -> None:
    FAILURES.mkdir(parents=True, exist_ok=True)
    path = FAILURES / f"{part}-{seed}.txt"
    path.write_text(f"{what}\n\n{body}\n")
    print(f"FAIL  {part} {seed}: {what} ({path.relative_to(REPO)})", flush=True)


# DAMAGE

TOKEN = re.compile(r"\s+|[A-Za-z_][\w.]*|\d+|\"[^\"\n]*\"|[^\w\s]+")
MADE_UP = ["(", "{", "[", ")", "}", "]", "when", "is", "let", "in", "if", "->", "|", "=", ":", '"', "'", "\\", '"""', "{-", "-}", "--",
           "99999999999999999999", "-2147483648", "0x", "1.0e", "@derive(", "where", "é", "\U0001f600", "\x00", "\t", "\r", "\ufeff"]  # fmt: skip


def damaged(text: str, r: random.Random) -> str:
    tokens = TOKEN.findall(text)
    for _ in range(r.choice([1, 1, 1, 2, 3])):
        i, j = r.randrange(len(tokens)), r.randrange(len(tokens))
        how = r.randrange(7)
        if how == 0:
            del tokens[i]
        elif how == 1:
            tokens.insert(i, tokens[j])
        elif how == 2:
            tokens[i], tokens[j] = tokens[j], tokens[i]
        elif how == 3:
            tokens[i] = tokens[j]
        elif how == 4:
            tokens.insert(i, r.choice(MADE_UP))
        elif how == 5 and r.random() < 0.3:
            tokens = tokens[: i + 1]
        else:
            names = [n for n, t in enumerate(tokens) if t[0].isalpha()]
            if names:
                tokens[r.choice(names)] = tokens[r.choice(names)]
        tokens = tokens or ["x"]
    return "".join(tokens)


def corpus() -> list[tuple[run.Case, list[Path]]]:
    """The accept cases `geng-hs` runs in the shell every case shares, with
    their sources."""
    cases = [c for c in run.load_cases(["accept"]) if not c.packages and not c.requires]
    return [(c, sorted((c.path / "src").rglob("*.geng"))) for c in cases if not list((c.path / "src").rglob("*.js"))]


def staged(where: Path, case: run.Case) -> str:
    """A project of the case's sources, with the module that runs it when it
    has no `main`, and the module to build."""
    fresh(where)
    shutil.copytree(case.path / "src", where / "src", dirs_exist_ok=True)
    if case.shape != "main":
        (where / "src" / "Harness").mkdir(exist_ok=True)
        (where / "src" / "Harness" / "Runner.geng").write_text(run.TARGETS["geng-hs"].runner(case))
    return case.entry_module


def damage(r: random.Random, tag: str, n: int, worker: int) -> str:
    case, sources = r.choice(ONE_MODULE)
    name, where = case.name, WORK / "damage" / f"w{worker}"
    module = staged(where, case)
    text = damaged(sources[0].read_text(), r)
    (where / "src" / sources[0].name).write_bytes(text.encode("utf-8"))
    status, said, js = build([str(APP)], where, "home-damage", module)
    reported = re.search(r"^-- [A-Z]", said, re.M) is not None
    if status not in ("exit 0", "exit 1") or (status == "exit 1" and not reported) or (status == "exit 0" and "Success!" not in said):
        failure("damage", f"{tag}-{n}", f"{status} with {'a' if reported else 'no'} report, from {name}", f"{said[-3000:]}\n\n=== src/{sources[0].name}\n{text}")
        return "failed"
    if n % 8 == 0:
        shutil.rmtree(where / ".geng", ignore_errors=True)
        other = build([str(NODE), str(APP_NODE)], where, "home-damage-node", module)
        if other != (status, said, js):
            failure("damage", f"{tag}-{n}", f"native and node differ, from {name}", f"=== native {status}\n{said}\n=== node {other[0]}\n{other[1]}\n=== JavaScript the same: {other[2] == js}\n=== src/{sources[0].name}\n{text}")
            return "failed"
    return "built" if status == "exit 0" else "refused"


# EDITS


def edited(text: str, r: random.Random) -> str:
    """An edit a person might make: most compile."""
    how = r.randrange(6)
    numbers = [m for m in re.finditer(r"(?<![\w.\"])\d{1,4}(?![\w.\"])", text)]
    if how <= 1 and numbers:
        m = r.choice(numbers)
        return text[: m.start()] + str(r.randrange(1000)) + text[m.end():]
    if how == 2:
        extra = f"added{r.randrange(10**6)} : Int\nadded = 1\n" if r.random() < 0.2 else "-- a comment\n"
        return text.rstrip("\n") + "\n\n\n" + extra
    if how == 3:
        signatures = [m for m in re.finditer(r"^[a-z]\w* : [^\n]*\n(?=[a-z])", text, re.M)]
        if signatures:
            m = r.choice(signatures)
            return text[: m.start()] + text[m.end():]
    if how == 4:
        strings = [m for m in re.finditer(r'"[\w ]+"', text)]
        if strings:
            m = r.choice(strings)
            return text[: m.start()] + f'"s{r.randrange(100)}"' + text[m.end():]
    return damaged(text, r)


def edits(r: random.Random, tag: str, n: int, worker: int) -> str:
    case, sources = r.choice(SEVERAL)
    name, warm, cold = case.name, WORK / "edits" / f"w{worker}", WORK / "edits" / f"c{worker}"
    module = staged(warm, case)
    good = {p.relative_to(case.path / "src"): p.read_text() for p in sources}
    now, history, ended = dict(good), [], collections.Counter()
    build([str(APP)], warm, "home-edits", module)
    for _ in range(8):
        at = r.choice(list(now))
        # half the time from the last good text, so that a refusal is undone
        now[at] = good[at] if r.random() < 0.3 else edited(now[at] if r.random() < 0.5 else good[at], r)
        history.append((at, now[at]))
        (warm / "src" / at).write_bytes(now[at].encode("utf-8"))
        a = build([str(APP)], warm, "home-edits", module)
        shutil.rmtree(cold, ignore_errors=True)
        shutil.copytree(warm, cold, ignore=shutil.ignore_patterns(".geng", "out.js"))
        b = build([str(APP)], cold, "home-edits", module)
        ended[a[0]] += 1
        if a != b:
            steps = "\n".join(f"=== edit {i + 1}: src/{p}\n{t}" for i, (p, t) in enumerate(history))
            failure("edits", f"{tag}-{n}", f"the cached build differs after {len(history)} edits of {name}",
                    f"=== with the cache, {a[0]}\n{a[1]}\n=== without, {b[0]}\n{b[1]}\n=== JavaScript the same: {a[2] == b[2]}\n{steps}")  # fmt: skip
            return "failed"
        if a[0] == "exit 0":
            good[at] = now[at]
    return "built" if ended["exit 0"] else "refused"


# SOUND

LOW, HIGH = -(2**31), 2**31 - 1
EDGES = [LOW, LOW + 1, -(2**30), -65537, -65536, -46341, -257, -33, -32, -2, -1, 0, 1, 2, 3, 7, 31, 32, 33, 100, 255, 256, 46340, 46341, 65535, 65536, 2**30, HIGH - 1, HIGH]


def wrap(n: int) -> int:
    return (n + 2**31) % 2**32 - 2**31


def quotient(a: int, b: int) -> int:
    if b == 0:
        return 0
    q = abs(a) // abs(b)
    return wrap(q if (a < 0) == (b < 0) else -q)


class OutOfTurns(Exception):
    pass


# An expression is its text and a function of the environment.
def number(r: random.Random, env: list[str], depth: int):
    if depth <= 0 or r.random() < 0.2:
        if r.random() < 0.7:
            v = r.choice(env)
            return v, lambda e: e[v]
        k = r.choice([0, 1, 2, 3, 8, 16, 100, 255, 65536, HIGH, -1, -2]) if r.random() < 0.8 else r.choice(EDGES)
        return (f"({k})" if k < 0 else str(k)), lambda e: k
    how = r.randrange(12)
    at, a = number(r, env, depth - 1)
    bt, b = number(r, env, depth - 1)
    if how <= 1:
        return f"({at} + {bt})", lambda e: wrap(a(e) + b(e))
    if how == 2:
        return f"({at} - {bt})", lambda e: wrap(a(e) - b(e))
    if how == 3:
        k = r.choice([2, 3, 4, 10, 256, 65536, -1])
        return f"({at} * ({k}))", lambda e: wrap(a(e) * k)
    if how == 4:
        k = r.choice([1, 2, 3, 10, 256, -1])
        return f"({at} // ({k}))", lambda e: quotient(a(e), k)
    if how == 5:
        k = r.choice([1, 2, 7, 10, 256])
        return f"(modBy {k} {at})", lambda e: a(e) % k
    if how == 6:
        return f"(min {at} {bt})", lambda e: min(a(e), b(e))
    if how == 7:
        return f"(max {at} {bt})", lambda e: max(a(e), b(e))
    if how == 8:
        k = r.choice([1, 7, 15, 255, 65535, -8, HIGH])
        return f"(Bitwise.and {at} ({k}))", lambda e: wrap(a(e) & k)
    if how == 9:
        k = r.choice([1, 4, 16, 31])
        if r.random() < 0.5:
            return f"(Bitwise.shiftRightBy {k} {at})", lambda e: a(e) >> k
        return f"(Bitwise.shiftLeftBy {k} {at})", lambda e: wrap(a(e) << k)
    ct, c = test(r, env, depth - 1)
    return f"(if {ct} then {at} else {bt})", lambda e: a(e) if c(e) else b(e)


def test(r: random.Random, env: list[str], depth: int):
    if depth > 0 and r.random() < 0.25:
        at, a = test(r, env, depth - 1)
        bt, b = test(r, env, depth - 1)
        if r.random() < 0.5:
            return f"({at} && {bt})", lambda e: a(e) and b(e)
        return f"({at} || {bt})", lambda e: a(e) or b(e)
    at, a = number(r, env, min(depth, 1))
    bt, b = number(r, env, 0)
    sign, f = r.choice([("<", lambda x, y: x < y), ("<=", lambda x, y: x <= y), (">", lambda x, y: x > y), (">=", lambda x, y: x >= y), ("==", lambda x, y: x == y), ("/=", lambda x, y: x != y)])
    return f"({at} {sign} {bt})", lambda e: f(a(e), b(e))


def body(r: random.Random):
    """A function's body over `a` and `b`: an expression, or a loop."""
    env = ["a", "b"]
    if r.random() < 0.5:
        lt, let = number(r, env, 2)
        xt, x = number(r, env + ["x"], 3)
        return f"    let\n        x =\n            {lt}\n    in\n    {xt}\n", lambda e: x({**e, "x": let(e)}), ""
    inside = ["i", "acc", "a", "b"]
    stop_t, stop = r.choice([("i >= a", lambda e: e["i"] >= e["a"]), ("i <= 0", lambda e: e["i"] <= 0), ("i == b", lambda e: e["i"] == e["b"]), ("acc > a", lambda e: e["acc"] > e["a"])])
    step = r.choice([1, 1, 2, -1, -1, -3])
    next_t, nxt = number(r, inside, 2)
    end_t, end = number(r, inside, 1)
    start_t, start = number(r, env, 1)
    from_t, frm = r.choice([("0", lambda e: 0), ("a", lambda e: e["a"]), ("b", lambda e: e["b"]), ("1", lambda e: 1)])

    def run(e: dict) -> int:
        i, acc = frm(e), start(e)
        for _ in range(3000):
            now = {**e, "i": i, "acc": acc}
            if stop(now):
                return end(now)
            i, acc = wrap(i + step), nxt(now)
        raise OutOfTurns

    loop = (f"LOOP : Int -> Int -> Int -> Int -> Int\nLOOP a b i acc =\n    if {stop_t} then\n        {end_t}\n\n    else\n"
            f"        LOOP a b (i + ({step})) {next_t}\n\n\n")  # fmt: skip
    return f"    LOOP a b {from_t} {start_t}\n", run, loop


def predicate(r: random.Random, seen: list[tuple[int, int, int]]):
    """A predicate true of what was SEEN at small arguments, and so often of
    all: (a, b, answer) each."""
    low, high = min(v for _, _, v in seen), max(v for _, _, v in seen)
    ways = [(f"{low} <= r", lambda a, b, v: low <= v), (f"r <= {high}", lambda a, b, v: v <= high),
            (f"{low} <= r && r <= {high}", lambda a, b, v: low <= v <= high)]  # fmt: skip
    for t, f in [("a <= r", lambda a, b, v: a <= v), ("r <= a", lambda a, b, v: v <= a), ("r <= b", lambda a, b, v: v <= b), ("b <= r", lambda a, b, v: b <= v),
                 ("r <= a + b", lambda a, b, v: v <= a + b), ("r < a", lambda a, b, v: v < a), ("r /= a", lambda a, b, v: v != a), ("0 <= r", lambda a, b, v: 0 <= v)]:  # fmt: skip
        if all(f(*s) for s in seen):
            ways += [(t, f)] * 2
    return r.choice(ways)


ARGUMENT = [("Int", None, lambda v: True), ("Int", "0 <= {}", lambda v: v >= 0), ("Int", "0 < {} && {} < 1000", lambda v: 0 < v < 1000), ("Int", "{} <= 0", lambda v: v <= 0)]


def sound(r: random.Random, tag: str, n: int, worker: int) -> str:
    text, made = f"module Main exposing ({", ".join(f"f{i}" for i in range(40))})\n\nimport Bitwise\n\n\n", []
    while len(made) < 40:
        name = f"f{len(made)}"
        written, value, loop = body(r)
        kinds = [r.choice(ARGUMENT) if r.random() < 0.6 else ARGUMENT[0] for _ in "ab"]
        fits = lambda a, b, kinds=kinds: kinds[0][2](a) and kinds[1][2](b)  # noqa: E731
        seen = []
        for a in (-3, -1, 0, 1, 2, 5, 17):
            for b in (-2, 0, 1, 4, 9):
                try:
                    if fits(a, b):
                        seen.append((a, b, value({"a": a, "b": b})))
                except OutOfTurns:
                    pass
        if len(seen) < 3:
            continue
        said, holds = predicate(r, seen)
        types = []
        for v, (t, where, _) in zip("ab", kinds):
            used = where is not None or re.search(rf"\b{v}\b", said)
            types.append(f"({v} : {t}{' where ' + where.format(v, v) if where else ''})" if used else t)
        made.append((name, value, fits, holds, said))
        text += loop.replace("LOOP", f"{name}loop")
        text += f"{name} : {types[0]} -> {types[1]} -> (r : Int where {said})\n{name} a b =\n{written.replace('LOOP', f'{name}loop')}\n\n"
    where = fresh(WORK / "sound" / f"w{worker}")
    (where / "src" / "Main.geng").write_text(text)
    try:
        done = subprocess.run([str(APP), "make", "Main"], cwd=where, env={**environment("home-sound"), **UNCHECKED}, capture_output=True, timeout=300)
    except subprocess.TimeoutExpired:
        failure("sound", f"{tag}-{n}", "the checker hangs", text)
        return "failed"
    said = re.sub(r"[^\n]*\r", "", (done.stdout + done.stderr).decode("utf-8", "replace"))
    titles = set(re.findall(r"^-- ([A-Z][A-Z ]+[A-Z])", said, re.M))
    # An error of any other kind stops the build before the checker.
    if done.returncode not in (0, 1) or titles - REFUSALS:
        failure("sound", f"{tag}-{n}", f"exit {done.returncode}, {', '.join(sorted(titles)) or 'no report'}", f"{said[-4000:]}\n\n{text}")
        return "failed"
    refused = {m for m in re.findall(r"\b(f\d+)\b", said)} | {m for m in re.findall(r"\b(f\d+)loop\b", said)}
    starts = {name: text[: text.index(f"\n{name} :")].count("\n") + 2 for name, *_ in made}
    for row in (int(x) for x in re.findall(r"^(\d+)\|", said, re.M)):
        refused |= {max((s, name) for name, s in starts.items() if s <= row)[1]} if row >= min(starts.values()) else set()
    counts["proved"] += len(made) - len(refused & {m[0] for m in made})
    counts["not proved"] += len(refused & {m[0] for m in made})
    for name, value, fits, holds, claim in made:
        if name in refused:
            continue
        tries = [(a, b) for a in EDGES for b in EDGES] + [(r.randint(LOW, HIGH), r.randint(LOW, HIGH)) for _ in range(100)] + [(r.randint(-300, 1200), r.randint(-300, 1200)) for _ in range(100)]
        for a, b in tries:
            if not fits(a, b):
                continue
            try:
                v = value({"a": a, "b": b})
            except OutOfTurns:
                continue
            if not holds(a, b, v):
                at = starts[name] - 1
                failure("sound", f"{tag}-{n}-{name}", f"proved and false: {name} {a} {b} is {v}, and `{claim}` is not so", "\n".join(text.split("\n")[max(0, at - 12): at + 12]) + "\n\n=== the module\n" + text)
                return "failed"
    return "checked"


def data(r: random.Random, tag: str, n: int, worker: int) -> str:
    """A module in rounds: what one proved is kept, for the next's to call."""
    maker = fuzz_data.Maker(r, number, test, wrap)
    for turn in range(4):
        text = maker.module(16)
        where = fresh(WORK / "data" / f"w{worker}")
        (where / "src" / "Main.geng").write_text(text)
        try:
            done = subprocess.run([str(APP), "make", "Main"], cwd=where, env={**environment("home-data"), **UNCHECKED}, capture_output=True, timeout=300)
        except subprocess.TimeoutExpired:
            failure("data", f"{tag}-{n}", "the checker hangs", text)
            return "failed"
        said = re.sub(r"[^\n]*\r", "", (done.stdout + done.stderr).decode("utf-8", "replace"))
        titles = set(re.findall(r"^-- ([A-Z][A-Z ]+[A-Z])", said, re.M))
        if done.returncode == 1 and titles & {"AMBIGUOUS TYPE", "VALUE WITH A CONTEXT"}:
            return "skipped"  # an empty array whose elements nothing says
        starts = sorted((text[: text.index(f"\n{name} :")].count("\n") + 2, name) for name in maker.made)
        rows = [int(x) for x in re.findall(r"^(\d+)\|", said, re.M)]
        if done.returncode not in (0, 1) or titles - REFUSALS or (done.returncode == 1) != bool(rows) or any(row < starts[0][0] - 1 for row in rows):
            failure("data", f"{tag}-{n}", f"exit {done.returncode}, {', '.join(sorted(titles)) or 'no report'}", f"{said[-6000:]}\n\n{text}")
            return "failed"
        # a report shows the row it is about, and a name in one may be a callee's
        refused = {max(((s, name) for s, name in starts if s <= row), default=starts[0])[1] for row in rows}
        judged = list(maker.judged(refused, 120))
        counts["proved"] += len(judged)
        counts["not proved"] += len(maker.new) - len(judged)
        for name, wrong in judged:
            if wrong:
                failure("data", f"{tag}-{n}-{name}", f"proved and false: {name} of {wrong}", f"{maker.made[name]['text']}\n=== it relies on {sorted(maker.made[name]['calls'])}\n\n=== the module\n{text}")
                return "failed"
        maker.keep(refused)
    return "checked"


def layout(r: random.Random, tag: str, n: int, worker: int) -> str:
    """One program on node and natively."""
    text = fuzz_layout.Maker(r).program(24)
    where = fresh(WORK / "layout" / f"w{worker}")
    (where / "src" / "Main.geng").write_text(text)
    said = {}
    for target, command in (("node", [str(NODE)]), ("native", [])):
        (where / "geng.toml").write_text(MANIFEST if target == "node" else MANIFEST.replace('runtime = "node"', 'target = "native"\nruntime = "os"'))
        out = where / f"on-{target}"
        out.unlink(missing_ok=True)
        # a home of each worker's own: the two targets' objects are not shared
        e = {**environment(f"home-layout{worker}"), "GENG_CORE_LINT": "1"}
        try:
            made = subprocess.run([str(APP), "make", "Main", f"--output={out.name}"], cwd=where, env=e, capture_output=True, timeout=300)
            if made.returncode or not out.exists():
                failure("layout", f"{tag}-{n}", f"does not build for {target}", f"{(made.stdout + made.stderr).decode('utf-8', 'replace')[-6000:]}\n\n{text}")
                return "failed"
            ran = subprocess.run([*command, str(out)], cwd=where, env=e, capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            failure("layout", f"{tag}-{n}", f"hangs on {target}", text)
            return "failed"
        said[target] = (ran.returncode, (ran.stdout + ran.stderr).decode("utf-8", "replace"))
    if said["node"][0] or said["node"] != said["native"]:
        pairs = zip(said["node"][1].split("\n"), said["native"][1].split("\n"))
        first = next((f"node says {a!r} and native {b!r}" for a, b in pairs if a != b), f"node ends with {said['node'][0]} and native with {said['native'][0]}")
        failure("layout", f"{tag}-{n}", first, text)
        return "failed"
    return "same"


def promises(r: random.Random, tag: str, n: int, worker: int) -> str:
    """One program of calls, on each backend in turn."""
    std = WORK / "promises" / f"std{worker}"
    found = fuzz_promises.opened(REPO / "std", std) if n == worker else fuzz_promises.modules(REPO / "std" / "core")
    maker = fuzz_promises.Maker(r, found)
    text, order = maker.program(4)
    if maker.uncovered:
        failure("promises", f"{tag}-{n}", f"no argument is made for {maker.uncovered}: give it one, or its reason in SKIPPED", text)
        return "failed"
    where = fresh(WORK / "promises" / f"w{worker}")
    (where / "src" / "Main.geng").write_text(text)
    for target in ("node", "beam", "native"):
        e = {**environment(f"home-promises{worker}"), "GENG_STD": str(std), "GENG_UNCHECKED_REFINEMENTS": "1", "GENG_CFLAGS": SANITIZED}
        try:
            printed = ran_on(target, where, e)
        except Unrun as e:
            failure("promises", f"{tag}-{n}", e.args[0], f"{e.args[1]}\n\n{text}")
            return "failed"
        said = [one.split(":") for one in printed.split()]
        broken = [(name, f"t{i} at turn {one[1]}") for i, (name, one) in enumerate(zip(order, said)) if one[-1] != "-1"]
        if len(said) != len(order) or broken:
            what = f"on {target}: " + (", ".join(f"{name} breaks its promise ({t})" for name, t in broken) or f"{len(said)} answers for {len(order)} calls")
            failure("promises", f"{tag}-{n}", what, text)
            return "failed"
        with met_lock:
            for name, one in zip(order, said):
                met[f"{name} on {target}"] += int(one[0])
    return "held"


def answered(part: str, maker, tag: str, n: int, worker: int) -> str:
    """Functions run on each backend, and then claims about them checked."""
    text = maker.program(24)
    where = fresh(WORK / part / f"w{worker}")
    (where / "src" / "Main.geng").write_text(text)
    said = {}
    # node's answers are the ones the claims are of; one program in eight is
    # also run on the others, whose builds take the longer
    for target in ("node", "beam", "native") if n % 8 == worker % 8 else ("node",):
        try:
            done = ran_on(target, where, {**environment(f"home-{part}{worker}"), "GENG_CFLAGS": SANITIZED})
        except Unrun as e:
            failure(part, f"{tag}-{n}", e.args[0], f"{e.args[1]}\n\n{text}")
            return "failed"
        said[target] = done
        if done != said["node"]:
            at = next(i for i, (x, y) in enumerate(zip(said["node"].split("\n"), done.split("\n"))) if x != y)
            failure(part, f"{tag}-{n}", f"f{at} answers otherwise on {target} than on node", text)
            return "failed"
    if not maker.answers(said["node"]):
        failure(part, f"{tag}-{n}", "the answers are not one for each call", f"{said['node'][:3000]}\n\n{text}")
        return "failed"
    return claimed(part, maker, maker.claims(), where, tag, n, worker)


def claimed(part: str, maker, text: str, where: Path, tag: str, n: int, worker: int) -> str:
    """The claims in TEXT put to the checker, and what it proves of them judged."""
    (where / "geng.toml").write_text(MANIFEST)
    (where / "src" / "Main.geng").write_text(text)
    try:
        done = subprocess.run([str(APP), "make", "Main"], cwd=where, env={**environment(f"home-{part}{worker}"), **UNCHECKED}, capture_output=True, timeout=300)
    except subprocess.TimeoutExpired:
        failure(part, f"{tag}-{n}", "the checker hangs", text)
        return "failed"
    out = re.sub(r"[^\n]*\r", "", (done.stdout + done.stderr).decode("utf-8", "replace"))
    titles = set(re.findall(r"^-- ([A-Z][A-Z ]+[A-Z])", out, re.M))
    rows = [int(x) for x in re.findall(r"^(\d+)\|", out, re.M)]
    if done.returncode not in (0, 1) or titles - REFUSALS or (done.returncode == 1) != bool(rows):
        failure(part, f"{tag}-{n}", f"exit {done.returncode}, {', '.join(sorted(titles)) or 'no report'}", f"{out[-6000:]}\n\n{text}")
        return "failed"
    starts = sorted((text[: text.index(f"\n{c['name']} :")].count("\n") + 2, c["name"]) for c in maker.claimed)
    refused = {max(((s, name) for s, name in starts if s <= row), default=starts[0])[1] for row in rows}
    judged = list(maker.judged(refused))
    counts["proved"] += len(judged)
    counts["not proved"] += len(maker.claimed) - len(judged)
    for c, wrong in judged:
        if wrong:
            failure(part, f"{tag}-{n}-{c['name']}", f"proved and false: {wrong}", f"{c['text']}\n=== the module\n{text}")
            return "failed"
    return "checked"


def widths(r: random.Random, tag: str, n: int, worker: int) -> str:
    return answered("widths", fuzz_widths.Maker(r), tag, n, worker)


def predicates(r: random.Random, tag: str, n: int, worker: int) -> str:
    maker = fuzz_predicates.Maker(r)
    return claimed("predicates", maker, maker.module(40), fresh(WORK / "predicates" / f"w{worker}"), tag, n, worker)


def recursion(r: random.Random, tag: str, n: int, worker: int) -> str:
    # every other program is over trees, arrays and measures
    maker = (fuzz_shapes if n % 2 else fuzz_recursion).Maker(r)
    return claimed("recursion", maker, maker.module(40), fresh(WORK / "recursion" / f"w{worker}"), tag, n, worker)


def elements(r: random.Random, tag: str, n: int, worker: int) -> str:
    return answered("elements", fuzz_elements.Maker(r), tag, n, worker)


def judged(where: Path, std: Path, home: str) -> tuple[str, list[dict]]:
    """The checker's goals over all of the `core` in STD, or why there are none."""
    for old in ("report.json", "report.txt", "errors.txt"):
        (where / old).unlink(missing_ok=True)
    e = {**environment(home), "GENG_STD": str(std), "GENG_REFINE_CORE": "1", "GENG_UNCHECKED_REFINEMENTS": "1", "GENG_CORE_FINGERPRINT": str(where / "fingerprint")}
    e |= {"GENG_REFINE_REPORT": str(where / "report.txt"), "GENG_REFINE_ERRORS": str(where / "errors.txt"), "GENG_REFINE_JSON": str(where / "report.json")}
    try:
        done = subprocess.run([str(APP), "make", "Main", "--output=app"], cwd=where, env=e, capture_output=True, timeout=300)
    except subprocess.TimeoutExpired:
        return "the checker takes more than 300 s", []
    if done.returncode or not (where / "report.json").exists():
        return re.sub(r"[^\n]*\r", "", (done.stdout + done.stderr).decode("utf-8", "replace")), []
    return "", json.loads((where / "report.json").read_text())["goals"]


def mutants(r: random.Random, tag: str, n: int, worker: int) -> str:
    """`core` with some of its functions changed, what the checker refuses
    changed back, and what it proves run."""
    base = WORK / "mutants" / f"w{worker}"
    home = f"home-mutants{worker}"
    sources = fuzz_mutants.read(REPO / "std" / "core")
    calls = fuzz_mutants.Calls(sources)
    fuzz_mutants.copied(REPO / "std", base / "std")
    asked = fresh(base / "asked")
    shutil.copy(REPO / "corpus" / "refine" / "core" / "src" / "Main.geng", asked / "src" / "Main.geng")
    left = fuzz_mutants.changes(r, sources, calls, 40)
    refused = 0
    while left:
        fuzz_mutants.written(sources, left, base / "std" / "core")
        why, goals = judged(asked, base / "std", home)
        if why:
            # one that is not a program: undone, and not the checker's doing
            bad = set()
            for part in re.split(r"(?m)^(?=-- [A-Z])", why):
                module = re.match(r"-- [A-Z ]+ -+ (?:core/)?([\w./]+)", part)
                module = module[1].removesuffix(".geng").replace("/", ".") if module else ""
                if module in sources:
                    bad |= {sources[module].at_row(int(row)) for row in re.findall(r"^(\d+)\|", part, re.M)}
        else:
            bad = {f"{g['module']}.{g['definition']}" for g in goals if not UNCHECKED and g["verdict"] in ("refuted", "undecided")}
            if not bad:
                break
        undone = [c for c in left if c.d.whole in bad]
        if not undone:
            # what a function may be called with is worked out from its
            # module's calls, so a change can be refused where it leads
            undone = [c for c in left if any(c.d.module == b.rpartition(".")[0] for b in bad)]
        if not undone:
            failure("mutants", f"{tag}-{n}", "the checker answers with neither goals nor an error of a changed function", why + "\n" + "\n".join(map(str, left)))
            return "failed"
        counts["not programs" if why else "refused"] += len(undone)
        refused += 0 if why else len(undone)
        left = [c for c in left if c not in undone]
    if not left:
        return "refused whole"
    counts["proved"] += len(left)
    changed = {c.d.whole: c for c in left}
    ran = base / "ran"
    fuzz_promises.opened(base / "std", ran)
    fuzz_mutants.guarded(ran / "core")
    found = [fuzz_mutants.Everything(m, sources[m].text) for m in fuzz_mutants.MODULES]
    e = {**environment(home), "GENG_STD": str(ran), "GENG_UNCHECKED_REFINEMENTS": "1"}
    where = fresh(base / "calls")
    seed = r.random()
    while True:
        maker = fuzz_mutants.Caller(random.Random(seed), found, lambda f: bool(calls.of(f) & changed.keys()))
        text, made = maker.calling(3, uncalled)
        if not made:
            return "not called"
        (where / "src" / "Main.geng").write_text(text)
        built = subprocess.run([str(APP), "make", "Main", "--output=app"], cwd=where, env=e, capture_output=True, timeout=300)
        if not built.returncode:
            break
        # a call the maker cannot write is not written again
        out, lines = (built.stdout + built.stderr).decode("utf-8", "replace"), text.split("\n")
        rows = [next((m[1] for k in range(int(row) - 1, -1, -1) if (m := re.match(r"t(\d+) ", lines[k]))), "") for row in re.findall(r"^(\d+)\|", out, re.M)]
        bad = {made[int(i)][0] for i in rows if i}  # which another worker may have found too
        if not bad:
            failure("mutants", f"{tag}-{n}", "the program that calls them does not build", f"{out[-6000:]}\n\n{text}")
            return "failed"
        uncalled.update(bad)
    ended = "held"
    for i, how in fuzz_mutants.outcomes([str(NODE), "--max-old-space-size=1500"], where, made, e, 2.0).items():
        counts[re.sub(r"\d+", "N", how[:60]) if how.startswith("stopped") else how.split(" ")[0]] += 1
        if not how.startswith(("broke", "outside")):
            continue
        reached = set().union(*(calls.of(f) for f in made[i][0].split(" ")))
        behind = [str(changed[f]) for f in sorted(reached & changed.keys())]
        trusted = [f for f in reached if "@trusted" in calls.marks.get(f, "") and calls.of(f) & changed.keys()]
        if trusted:
            counts["behind a trusted function"] += 1
            continue
        failure("mutants", f"{tag}-{n}-{i}", f"proved and false: {made[i][0]} {how}", "\n".join(behind) + f"\n\n{made[i][1]}")
        ended = "failed"
    return ended


# `core`'s functions the calls of `mutants` cannot be written for.
uncalled: set[str] = set()


class Unrun(Exception):
    """A program that did not build, or did not end well."""


def ran_on(target: str, where: Path, e: dict[str, str], *flags: str, module: str = "Main") -> str:
    """What MODULE prints, built for TARGET."""
    runtime = {"native": "os"}.get(target, target)
    also = "" if target == "node" else f'target = "{target}"\n'
    (where / "geng.toml").write_text(MANIFEST.replace('runtime = "node"\n', f'runtime = "{runtime}"\n{also}'))
    out = where / f"on-{target}"
    try:
        made = subprocess.run([str(APP), "make", module, *flags, f"--output={out.name}"], cwd=where, env=e, capture_output=True, timeout=600)
        if made.returncode or not out.exists():
            how = f"its build for {target} is killed by signal {-made.returncode}" if made.returncode < 0 else f"does not build for {target}"
            raise Unrun(how, (made.stdout + made.stderr).decode("utf-8", "replace")[-6000:])
        ran = subprocess.run([*([str(NODE)] if target == "node" else []), str(out)], cwd=where, env=e, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise Unrun(f"hangs on {target}", "") from None
    if ran.returncode:
        raise Unrun(f"on {target}: it ends with {ran.returncode}", (ran.stdout + ran.stderr).decode("utf-8", "replace")[-6000:])
    return ran.stdout.decode("utf-8", "replace")


# A random program may double a text until it prints 180 MB, which takes the
# BEAM longer than `ran_on` waits: it is no hang, and is passed over.
MOST_PRINTED = 10_000_000

# The passes that may be left out, one at a time; `case` makes what a backend
# reads, and `specialize`, `mono`, `drop` and `tailcall` do too.
NODE_PASSES = ["specialize", "foldspec", "transient", "arraypop", "inlinematch", "float", "floatin", "mutual", "case", "tailcall", "inplace"]
NATIVE_PASSES = ["specialize", "foldspec", "transient", "arraypop", "mono", "inline", "float", "floatin", "mutual", "case", "tailcall", "inplace", "drop", "appends"]
OPTIONAL = {"foldspec", "transient", "arraypop", "inline", "inlinematch", "float", "floatin", "inplace", "appends"}


def programs(r: random.Random, tag: str, n: int, worker: int) -> str:
    """One whole program on every backend, and with passes left out: all of
    them print what node does with only the pass that makes a loop of a tail
    call, without which a long one ends the stack (docs/m4-self-host.md §SH106)."""
    text = fuzz_programs.Maker(r).program(6, 5)
    where = fresh(WORK / "programs" / f"w{worker}")
    (where / "src" / "Main.geng").write_text(text)

    def less(passes: list[str]) -> tuple[str, dict[str, str]]:
        gone = r.choice([p for p in passes if p in OPTIONAL])
        return gone, {"GENG_CORE_PASSES": ",".join(p for p in passes if p != gone)}

    node_gone, node_less = less(NODE_PASSES)
    native_gone, native_less = less(NATIVE_PASSES)
    ways = [
        ("node with loops alone", "node", {"GENG_CORE_PASSES": "tailcall"}, []),
        ("node", "node", {}, []),
        ("node with --optimize", "node", {}, ["--optimize"]),
        (f"node without {node_gone}", "node", node_less, []),
        ("the BEAM", "beam", {}, []),
        ("native under UBSan", "native", {"GENG_CFLAGS": SANITIZED}, []),
        ("native with its collector stressed", "native", {"GENG_CFLAGS": "-O1 -DGENG_GC_STRESS=1000"}, []),
        (f"native without {native_gone}", "native", {"GENG_CFLAGS": SANITIZED, **native_less}, []),
    ]
    want = None
    for name, target, more, flags in ways:
        try:
            said = ran_on(target, where, {**environment(f"home-programs{worker}"), "GENG_CORE_LINT": "1", **more}, *flags)
        except Unrun as e:
            failure("programs", f"{tag}-{n}", f"{name}: {e.args[0]}", f"{e.args[1]}\n\n{text}")
            return "failed"
        if want is None:
            want = said
            if len(want) > MOST_PRINTED:
                return "passed over"
        elif said != want:
            first = next((f"{a[:200]!r} with loops alone and {b[:200]!r}" for a, b in zip(want.split("\n"), said.split("\n")) if a != b), "one is longer")
            failure("programs", f"{tag}-{n}", f"{name}: {first}", text)
            return "failed"
    return "same"


# REWRITES


def tree(where: Path, at: str, home: str) -> dict:
    done = subprocess.run([str(APP), "generate", "ast", at], cwd=where, env=environment(home), capture_output=True, timeout=120)
    if done.returncode:
        raise Unrun("a module gives no tree", (done.stdout + done.stderr).decode("utf-8", "replace")[-3000:])
    return json.loads(done.stdout)


def rewrites(r: random.Random, tag: str, n: int, worker: int) -> str:
    """A program and the same one written another way: one answer, and one
    verdict (docs/m4-self-host.md §SH107)."""
    where, home = WORK / "rewrites" / f"w{worker}", f"home-rewrites{worker}"
    way, kind = r.choice(["again", "again", "apart", "order", "order", "wrapped"]), r.random()
    module, flags, more = "Main", [], {"GENG_CORE_LINT": "1"}
    if kind < 0.6:
        case, _ = r.choice(CORPUS)
        module, name = staged(where, case), case.name
    elif kind < 0.8:
        case, name = None, "a random program"
        (fresh(where) / "src" / "Main.geng").write_text(fuzz_programs.Maker(r).program(6, 5))
        way = r.choice([way, "split"])
    else:
        # proofs: what is refused is held, and nothing is run
        case, name = None, "a module of proofs"
        way = r.choice(["again", "apart", "order"])
        maker = fuzz_data.Maker(r, number, test, wrap)
        (fresh(where) / "src" / "Main.geng").write_text(maker.module(16))
    target = r.choice(["node", "node", "beam", "native", "native"])
    if target == "node" and r.random() < 0.5:
        flags = ["--optimize"]
    if target == "native":
        more["GENG_CFLAGS"] = r.choice([SANITIZED, "-O1 -DGENG_GC_STRESS=1000"])

    def answered() -> str:
        if name == "a module of proofs":
            done = subprocess.run([str(APP), "make", "Main"], cwd=where, env=environment(home), capture_output=True, timeout=300)
            said = (done.stdout + done.stderr).decode("utf-8", "replace")
            # each refusal by whose promise it is of, which no rewriting moves
            titles = re.findall(r"^-- ([A-Z][A-Z ]+[A-Z])", said, re.M)
            whose = re.findall(r"^(?:The lemma )?`(\w+)` (?:promises|states|requires)", said, re.M)
            return f"exit {done.returncode}\n" + "\n".join(sorted(titles) + sorted(whose))
        return ran_on(target, where, {**environment(home), **more}, *flags, module=module)

    sources = [p for p in sorted((where / "src").rglob("*.geng")) if "Harness" not in p.parts]
    old = {p: p.read_text() for p in sources}
    try:
        want = answered()
    except Unrun:
        return "passed over"  # not a program of this target's, or one that ends itself
    if case is None:
        # one name longer than another moves what follows it on the line, and a
        # `let` that starts there with it, so each is laid out on its own first
        done = subprocess.run([str(APP), "fmt", "src"], cwd=where, env=environment(home), capture_output=True, timeout=300)
        if done.returncode:
            failure("rewrites", f"{tag}-{n}", "geng fmt fails on a program that builds", f"{(done.stdout + done.stderr).decode('utf-8', 'replace')[-3000:]}\n\n{old[sources[0]]}")
            return "failed"
        laid = {p: p.read_text() for p in sources}
    else:
        laid = old
    changed = 0
    if way == "split":
        for module_, said in fuzz_programs.split(laid[sources[0]], r).items():
            p = where / "src" / (module_.replace(".", "/") + ".geng")
            p.parent.mkdir(exist_ok=True)
            p.write_text(said)
        sources, changed = sorted((where / "src").rglob("*.geng")), 1
    for p in sources if way != "split" else []:
        try:
            p.write_text(fuzz_rewrites.WAYS[way](fuzz_rewrites.Source(laid[p], tree(where, str(p.relative_to(where)), home)), r))
            changed += 1
        except (fuzz_rewrites.Unsuited, RecursionError):
            pass
    if not changed:
        return "passed over"
    on = " ".join([target, *flags])
    both = "\n\n".join(f"=== {p.relative_to(where)}, rewritten\n{p.read_text()}" + (f"\n=== as it was\n{old[p]}" if p in old else "") for p in sources)
    try:
        said = answered()
    except Unrun as e:
        # what was known of a value does not reach past its wrapping, and one
        # that is no longer written out has one type (`effect-restriction`)
        if way == "wrapped" and set(re.findall(r"^-- ([A-Z][A-Z ]+[A-Z])", e.args[1], re.M)) & (REFUSALS | {"ANNOTATION TOO GENERAL"}):
            return "refused"
        failure("rewrites", f"{tag}-{n}", f"{name}, `{way}`: {e.args[0]}, and as it was it did", f"{e.args[1]}\n\n{both}")
        return "failed"
    if said != want:
        first = next((f"{a[:200]!r} before and {b[:200]!r} after" for a, b in zip(want.split("\n"), said.split("\n")) if a != b), "one is longer")
        failure("rewrites", f"{tag}-{n}", f"{name}, `{way}`, on {on if kind < 0.8 else 'the checker'}: {first}", both)
        return "failed"
    return "same"


# The titles a refinement's refusal has.
REFUSALS = {"CANNOT SHOW A REFINEMENT", "CANNOT DECIDE A REFINEMENT", "ARITHMETIC MAY WRAP", "RECURSION MAY NOT END"}
UNCHECKED: dict[str, str] = {}
counts: collections.Counter = collections.Counter()
SANITIZED = "-O1 -fsanitize=undefined,float-cast-overflow -fno-sanitize-recover=all"
# How often each signature was called with arguments its requirements take.
met: collections.Counter = collections.Counter()
met_lock = threading.Lock()
CORPUS = corpus()
ONE_MODULE = [c for c in CORPUS if len(c[1]) == 1 and c[1][0].stat().st_size < 12000]
SEVERAL = [c for c in CORPUS if len(c[1]) >= 2]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-p", "--part", action="append", choices=PARTS)
    ap.add_argument("--seconds", type=float, default=300, help="how long each part looks (default 300)")
    ap.add_argument("--seed", type=int, default=int(datetime.date.today().strftime("%Y%m%d")))
    ap.add_argument("-j", "--jobs", type=int, default=4)
    ap.add_argument("--unchecked", action="store_true", help="build `sound`, `data`, `widths`, `predicates`, `elements` and `mutants` with the checker off, to see that it finds what is false")
    a = ap.parse_args()
    if a.unchecked:
        UNCHECKED["GENG_UNCHECKED_REFINEMENTS"] = "1"
    shutil.rmtree(FAILURES, ignore_errors=True)
    failed = 0
    print(f"fuzz: seed {a.seed}, {a.seconds:.0f} s a part", flush=True)
    for part in a.part or PARTS:
        make, end = globals()[part], time.time() + a.seconds
        counts.clear()
        for old in WORK.glob(f"home-{part}*"):
            shutil.rmtree(old, ignore_errors=True)

        def work(worker: int) -> collections.Counter:
            ended, n = collections.Counter(), worker
            while time.time() < end:
                # each program from its own number, so that one is made again alone
                ended[make(random.Random(f"{part} {a.seed} {n}"), str(a.seed), n, worker)] += 1  # noqa: B023
                n += a.jobs
            return ended

        with concurrent.futures.ThreadPoolExecutor(a.jobs) as ex:
            total = sum(ex.map(work, range(a.jobs)), collections.Counter())
        more = f"; {counts['proved']} functions proved, {counts['not proved']} not" if part in ("sound", "data", "widths", "predicates", "recursion", "elements") else ""
        if part == "promises" and met:
            never = sorted(name for name, times in met.items() if not times)
            more = f"; {len(met) // 3} signatures called {sum(met.values())} times" + (f", never within its requirements: {', '.join(never)}" if never else "")
        if part == "mutants":
            more = "; changes: " + ", ".join(f"{counts[k]} {k}" for k in ("proved", "refused", "not programs")) + "; calls: " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items()) if k not in ("proved", "refused", "not programs"))
        print(f"{part}: {sum(total.values())} programs: {', '.join(f'{v} {k}' for k, v in sorted(total.items()))}{more}", flush=True)
        failed += total["failed"]
    print(f"fuzz: seed {a.seed}, {'no failures' if not failed else f'{failed} failures'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
