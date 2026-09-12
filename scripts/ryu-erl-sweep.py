#!/usr/bin/env python3
"""Run Erlang's `float_to_list(F, [short])` against Geng's digits and JavaScript's.

    ./scripts/ryu-erl-sweep.py                 # the corpus rows, then the sweep
    ./scripts/ryu-erl-sweep.py --no-sweep      # the corpus rows only
    ./scripts/ryu-erl-sweep.py --limit 100000

`docs/m1b-ryu.md` §Y15, and `docs/open-items.md`'s Erlang item. `representation.md`
R5 asserts that JavaScript and Erlang produce the same *digits* and disagree only
on how they lay them out. §Y2 measured the JavaScript half; this measures the
Erlang half, which had never been run -- the survey said there was no `erl` in
the checkout, and there is: `devbox.json` has pinned `erlang 27` since the BEAM
benchmark, so `escript` is in the devbox profile beside `node` and `gren`.

Three renderers, one set of values:

  - Geng's `String.fromFloat`, called out of the compiled `core` the way
    `scripts/ryu-f32-sweep.py` calls it, so this measures the shipped Ryu;
  - JavaScript's `Number.prototype.toString`, which §Y2 and §Y12.4 measured and
    which is here so that this run re-states their result rather than trusting it;
  - Erlang's `float_to_binary(F, [short])`.

**Digits and layout are counted separately**, because that is the distinction
R5 rests on: every rendering is reduced to `(sign, significant digits, exponent
of the first digit)` by one function *here*, so all three are stripped by the
same code, and the leftover -- which form each renderer chose -- is counted on
its own.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import struct
import subprocess
import sys
from decimal import Decimal, InvalidOperation, getcontext
from pathlib import Path

getcontext().prec = 80

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / ".harness-work" / "ryu-erl-sweep"

# The probe. `render` is what the shard calls; `results` is there because the
# harness's runner is what compiles, and because a binding nothing reaches is a
# binding the linker is entitled to drop.
CASE = """module Case exposing (results, render)


render : Float -> String
render f =
    String.fromFloat f


results : Array { name : String, value : String }
results =
    [ { name = "render", value = render 1.0 }
    ]
"""


# ---------------------------------------------------------------- normalising

NUM = re.compile(r"^(-?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$")


def digits(s: str):
    """`(sign, significant digits, exponent of the first digit)`, or `None`.

    The layout is thrown away and the digits are kept: `1.0e-6`, `0.000001` and
    `1e-6` all reduce to `("", "1", -6)`. This is the only place the three
    renderings are made comparable, which is the point -- one function, so a
    disagreement cannot be an artefact of three different parsers.
    """
    m = NUM.match(s)
    if m is None:
        return None
    sign, ip, fp, ex = m.group(1), m.group(2), m.group(3) or "", m.group(4)
    ds = ip + fp
    exp = len(ip) - 1 + (int(ex) if ex else 0)
    lead = ds.lstrip("0")
    if lead == "":
        return (sign, "0", 0)
    exp -= len(ds) - len(lead)
    return (sign, lead.rstrip("0") or "0", exp)


def form(s: str) -> str:
    return "sci" if ("e" in s or "E" in s) else "fixed"


def is_tie(value: float, a: str, b: str) -> bool:
    """Whether `a` and `b` are both shortest round trips of `value`, equidistant.

    An exact tie is the shape §Y15 found the port getting wrong: the double sits
    exactly halfway between two decimals of the same length, both read back, and
    which one is "the" answer is a convention -- round half to even, which is
    ECMAScript's rule, Erlang's and Ryu's alike. A difference that is *not* a tie
    is a different and worse thing, so the two are counted apart.
    """
    try:
        da, db, dv = Decimal(a), Decimal(b), Decimal(value)
    except InvalidOperation:
        return False
    return float(a) == value and float(b) == value and abs(da - dv) == abs(db - dv)


# ------------------------------------------------------------------- vectors

MANTISSAS = ["1", "1.2345678901234567", "3.14159265358979", "6.02214076", "9.999999999999999"]
XORSHIFT_N = 3_000_000
BAND = 200_000
SEED = 0x9E3779B97F4A7C15


def xorshift(seed: int, count: int):
    mask = (1 << 64) - 1
    x = seed
    for _ in range(count):
        x ^= x >> 12
        x ^= (x << 25) & mask
        x ^= x >> 27
        yield (x * 2685821657736338717) & mask


def vectors(limit: int | None) -> list[float]:
    """§Y12.4's families, which is what "the same vectors" means here.

    Three million from a 64-bit xorshift, every decade from 10^-330 to 10^310 at
    five mantissas, and 200,000 bit patterns at each end of the range -- the
    subnormals at the bottom and, at the top, where the shortening loop runs out
    of room. §Y12.4 ran 3,401,688 values, which is these families with the
    patterns that are not finite non-zero doubles dropped.

    The xorshift's stream is this file's, not §Y12.4's, which was not kept; the
    families are §Y12.4's exactly. What a random 64-bit pattern samples is the
    exponent range uniformly, so most of these are enormous or minuscule, and the
    decades and the bands are what puts values a person would write in the set.
    """
    out: list[float] = []

    def keep(f: float) -> None:
        if f == f and f not in (float("inf"), float("-inf")) and f != 0.0:
            out.append(f)

    for bits in xorshift(SEED, XORSHIFT_N):
        keep(struct.unpack(">d", struct.pack(">Q", bits))[0])
    for e in range(-330, 311):
        for m in MANTISSAS:
            keep(float(f"{m}e{e}"))
    for bits in range(1, BAND + 1):
        keep(struct.unpack(">d", struct.pack(">Q", bits))[0])
    top = 0x7FF0000000000000
    for bits in range(top - BAND, top):
        keep(struct.unpack(">d", struct.pack(">Q", bits))[0])

    return out[:limit] if limit else out


# --------------------------------------------------------------------- build

def harness():
    spec = importlib.util.spec_from_file_location("harness_run", REPO / "harness" / "run.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["harness_run"] = module
    spec.loader.exec_module(module)
    return module


def build(run) -> Path:
    """Compile the probe with the fork and export `render` out of it."""
    target = run.GengHaskell()
    why = target.available()
    if why:
        sys.exit(why)

    if WORK.exists():
        shutil.rmtree(WORK)
    (WORK / "src" / "Harness").mkdir(parents=True)
    (WORK / "gren.json").write_text(json.dumps(target.shell(), indent=4) + "\n")
    (WORK / "src" / "Case.gren").write_text(CASE)
    (WORK / "src" / "Harness" / "Runner.gren").write_text(run.JS_RUNNER)

    env = target.env()
    env["GENG_DEP_ERRORS"] = "1"
    proc = subprocess.run(
        target.compile_cmd("Harness.Runner", "app"),
        cwd=WORK,
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        sys.exit(proc.stdout + proc.stderr)

    app = (WORK / "app").read_text()
    start = app.index("_Platform_export({")
    tail = "this.Gren.Harness.Runner.init({});\n"
    end = app.index(tail) + len(tail)
    export = "scope.render = $author$project$Case$render;"
    lib = WORK / "lib.js"
    lib.write_text(app[:start] + export + "}(this.module ? this.module.exports : this));\n" + app[end:])
    return lib


def erlang(run, values: list[float]) -> list[str]:
    """`float_to_binary(F, [short])` at each value, in order."""
    WORK.mkdir(parents=True, exist_ok=True)
    src = WORK / "erl-in.bin"
    dst = WORK / "erl-out.txt"
    with src.open("wb") as fh:
        for i in range(0, len(values), 65536):
            chunk = values[i : i + 65536]
            fh.write(struct.pack(f">{len(chunk)}d", *chunk))
    escript = run.devbox_bin() / "escript"
    if not escript.exists():
        sys.exit(f"no escript in the devbox profile at {escript} (run `devbox install`)")
    proc = subprocess.run(
        [str(escript), str(HERE / "ryu-erl-sweep.erl"), str(src), str(dst)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        sys.exit(proc.stdout + proc.stderr)
    return dst.read_text().splitlines()


# -------------------------------------------------------------------- corpus

CORPUS_ROW = re.compile(r"^(.*?) = (.*)$")


def corpus_values(case: str) -> list[tuple[str, str]]:
    rows = []
    for line in (REPO / "corpus" / "accept" / case / "expected.txt").read_text().splitlines():
        m = CORPUS_ROW.match(line)
        if m:
            rows.append((m.group(1), m.group(2)))
    return rows


NONFINITE = {"nan", "infinity", "-infinity", "NaN", "Infinity", "-Infinity"}


def corpus(run) -> int:
    """The vectors `docs/open-items.md` names: the two `inspect` cases' rows."""
    rows = [r for r in corpus_values("inspect-floats") if not r[0].startswith("fromFloat ")]
    finite = [(n, v) for n, v in rows if v not in NONFINITE]
    values = [float(v) for _, v in finite]
    rendered = erlang(run, values)

    print("corpus/accept/inspect-floats -- the rows Erlang can hold\n")
    print(f"  {'row':<22} {'geng / R5':<26} {'erlang':<26} digits  layout")
    same_digits = same_layout = 0
    for (name, geng), erl in zip(finite, rendered):
        d = "same" if digits(geng) == digits(erl) else "DIFFER"
        lay = "same" if geng == erl else "differ"
        same_digits += d == "same"
        same_layout += lay == "same"
        print(f"  {name:<22} {geng:<26} {erl:<26} {d:<7} {lay}")
    print()
    print(f"  {same_digits}/{len(finite)} rows agree on digits, "
          f"{same_layout}/{len(finite)} on layout")

    missing = [(n, v) for n, v in rows if v in NONFINITE]
    print(f"\n  {len(missing)} rows have no BEAM float at all: "
          + ", ".join(f"{n} = {v}" for n, v in missing))

    return 0 if same_digits == len(finite) else 1


def corpus_f32(run) -> None:
    """What Erlang does with a single, which is not what R5 asks for.

    The BEAM has no single-precision float: `<<F:32/float>>` is a *storage*
    format, and a single read back out of one is a double whose shortest digits
    are the double's. So Erlang cannot be an oracle for R5's `Float32` row, and
    this prints the gap rather than asserting it.
    """
    rows = [
        (n, v)
        for n, v in corpus_values("inspect-float32")
        if v.endswith("f32") and v[:-3] not in NONFINITE
    ]
    if not rows:
        return
    widened = []
    for _, v in rows:
        f = float(v[:-3])
        widened.append(struct.unpack(">f", struct.pack(">f", f))[0])
    rendered = erlang(run, widened)
    print("\ncorpus/accept/inspect-float32 -- a single widened to a BEAM float\n")
    print(f"  {'row':<22} {'geng / R5':<26} erlang (of the widened double)")
    agree = 0
    for (name, geng), erl in zip(rows, rendered):
        agree += digits(geng[:-3]) == digits(erl)
        print(f"  {name:<22} {geng:<26} {erl}")
    print(f"\n  {agree}/{len(rows)} agree on digits")


# --------------------------------------------------------------------- sweep

def sweep(run, limit: int | None) -> int:
    values = vectors(limit)
    print(f"\nsweep -- §Y12.4's families\n\n  values      {len(values):,}")

    lib = build(run)
    node = str(run.devbox_bin() / "node")
    src = WORK / "js-in.bin"
    with src.open("wb") as fh:
        for i in range(0, len(values), 65536):
            chunk = values[i : i + 65536]
            fh.write(struct.pack(f">{len(chunk)}d", *chunk))
    dst = WORK / "js-out.txt"
    proc = subprocess.run([node, str(HERE / "ryu-erl-sweep.js"), str(lib), str(src), str(dst)])
    if proc.returncode != 0:
        sys.exit(f"the node shard exited {proc.returncode}")

    erl = erlang(run, values)

    counts = dict(geng_erl=0, js_erl=0, geng_js=0, layout=0, unparsed=0,
                  longer=0, shorter=0, ties=0)
    examples: dict[str, list[str]] = {k: [] for k in ("geng_erl", "js_erl", "geng_js", "unparsed")}
    layout_by_exp: dict[int, int] = {}
    layout_example: dict[int, str] = {}

    with dst.open() as fh:
        for i, (line, e) in enumerate(zip(fh, erl)):
            g, j = line.rstrip("\n").split("\t")
            dg, dj, de = digits(g), digits(j), digits(e)
            if dg is None or dj is None or de is None:
                counts["unparsed"] += 1
                if len(examples["unparsed"]) < 12:
                    examples["unparsed"].append(f"{values[i]!r}: geng={g} js={j} erl={e}")
                continue
            if dg != de:
                counts["geng_erl"] += 1
                if len(de[1]) > len(dg[1]):
                    counts["longer"] += 1
                elif len(de[1]) < len(dg[1]):
                    counts["shorter"] += 1
                if is_tie(values[i], g, e):
                    counts["ties"] += 1
                if len(examples["geng_erl"]) < 12:
                    examples["geng_erl"].append(f"{values[i]!r}: geng={g} erl={e}")
            if dj != de:
                counts["js_erl"] += 1
                if len(examples["js_erl"]) < 12:
                    examples["js_erl"].append(f"{values[i]!r}: js={j} erl={e}")
            if dg != dj:
                counts["geng_js"] += 1
                if len(examples["geng_js"]) < 12:
                    examples["geng_js"].append(f"{values[i]!r}: geng={g} js={j}")
            if form(g) != form(e):
                counts["layout"] += 1
                layout_by_exp[de[2]] = layout_by_exp.get(de[2], 0) + 1
                layout_example.setdefault(de[2], f"{g} / {e}")

    print(f"  digits      geng vs erlang  {counts['geng_erl']:,} differ")
    print(f"              js   vs erlang  {counts['js_erl']:,} differ")
    print(f"              geng vs js      {counts['geng_js']:,} differ")
    if counts["geng_erl"]:
        print(f"              of those, erlang is longer {counts['longer']:,}, "
              f"shorter {counts['shorter']:,}, an exact tie {counts['ties']:,}")
    print(f"  unparsed    {counts['unparsed']:,}")
    print(f"  layout      {counts['layout']:,} differ "
          f"({100 * counts['layout'] / max(len(values), 1):.1f}%)")
    if layout_by_exp:
        lo, hi = min(layout_by_exp), max(layout_by_exp)
        print(f"              at first-digit exponents {lo} to {hi}; by decade:")
        for k in sorted(layout_by_exp):
            print(f"                {k:>4}  {layout_by_exp[k]:>7,}  {layout_example[k]}")
    for kind, es in examples.items():
        for line in es:
            print(f"  {kind}: {line}")

    return 1 if (counts["geng_erl"] or counts["unparsed"]) else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no-sweep", action="store_true")
    args = ap.parse_args()

    run = harness()
    bad = corpus(run)
    corpus_f32(run)
    if not args.no_sweep:
        bad |= sweep(run, args.limit)
    return bad


if __name__ == "__main__":
    sys.exit(main())
