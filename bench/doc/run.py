#!/usr/bin/env python3
"""`Geng.Front.Doc` held to the Haskell library the binary's reports use.

`docs/m4-self-host.md` §SH57, Dnene216. Random documents are made of the
combinators `Reporting/Doc.hs` uses (and `group`, `nest` and the line
breaks they are made of), written once as a Haskell program against
`ansi-wl-pprint` 1.1.1's compatibility module over `prettyprinter` 1.7.2,
the very packages the binary's build plan names, and once as a Geng program
against `Geng.Front.Doc`. Each prints every document four ways, and the two
outputs are compared document by document:

- `plain`: `displayS (renderPretty 1 w (plain d))`, which is `toString` at
  80 columns;
- `ansi`: `displayS (renderPretty 1 w d)`, the colors as `toAnsi` writes
  them;
- `json`: the text of `renderPretty 1 w d` without its styles, as the JSON
  writer's `toJsonHelp` reads it;
- `line`: the plain document at `maxBound / 2`, which is `toLine`.

A layout that fails (`SFail`) is printed as `<fail>` by both.

    bench/doc/run.py [--seed N] [--count N] [--native]
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-doc"
# The front's package, and the two it depends on, as `bench/front` has them.
PACKAGES = {
    "github.com/geng-language/front": REPO / "internal" / "front",
    "github.com/geng-language/solve": REPO / "internal" / "solve",
    "github.com/geng-language/core-wire": run.WIRE_PKG,
}
PLAN = REPO / "compiler" / "dist-newstyle" / "cache" / "plan.json"
STORE = Path.home() / ".local" / "state" / "cabal" / "store"
HASKELL_PACKAGES = ("base", "text", "prettyprinter", "prettyprinter-compat-ansi-wl-pprint")


def capped(cmd: list[str], memory: str = "8G") -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={memory}", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout.decode()}{done.stderr.decode()}")
    return done


# THE DOCUMENTS

WORDS = [
    "a", "is", "the", "value", "type", "`Int`", "cannot", "be", "found", "Maybe",
    "->", "{", "}", ",", "Hint:", "geng.toml", "dependencies", "é", "日本語",
    "┌─────┐", "│", "Donaudampfschifffahrtskapitänskajütenmülleimer",
    "averyveryverylongwordthatgoesonandonandonforsixtycharactersorso",
]
TEXTS = ["", " ", "x", "  spaced  ", "two words", "one\ntwo", "a\n\nb", "trailing \n", "\n", "end\n"]
COLORS = ["red", "cyan", "magenta", "green", "blue", "black", "yellow", "dullred", "dullcyan", "dullyellow", "dullwhite", "underline"]
LISTS = ["fillSep", "sep", "hsep", "vsep", "hcat", "vcat", "cat", "fillCat", "stack"]
WIDTHS = [1, 5, 10, 20, 30, 40, 60, 80, 80, 80]


class Gen:
    """A document as a tree: (kind, *arguments)."""

    def __init__(self, rng: random.Random):
        self.rng = rng

    def doc(self, depth: int):
        r = self.rng
        if depth <= 0 or r.random() < 0.25:
            return self.leaf()
        kind = r.choice(
            ["append", "append", "space", "list", "list", "list", "reflow", "align", "hang",
             "indent", "nest", "fill", "group", "color", "color"]
        )
        if kind in ("append", "space"):
            return (kind, self.doc(depth - 1), self.doc(depth - 1))
        if kind == "list":
            return ("list", r.choice(LISTS), [self.doc(depth - 1) for _ in range(r.randint(0, 6))])
        if kind == "reflow":
            return ("list", "fillSep", [("text", r.choice(WORDS)) for _ in range(r.randint(1, 30))])
        if kind in ("hang", "indent", "nest", "fill"):
            return (kind, r.randint(0, 12) if kind != "fill" else r.randint(0, 30), self.doc(depth - 1))
        if kind == "color":
            return ("color", r.choice(COLORS), self.doc(depth - 1))
        return (kind, self.doc(depth - 1))

    def leaf(self):
        r = self.rng
        x = r.random()
        if x < 0.55:
            return ("text", r.choice(WORDS))
        if x < 0.75:
            return ("text", r.choice(TEXTS))
        return (r.choice(["empty", "line", "lineBreak", "softline", "hardline"]),)


def haskell(d) -> str:
    kind = d[0]
    if kind == "text":
        return f"(P.text {json.dumps(d[1], ensure_ascii=False)})"
    if kind == "empty":
        return "P.empty"
    if kind in ("line", "softline", "hardline"):
        return f"P.{kind}"
    if kind == "lineBreak":
        return "P.linebreak"
    if kind == "append":
        return f"({haskell(d[1])} <> {haskell(d[2])})"
    if kind == "space":
        return f"({haskell(d[1])} P.<+> {haskell(d[2])})"
    if kind == "list":
        items = ", ".join(haskell(x) for x in d[2])
        if d[1] == "stack":
            return f"(P.vcat (List.intersperse (P.text \"\") [{items}]))"
        return f"(P.{d[1]} [{items}])"
    if kind in ("hang", "indent", "nest", "fill"):
        return f"(P.{kind} {d[1]} {haskell(d[2])})"
    if kind == "color":
        return f"(P.{d[1]} {haskell(d[2])})"
    return f"(P.{kind} {haskell(d[1])})"


def geng(d) -> str:
    kind = d[0]
    if kind == "text":
        return f"(D.text {json.dumps(d[1], ensure_ascii=False)})"
    if kind in ("empty", "line", "softline", "hardline", "lineBreak"):
        return f"D.{kind}"
    if kind == "append":
        return f"(D.append {geng(d[1])} {geng(d[2])})"
    if kind == "space":
        return f"(D.spaceAppend {geng(d[1])} {geng(d[2])})"
    if kind == "list":
        items = ", ".join(geng(x) for x in d[2])
        if d[1] == "stack":
            return f"(D.vcat (Array.intersperse (D.text \"\") [ {items} ]))"
        return f"(D.{d[1]} [ {items} ])"
    if kind in ("hang", "indent", "nest", "fill"):
        return f"(D.{kind} {d[1]} {geng(d[2])})"
    if kind == "color":
        return f"(D.{d[1]} {geng(d[2])})"
    return f"(D.{kind} {geng(d[1])})"


def documents(seed: int, count: int) -> list[tuple[int, object]]:
    rng = random.Random(seed)
    gen = Gen(rng)
    return [(rng.choice(WIDTHS), gen.doc(rng.randint(1, 7))) for _ in range(count)]


# THE TWO PROGRAMS

HASKELL_MAIN = """\
import Control.Exception (SomeException, evaluate, try)
import Data.List qualified as List
import Data.Text qualified as Text
import Docs (docs)
import Prettyprinter qualified as PP
import System.IO
import Text.PrettyPrint.ANSI.Leijen qualified as P

render :: Int -> P.Doc -> String
render w d = P.displayS (P.renderPretty 1 w d) ""

jsonText :: P.SimpleDoc -> String
jsonText sds =
  case sds of
    PP.SFail -> error "SFail"
    PP.SEmpty -> ""
    PP.SChar c rest -> c : jsonText rest
    PP.SText _ t rest -> Text.unpack t ++ jsonText rest
    PP.SLine i rest -> '\\n' : replicate i ' ' ++ jsonText rest
    PP.SAnnPush _ rest -> jsonText rest
    PP.SAnnPop rest -> jsonText rest

guarded :: String -> IO String
guarded s = do
  r <- try (evaluate (length s)) :: IO (Either SomeException Int)
  pure (either (const "<fail>") (const s) r)

main :: IO ()
main = do
  hSetEncoding stdout utf8
  mapM_ one (zip [0 :: Int ..] docs)
  where
    one (i, (w, d)) = do
      plain <- guarded (render w (P.plain d))
      ansi <- guarded (render w d)
      json <- guarded (jsonText (P.renderPretty 1 w d))
      line <- guarded (render (div maxBound 2) (P.plain d))
      mapM_
        (\\(name, s) -> putStr ("=== " ++ show i ++ " " ++ name ++ "\\n" ++ s ++ "\\n"))
        [("plain", plain), ("ansi", ansi), ("json", json), ("line", line)]
"""

GENG_MAIN = """\
module Main exposing (main)

import Console
import Docs
import Geng.Front.Doc as D
import Task exposing (Task)


main : Task Never {}
main =
    Docs.docs
        |> Array.indexedMap one
        |> String.join ""
        |> Console.write


one : Int -> { width : Int, doc : D.Doc } -> String
one i { width, doc } =
    [ { name = "plain", text = guarded D.renderText (D.layout width (D.plain doc)) }
    , { name = "ansi", text = guarded D.renderAnsi (D.layout width doc) }
    , { name = "json", text = guarded D.renderText (D.layout width doc) }
    , { name = "line", text = guarded D.renderText (D.layout D.unboundedWidth (D.plain doc)) }
    ]
        |> Array.map (\\r -> "=== " ++ String.fromInt i ++ " " ++ r.name ++ "\\n" ++ r.text ++ "\\n")
        |> String.join ""


guarded : (Array D.Token -> String) -> Array D.Token -> String
guarded render tokens =
    if Array.member D.TFail tokens then
        "<fail>"

    else
        render tokens
"""


def write_programs(docs: list[tuple[int, object]]) -> None:
    hs = WORK / "hs"
    shutil.rmtree(hs, ignore_errors=True)
    hs.mkdir(parents=True)
    body = ",\n  ".join(f"({w}, {haskell(d)})" for w, d in docs)
    (hs / "Docs.hs").write_text(
        "{-# LANGUAGE OverloadedStrings #-}\nmodule Docs (docs) where\n\n"
        "import Data.List qualified as List\nimport Text.PrettyPrint.ANSI.Leijen qualified as P\n\n"
        f"docs :: [(Int, P.Doc)]\ndocs =\n  [ {body}\n  ]\n"
    )
    (hs / "Main.hs").write_text(HASKELL_MAIN)

    gg = WORK / "geng"
    shutil.rmtree(gg, ignore_errors=True)
    (gg / "src").mkdir(parents=True)
    values = "\n\n\n".join(f"doc{i} : D.Doc\ndoc{i} =\n    {geng(d)}" for i, (_, d) in enumerate(docs))
    entries = "\n    , ".join(f"{{ width = {w}, doc = doc{i} }}" for i, (w, _) in enumerate(docs))
    (gg / "src" / "Docs.geng").write_text(
        "module Docs exposing (docs)\n\nimport Geng.Front.Doc as D\n\n\n"
        f"docs : Array {{ width : Int, doc : D.Doc }}\ndocs =\n    [ {entries}\n    ]\n\n\n{values}\n"
    )
    (gg / "src" / "Main.geng").write_text(GENG_MAIN)


def plan_ids() -> list[str]:
    plan = json.loads(PLAN.read_text())
    ids = {}
    for unit in plan["install-plan"]:
        if unit.get("pkg-name") in HASKELL_PACKAGES:
            ids[unit["pkg-name"]] = unit["id"]
    missing = [p for p in HASKELL_PACKAGES if p not in ids]
    if missing:
        sys.exit(f"!! the build plan {PLAN} names no {', '.join(missing)}")
    return [ids[p] for p in HASKELL_PACKAGES]


def build_haskell() -> Path:
    hs = WORK / "hs"
    dbs = sorted(STORE.glob("ghc-*/package.db"))
    if not dbs:
        sys.exit(f"!! no package database under {STORE}")
    flags = ["-package-db", str(dbs[-1]), "-hide-all-packages"]
    for unit in plan_ids():
        flags += ["-package-id", unit]
    sh(
        ["devbox", "run", "--", "ghc", "-O0", "-XImportQualifiedPost", *flags, "-i" + str(hs), "-outputdir", str(hs / "o"), "-o", str(hs / "docs"), str(hs / "Main.hs")],
        REPO / "compiler",
    )
    return hs / "docs"


def build_geng(native: bool) -> Path:
    gg = WORK / "geng"
    for var in ("GENG_HOME",):
        os.environ.pop(var, None)
    if native:
        target = run.TARGETS["geng-c"]
        target.write_manifest(gg, PACKAGES)
        env = {**target.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": ""}
        env.pop("GENG_MONO_STRICT", None)
    else:
        target = run.TARGETS["geng-hs"]
        target.write_manifest(gg, PACKAGES)
        env = target.env()
    sh(target.gren() + ["make", "Main", "--output=docs"], gg, env)
    return gg / "docs"


def blocks(text: str) -> dict[str, str]:
    """Each rendering by `<document> <kind>`: every one is printed as
    `=== <document> <kind>\\n<text>\\n`, so the text ends where the next
    header starts, and the last at the final newline."""
    out: dict[str, str] = {}
    for piece in text.removeprefix("=== ").removesuffix("\n").split("\n=== "):
        head, _, body = piece.partition("\n")
        out[head] = body
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--native", action="store_true", help="the Geng program built natively, under clang")
    args = parser.parse_args()

    docs = documents(args.seed, args.count)
    write_programs(docs)
    haskell_bin = build_haskell()
    geng_bin = build_geng(args.native)
    want = sh([str(haskell_bin)], WORK).stdout.decode()
    if args.native:
        got = sh(["sh", "-c", f'ulimit -s 1048576 && exec "{geng_bin}"'], WORK).stdout.decode()
    else:
        got = sh([str(run.devbox_bin() / "node"), "--stack-size=60000", str(geng_bin)], WORK).stdout.decode()
    (WORK / "haskell.out").write_text(want)
    (WORK / "geng.out").write_text(got)

    w, g = blocks(want), blocks(got)
    differ = sorted({int(k.split()[0]) for k in w if w.get(k) != g.get(k)})
    kinds: dict[str, int] = {}
    for k in w:
        if w.get(k) != g.get(k):
            kind = k.split()[1]
            kinds[kind] = kinds.get(kind, 0) + 1
    fails = sum(1 for k in w if k.endswith(" plain") and w[k] == "<fail>")
    print(f"{len(docs)} documents (seed {args.seed}), {len(docs) - len(differ)} the same in all four renderings; {fails} fail to lay out in both")
    for kind, n in sorted(kinds.items()):
        print(f"  {kind}: {n} differ")
    for i in differ[:5]:
        print(f"--- document {i}: width {docs[i][0]}\n{haskell(docs[i][1])}")
        for kind in ("plain", "ansi", "json", "line"):
            k = f"{i} {kind}"
            if w.get(k) != g.get(k):
                print(f"  {kind}: haskell {w.get(k)!r}\n  {' ' * len(kind)}  geng    {g.get(k)!r}")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
