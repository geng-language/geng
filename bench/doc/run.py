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
HASKELL_PACKAGES = ("base", "text", "prettyprinter", "prettyprinter-compat-ansi-wl-pprint", "edit-distance")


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


# THE STRINGS
#
# What the reports' suggestions and paragraphs are made with
# (`Geng.Front.Report.Suggest` and `Geng.Front.Report.Doc`): the distance
# between two names, against `edit-distance` 0.2.2.1's
# `restrictedDamerauLevenshteinDistance`; Haskell's `words`, on strings with
# every kind of space, among them those GHC's `isSpace` and Unicode's
# White_Space disagree on; and GHC's `toLower` on every codepoint.

NAME_CHARS = list("abcdeABCDE_019") + ["é", "Σ", "σ", "İ", "ß", "ǅ", "日"]
SPACES = [" ", "\t", "\n", "\r", "\x0b", "\x0c", "\xa0", "\x85", "\u1680", "\u2000", "\u200a", "\u200b", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000", "\ufeff"]


def strings(seed: int, count: int) -> tuple[list[tuple[str, str]], list[str]]:
    rng = random.Random(seed * 7919 + 1)

    def name() -> str:
        return "".join(rng.choice(NAME_CHARS) for _ in range(rng.randint(0, 9)))

    pairs = []
    for _ in range(count):
        a = name()
        r = rng.random()
        if r < 0.3:
            b = name()
        else:
            # a near miss: a few edits, swaps among them
            b = list(a)
            for _ in range(rng.randint(1, 3)):
                op = rng.randrange(4)
                i = rng.randint(0, max(0, len(b) - 1))
                if op == 0 and b:
                    del b[i]
                elif op == 1:
                    b.insert(i, rng.choice(NAME_CHARS))
                elif op == 2 and b:
                    b[i] = rng.choice(NAME_CHARS)
                elif len(b) > 1:
                    j = min(i + 1, len(b) - 1)
                    b[i], b[j] = b[j], b[i]
            b = "".join(b)
        pairs.append((a, b))
    texts = ["".join(rng.choice(SPACES) if rng.random() < 0.3 else rng.choice(NAME_CHARS) for _ in range(rng.randint(0, 20))) for _ in range(count)]
    return pairs, texts


def haskell_string(text: str) -> str:
    out = []
    for c in text:
        if c in "\\\"" or not (0x20 <= ord(c) < 0x7F):
            out.append(f"\\x{ord(c):x}\\&")
        else:
            out.append(c)
    return '"' + "".join(out) + '"'


def geng_string(text: str) -> str:
    out = []
    for c in text:
        if c in "\\\"" or not (0x20 <= ord(c) < 0x7F):
            out.append(f"\\u{{{ord(c):04X}}}")
        else:
            out.append(c)
    return '"' + "".join(out) + '"'


# THE TWO PROGRAMS

HASKELL_MAIN = """\
import Control.Exception (SomeException, evaluate, try)
import Data.Char (GeneralCategory (NotAssigned), chr, generalCategory, ord, toLower)
import Data.List qualified as List
import Data.Text qualified as Text
import Docs (docs)
import Prettyprinter qualified as PP
import Strings (pairs, texts)
import System.IO
import Text.EditDistance (defaultEditCosts, restrictedDamerauLevenshteinDistance)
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
  mapM_ (\\(i, (a, b)) -> putStr ("=== d" ++ show i ++ "\\n" ++ show (restrictedDamerauLevenshteinDistance defaultEditCosts a b) ++ "\\n")) (zip [0 :: Int ..] pairs)
  mapM_ (\\(i, t) -> putStr ("=== w" ++ show i ++ "\\n" ++ List.intercalate "|" (words t) ++ "\\n")) (zip [0 :: Int ..] texts)
  putStr ("=== lower\\n" ++ concat [show (ord c) ++ " " ++ show (ord (toLower c)) ++ "\\n" | c <- map chr ([0 .. 0xD7FF] ++ [0xE000 .. 0x10FFFF]), toLower c /= c])
  putStr ("\\n=== unassigned\\n" ++ concat [show (ord c) ++ "\\n" | c <- map chr [0 .. 0x10FFFF], generalCategory c == NotAssigned])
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
import Geng.Front.Report.Doc as RD
import Geng.Front.Report.Suggest as Suggest
import Strings
import Task exposing (Task)


main : Task Never {}
main =
    [ Docs.docs |> Array.indexedMap one |> String.join ""
    , Strings.pairs
        |> Array.indexedMap (\\i p -> "=== d" ++ String.fromInt i ++ "\\n" ++ String.fromInt (Suggest.distance p.a p.b) ++ "\\n")
        |> String.join ""
    , Strings.texts
        |> Array.indexedMap (\\i t -> "=== w" ++ String.fromInt i ++ "\\n" ++ String.join "|" (RD.words t) ++ "\\n")
        |> String.join ""
    , "=== lower\\n" ++ lowered
    ]
        |> String.join ""
        |> Console.write


lowered : String
lowered =
    Array.range 0 0x0010FFFF
        |> Array.mapAndKeepJust
            (\\code ->
                Char.fromCode code
                    |> Maybe.andThen
                        (\\c ->
                            when String.popFirst (Suggest.toLower (String.fromChar c)) is
                                Just { first } ->
                                    if first /= c then
                                        Just (String.fromInt code ++ " " ++ String.fromInt (Char.toCode first) ++ "\\n")

                                    else
                                        Nothing

                                Nothing ->
                                    Nothing
                        )
            )
        |> String.join ""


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


def write_programs(docs: list[tuple[int, object]], pairs: list[tuple[str, str]], texts: list[str]) -> None:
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
    hp = ",\n  ".join(f"({haskell_string(a)}, {haskell_string(b)})" for a, b in pairs) or ""
    ht = ",\n  ".join(haskell_string(t) for t in texts)
    (hs / "Strings.hs").write_text(
        f"module Strings (pairs, texts) where\n\npairs :: [(String, String)]\npairs =\n  [ {hp}\n  ]\n\ntexts :: [String]\ntexts =\n  [ {ht}\n  ]\n"
    )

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
    gp = "\n    , ".join(f"{{ a = {geng_string(a)}, b = {geng_string(b)} }}" for a, b in pairs)
    gt = "\n    , ".join(geng_string(t) for t in texts)
    (gg / "src" / "Strings.geng").write_text(
        "module Strings exposing (pairs, texts)\n\n\n"
        f"pairs : Array {{ a : String, b : String }}\npairs =\n    [ {gp}\n    ]\n\n\ntexts : Array String\ntexts =\n    [ {gt}\n    ]\n"
    )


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
    pairs, texts = strings(args.seed, args.count)
    write_programs(docs, pairs, texts)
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
    strings_failed = report_strings(w, g, pairs, texts)
    w = {k: v for k, v in w.items() if k[0].isdigit()}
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
    return 1 if differ or strings_failed else 0


def report_strings(w: dict[str, str], g: dict[str, str], pairs: list[tuple[str, str]], texts: list[str]) -> bool:
    """The distances, the words and the lowercase mapping: how many of each
    are the Haskell's, and the first few that are not."""
    failed = False
    for prefix, what, inputs in (("d", "distances", pairs), ("w", "splits into words", texts)):
        bad = [i for i in range(len(inputs)) if w.get(f"{prefix}{i}") != g.get(f"{prefix}{i}")]
        print(f"{len(inputs) - len(bad)} of {len(inputs)} {what} the same")
        for i in bad[:5]:
            print(f"  {inputs[i]!r}: haskell {w.get(f'{prefix}{i}')!r}, geng {g.get(f'{prefix}{i}')!r}")
        failed = failed or bool(bad)
    want = set(w.get("lower", "").split("\n")) - {""}
    got = set(g.get("lower", "").split("\n")) - {""}
    # A codepoint GHC's Unicode has not assigned, which `core`'s does, is
    # the two versions' difference, not the mapping's.
    unassigned = {int(x) for x in w.get("unassigned", "").split()}
    newer = {line for line in got - want if int(line.split()[0]) in unassigned}
    print(f"lowercase: {len(want)} codepoints GHC lowers, {len(got)} the front does; {len(want - got)} only GHC, "
          f"{len(got - want)} only the front, {len(newer)} of them unassigned in GHC's Unicode")
    wrong = sorted((want ^ got) - newer, key=lambda l: int(l.split()[0]))
    for line in wrong[:10]:
        code, lower = (int(x) for x in line.split())
        print(f"  U+{code:04X} -> U+{lower:04X}: {'GHC' if line in want else 'the front'} only")
    return failed or bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
