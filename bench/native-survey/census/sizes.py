#!/usr/bin/env python3
"""The size of each primitive group's implementation on JavaScript and on the
BEAM, and of each scheduler (M3 survey, census 2 and 4).

Regions are found by their anchors in the source, not by line number, so a
rerun after an edit measures the edited file. `total` counts every line of the
region, `code` drops blank lines and comment lines (`--`/`//` in the Haskell
and the JavaScript it holds, `%` in Erlang).

    ./bench/native-survey/census/sizes.py
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
JS = REPO / "vendor/gren-lang/compiler/compiler/src/Generate/CoreJS/Prim.hs"
ERL_PRIM = REPO / "packages/beam-backend/runtime/geng_prim.erl"
ERL_RT = REPO / "packages/beam-backend/runtime/geng_rt.erl"
GENG_PRIM = REPO / "packages/beam-backend/src/Geng/Beam/Prim.geng"
KERNEL = REPO / "harness/spike/kernel"


def lines(path: Path) -> list[str]:
    return path.read_text().splitlines()


def find(ls: list[str], pattern: str, start: int = 0) -> int:
    rx = re.compile(pattern)
    for i in range(start, len(ls)):
        if rx.search(ls[i]):
            return i
    raise SystemExit(f"anchor {pattern!r} not found")


def count(ls: list[str], a: int, b: int, comment: str) -> tuple[int, int]:
    region = ls[a:b]
    code = [l for l in region if l.strip() and not re.match(rf"\s*({comment})", l)]
    return len(region), len(code)


def js_regions() -> dict[str, list[tuple[int, int]]]:
    ls = lines(JS)
    f = lambda p: find(ls, p)
    return {
        "IntOp": [(f(r"^-- INTEGERS"), f(r"^-- FLOATS"))],
        "FloatOp": [(f(r"^-- FLOATS"), f(r"^-- CONVERSIONS"))],
        "ConvOp": [(f(r"^-- CONVERSIONS"), f(r"^-- STRINGS")),
                   (f(r"^isFloatBits ::"), len(ls))],
        "StrOp": [(f(r"^-- STRINGS"), f(r"^-- BYTES"))],
        "BytesOp": [(f(r"^-- BYTES"), f(r"^-- ARRAYS"))],
        "ArrOp+TransientOp": [(f(r"^-- ARRAYS"), f(r"^task ::")),
                              (f(r"^isArray ::"), f(r"^-- PIECES"))],
        "TaskOp (task, taskHelpers)": [(f(r"^task ::"), f(r"^exportHelpers ::"))],
        "TaskOp (source, sourceHelpers)": [(f(r"^source ::"), f(r"^isArray ::"))],
    }


def erl_regions() -> dict[str, list[tuple[int, int]]]:
    ls = lines(ERL_PRIM)
    f = lambda p: find(ls, p)
    return {
        "IntOp": [(f(r"^%% -- IntOp -"), f(r"^%% -- FloatOp -"))],
        "FloatOp": [(f(r"^%% -- FloatOp -"), f(r"^%% -- ConvOp -"))],
        "ConvOp": [(f(r"^%% -- ConvOp -"), f(r"^%% -- StrOp -"))],
        "StrOp": [(f(r"^%% -- StrOp -"), f(r"^%% -- ArrOp -"))],
        "BytesOp": [(f(r"^%% -- BytesOp -"), f(r"^%% -- TransientOp -"))],
        "ArrOp+TransientOp": [(f(r"^%% -- ArrOp -"), f(r"^%% -- BytesOp -")),
                              (f(r"^%% -- TransientOp -"), f(r"^%% -- TaskOp -"))],
        "TaskOp (geng_prim)": [(f(r"^%% -- TaskOp -"), len(ls))],
    }


def main() -> None:
    js = lines(JS)
    erl = lines(ERL_PRIM)
    jr, er = js_regions(), erl_regions()
    print(f"{'group':34} {'JS total':>9} {'JS code':>8}   {'BEAM total':>10} {'BEAM code':>9}")
    for g in ["IntOp", "FloatOp", "ConvOp", "StrOp", "BytesOp", "ArrOp+TransientOp",
              "TaskOp (task, taskHelpers)", "TaskOp (source, sourceHelpers)", "TaskOp (geng_prim)"]:
        j = [count(js, a, b, "--|//") for a, b in jr.get(g, [])]
        e = [count(erl, a, b, "%") for a, b in er.get(g, [])]
        jt, jc = (sum(x[0] for x in j), sum(x[1] for x in j)) if j else ("-", "-")
        et, ec = (sum(x[0] for x in e), sum(x[1] for x in e)) if e else ("-", "-")
        print(f"{g:34} {jt:>9} {jc:>8}   {et:>10} {ec:>9}")

    ta = find(js, r"^taskHelpers ::")
    tb = find(js, r"^exportHelpers ::")
    sa = find(js, r"^sourceHelpers ::")
    sb = find(js, r"^isArray ::")
    print()
    for name, (a, b) in {"taskHelpers (JS text)": (ta, tb), "sourceHelpers (JS text)": (sa, sb)}.items():
        t, c = count(js, a, b, "--|//")
        print(f"{name:34} total {t:5}  code {c:5}")
    rt = lines(ERL_RT)
    t, c = count(rt, 0, len(rt), "%")
    print(f"{'geng_rt.erl (the BEAM scheduler)':34} total {t:5}  code {c:5}")
    gp = lines(GENG_PRIM)
    t, c = count(gp, 0, len(gp), "--")
    print(f"{'Geng/Beam/Prim.geng (emitter)':34} total {t:5}  code {c:5}")
    for f in sorted(KERNEL.iterdir()):
        ls = lines(f)
        t, c = count(ls, 0, len(ls), "//|/\\*|\\*")
        prims = sorted(set(re.findall(r"geng_prim_(\w+)\(", f.read_text())))
        print(f"{'spike ' + f.name:34} total {t:5}  code {c:5}  prims {len(prims)}: {' '.join(prims)}")


if __name__ == "__main__":
    main()
