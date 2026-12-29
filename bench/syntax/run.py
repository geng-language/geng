#!/usr/bin/env python3
"""Hold `Geng.Front.Report.Syntax` to the Haskell's `Reporting.Error.Syntax`
on every constructor of every syntax error (docs/m4-self-host.md §SH59).

    bench/syntax/run.py [--seed N] [--each K] [--native]

The corpus's reject cases reach most of the reports, and `bench/build`
holds those to the binary's text. This bench reaches every one. It makes
errors at random, each constructor of the 37 types at least K times
inside a random path down from `Error`, and gives each a random source,
some of whose lines start with what `Code.whatIsNext` tells apart. The
same values are written as Haskell, against the compiler's own library,
and as Geng, against the front. Each program prints every report's
title, region, plain text and colored text, and the two outputs are
compared report by report."""
import argparse
import re
import shutil
import subprocess
import importlib.util
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "bench" / "doc"))
spec = importlib.util.spec_from_file_location("benchdoc", REPO / "bench" / "doc" / "run.py")
benchdoc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchdoc)
spec = importlib.util.spec_from_file_location("reports", REPO / "scripts" / "front-reports.py")
reports = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reports)
FAMILY = reports.FAMILIES["syntax"]

# A field's Haskell type, as this bench makes values of it.
FIELD = {
    "Row": "Word16", "Col": "Word16", "Word16": "Word16", "Int": "Int", "Integer": "Integer",
    "Name.Name": "String", "ModuleName.Raw": "String", "[Char.Char]": "String",
    "(A.Located ModuleName.Raw)": "Located", "GN.Suffix": "E.Suffix",
}


class Ctor:
    """An error's constructor: its Geng name and type, and its fields'
    types, Geng names and Haskell types."""

    def __init__(self, geng, type_, types, names, haskell):
        self.geng, self.type, self.types, self.names, self.haskell = geng, type_, types, names, haskell


def error_types():
    geng = reports.geng_ctors(FAMILY.geng_errors)
    data = []
    for path, a, b in FAMILY.error_sources:
        data += reports.haskell_data(path, a, b)
    types = {d[2]: "E." + FAMILY.renames.get(d[2], d[2]) for d in data}
    out = {}
    for d in data:
        for ctor, fields in d[4]:
            texts = [" ".join(t.text for t in toks).replace("( ", "(").replace(" )", ")").replace("[ ", "[").replace(" ]", "]") for toks in fields]
            out[ctor] = Ctor("E." + ctor, types[d[2]], [FIELD.get(t) or types[t] for t in texts], geng[ctor][1], texts)
    return out

run = benchdoc.run
WORK = REPO / ".harness-work" / "bench-syntax"
# the library as the binary's build registers it, of this tree's version
LIBRARY = "gren-" + re.search(r"^Version:\s*(\S+)", (REPO / "compiler" / "gren.cabal").read_text(), re.M)[1] + "-inplace-common"

LINES = [
    "module Main exposing (..)", "import Dict exposing (Dict)", "type alias Point = { x : Int }", "x = 1", "  y = 2",
    "}", "    ]", ")", "+ 3", "Foo.bar", "when x is", "let", "in", "type", "port", "import", "module", "", " ",
    "\tx = 1", "日本 = 1", "#", "$", "@", "(", "{ a = 1", "[ 1, 2", "greet name =", "  \"string", "'c'",
    "    Just a ->", "if a then b else c", "Élan = 2", "_ = 3", "x : Int", "-- comment", "{- block",
]
# What an error's innermost position is made to start with: each kind of
# thing `Code.whatIsNext` tells apart, and the characters the reports name.
STARTS = (
    "module import type port case of let in if then else when is as exposing alias infix where".split()
    + "+ - * / ++ == :: -> = | . .. < > <|".split()
    + [")", "]", "}", "Foo", "Foo.bar", "foo", "x1", "$", "#", "@", "!", "%", "~", "(", "{", "[", "^", "&", '"', "'", "日本", "1", "_x", ",", ";", "`", "\\"]
)
NAMES = ["x", "foo", "Main", "Dict", "aLongerName", "Html.Attributes", "élan", "日本", "a_b", "Σ", "+", "-", "&&", "||", "|>", "<|", "++", "==", "::", "."]
TEXTS = ["", "x", "port module", "a b", "comment", "literal", "\u202e", "日本"]
INTS = [0, 1, 2, 3, 4, 5, 10, 0x41, 0xFFFF, 0x10FFFF, 255, *range(0x202A, 0x202F), *range(0x2066, 0x206A)]


class Values:
    """Random errors, written both ways."""

    def __init__(self, rng):
        self.rng = rng
        self.ctors = error_types()
        self.by_type = {}
        for c in self.ctors.values():
            self.by_type.setdefault(c.type, []).append(c)
        self.paths = self.find_paths()

    def find_paths(self):
        """For each type, the constructors from `Error` down to it."""
        paths = {"E.Error": []}
        todo = ["E.Error"]
        while todo:
            t = todo.pop(0)
            for c in self.by_type.get(t, []):
                for ft in c.types:
                    if ft.startswith("E.") and ft not in paths:
                        paths[ft] = paths[t] + [(c, ft)]
                        todo.append(ft)
        return paths

    def positions(self, c, lines, floor):
        """The constructor's own rows and columns, as the parser gives
        them: inside the source, and none before `floor`, the position of
        the error around this one, nor before the one before it."""
        keys = [n for n, t in zip(c.names, c.types) if t == "Word16" and n[:3] in ("row", "col")]
        pairs = sorted({n[3:] for n in keys})
        spots = sorted(self.spot(lines, floor) for _ in pairs)
        out = {}
        for suffix, (r, col) in zip(pairs, spots):
            out["row" + suffix], out["col" + suffix] = r, col
        if spots:
            self.inner = max(self.inner, spots[-1])
        return out, (spots[-1] if spots else floor)

    def spot(self, lines, floor):
        all_spots = [(r + 1, col + 1) for r, line in enumerate(lines) for col in range(len(line) + 1)] + [(len(lines) + 1, 1)]
        later = [p for p in all_spots if p >= floor]
        # half of them where a line's text starts, which is where
        # `Code.whatIsNext` looks
        starts = [p for p in later if p[1] == 1 or lines[p[0] - 1][: p[1] - 1].strip() == "" if p[0] <= len(lines)]
        if starts and self.rng.random() < 0.5:
            return self.rng.choice(starts)
        return self.rng.choice(later or [floor])

    def field(self, t, name, haskell, lines, depth, forced, own=None, floor=(1, 1)):
        rng = self.rng
        if t == "Word16":
            v = own[name] if own and name in own else rng.randint(0, 12)
            return str(v), str(v)
        if t == "Int":
            v = rng.choice(INTS) if rng.random() < 0.7 else rng.randint(0, 0x10FFFF)
            return str(v), str(v)
        if t == "Integer":
            v = str(rng.choice([0, 1, 42, 255, 65536, 2**40, 10**30]))
            return v, benchdoc.geng_string(v)
        if t == "String":
            if haskell == "[Char.Char]":
                v = rng.choice(TEXTS)
                return benchdoc.haskell_string(v), benchdoc.geng_string(v)
            v = rng.choice(NAMES)
            return f"(Name.fromChars {benchdoc.haskell_string(v)})", benchdoc.geng_string(v)
        if t == "Located":
            r1, c1 = rng.randint(1, len(lines) + 1), rng.randint(1, 30)
            r2, c2 = r1, c1 + rng.randint(0, 8)
            v = rng.choice(NAMES)
            return (f"(A.At (A.Region (A.Position {r1} {c1}) (A.Position {r2} {c2})) (Name.fromChars {benchdoc.haskell_string(v)}))",
                    f"{{ region = {{ start = {{ row = {r1}, col = {c1} }}, end = {{ row = {r2}, col = {c2} }} }}, value = {benchdoc.geng_string(v)} }}")
        return self.value(t, lines, depth + 1, forced, floor)

    def value(self, t, lines, depth=0, forced=(), floor=(1, 1)):
        """A value of error type `t`: the forced constructors first, where
        the path to the wanted one goes, then any."""
        if forced and forced[0].type == t:
            c, forced = forced[0], forced[1:]
        else:
            options = self.by_type[t]
            if depth > 5:
                leaves = [c for c in options if not any(x.startswith("E.") and x != "E.Suffix" for x in c.types)]
                options = leaves or options
            c = self.rng.choice(options)
        hs_args, geng_args = [], []
        own, inner = self.positions(c, lines, floor)
        for ft, fname, fh in zip(c.types, c.names, c.haskell):
            nxt = forced if forced and ft == forced[0].type else ()
            h, g = self.field(ft, fname, fh, lines, depth, nxt, own, inner)
            if nxt:
                forced = ()
            hs_args.append(h)
            geng_args.append(g)
        module = {"E.BadOperator": "Symbol.", "E.Suffix": "GN."}.get(c.type, "S.")
        name = c.geng[2:]
        hs = module + name if not hs_args else "(" + " ".join([module + name] + hs_args) + ")"
        if not geng_args:
            geng = c.geng
        elif len(geng_args) == 1:
            geng = f"({c.geng} {geng_args[0]})"
        else:
            geng = f"({c.geng} {{ " + ", ".join(f"{n} = {v}" for n, v in zip(c.names, geng_args)) + " })"
        return hs, geng

    def walk(self, t):
        """A random path of constructors from `Error` down to type `t`,
        through other errors on the way half the time, so that a report
        sees each of the contexts it is reached in."""
        path = []
        while t != "E.Error":
            parents = [(c, ft) for c in self.ctors.values() for ft in c.types if ft == t and c.type in self.paths]
            if len(path) > 10 or self.rng.random() < 0.5:
                return tuple(c for c, _ in self.paths[t]) + tuple(path)
            c, _ = self.rng.choice(parents)
            path.insert(0, c)
            t = c.type
        return tuple(path)

    def case(self, wanted, start):
        lines = [self.rng.choice(LINES) for _ in range(self.rng.randint(1, 8))]
        forced = self.walk(wanted.type) + (wanted,)
        self.inner = (0, 0)
        hs, geng = self.value("E.Error", lines, 0, forced)
        # the innermost position starts something the report looks at
        row, col = self.inner
        if 1 <= row <= len(lines) and self.rng.random() < 0.8:
            lines[row - 1] = lines[row - 1][: col - 1].ljust(col - 1) + start + self.rng.choice(["", " x", " = 1", "(..)"])
        return "\n".join(lines) + "\n", hs, geng


HASKELL_MAIN = """\
import Control.Exception (SomeException, evaluate, try)
import Data.ByteString.UTF8 qualified as UTF8
import Reporting.Annotation qualified as A
import Reporting.Doc qualified as D
import Reporting.Error.Syntax qualified as S
import Reporting.Render.Code qualified as Code
import Reporting.Report qualified as Report
import System.IO
import "ansi-wl-pprint" Text.PrettyPrint.ANSI.Leijen qualified as P
import Values (values)

guarded :: String -> IO String
guarded s = do
  r <- try (evaluate (length s `seq` s))
  pure (either (\\e -> "CRASH " ++ takeWhile (/= '\\n') (show (e :: SomeException))) id r)

main :: IO ()
main = do
  hSetEncoding stdout utf8
  mapM_ one (zip [0 :: Int ..] values)
  where
    one (i, (source, err)) = do
      let r = S.toReport (Code.toSource (UTF8.fromString source)) err
          A.Region (A.Position r1 c1) (A.Position r2 c2) = Report._region r
      title <- guarded (Report._title r)
      region <- guarded (unwords (map show [r1, c1, r2, c2]))
      plain <- guarded (D.toString (Report._message r))
      ansi <- guarded (P.displayS (P.renderPretty 1 80 (Report._message r)) "")
      mapM_
        (\\(k, v) -> putStr ("=== " ++ show i ++ " " ++ k ++ "\\n" ++ v ++ "\\n"))
        [("title", title), ("region", region), ("plain", plain), ("ansi", ansi)]
"""

GENG_MAIN = """\
module Main exposing (main)

import Console
import Geng.Front.Report as Report
import Geng.Front.Report.Code as Code
import Geng.Front.Report.Doc as RD
import Geng.Front.Report.Syntax as Syntax
import Task exposing (Task)
import Values


main : Task Never {}
main =
    Values.values
        |> Array.indexedMap one
        |> String.join ""
        |> Console.write


one : Int -> { source : String, error : Values.Error } -> String
one i { source, error } =
    let
        r =
            Syntax.toReport (Code.toSource source) error

        region =
            [ r.region.start.row, r.region.start.col, r.region.end.row, r.region.end.col ]
                |> Array.map String.fromInt
                |> String.join " "

        block k v =
            "=== " ++ String.fromInt i ++ " " ++ k ++ "\\n" ++ v ++ "\\n"
    in
    block "title" r.title
        ++ block "region" region
        ++ block "plain" (RD.toString r.message)
        ++ block "ansi" (Report.toAnsi r.message)
"""


def write_programs(cases):
    hs, gg = WORK / "hs", WORK / "geng"
    for d in (hs, gg / "src"):
        d.mkdir(parents=True, exist_ok=True)
    (hs / "Main.hs").write_text(HASKELL_MAIN)
    items = ",\n    ".join(f"({benchdoc.haskell_string(src)}, {h})" for src, h, _ in cases)
    (hs / "Values.hs").write_text(
        "module Values (values) where\n\n"
        "import Data.Name qualified as Name\nimport Gren.Number qualified as GN\nimport Parse.Symbol qualified as Symbol\n"
        "import Reporting.Annotation qualified as A\nimport Reporting.Error.Syntax qualified as S\n\n"
        f"values :: [(String, S.Error)]\nvalues =\n  [ {items}\n  ]\n"
    )
    (gg / "src" / "Main.geng").write_text(GENG_MAIN)
    items = "\n    , ".join(f"{{ source = {benchdoc.geng_string(src)}, error = {g} }}" for src, _, g in cases)
    (gg / "src" / "Values.geng").write_text(
        "module Values exposing (Error, values)\n\nimport Geng.Front.Parser.Error as E\n\n\n"
        "type alias Error =\n    E.Error\n\n\n"
        f"values : Array {{ source : String, error : E.Error }}\nvalues =\n    [ {items}\n    ]\n"
    )


def build_haskell(coverage, module="Syntax.hs"):
    """The Haskell program, against the compiler's library; with
    `coverage`, against a copy of `Reporting/Error/Syntax.hs` compiled for
    `hpc` instead of the library's, which a module of the program's own
    shadows."""
    hs = WORK / "hs"
    copy = hs / "Reporting" / "Error" / module
    if coverage:
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_text(FAMILY.source.read_text())
    elif copy.exists():
        copy.unlink()
    shutil.rmtree(hs / "o", ignore_errors=True)
    benchdoc.sh(
        ["devbox", "run", "--", "cabal", "exec", "--", "ghc", "-O0", "-XImportQualifiedPost", "-package-id", LIBRARY,
         *(["-fhpc", "-hpcdir", str(hs / "hpc")] if coverage else []),
         "-package", "utf8-string", "-XPackageImports",
         "-i" + str(hs), "-outputdir", str(hs / "o"), "-o", str(hs / "reports"), str(hs / "Main.hs")],
        REPO / "compiler",
    )
    return hs / "reports"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--each", type=int, default=len(STARTS), help="values for each constructor; by default one for each thing an error's position starts with")
    ap.add_argument("--native", action="store_true")
    ap.add_argument("--coverage", action="store_true", help="measure what the values reach of the Haskell's reports")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    vals = Values(rng)
    cases, wanted = [], []
    for ci, c in enumerate(sorted(vals.ctors.values(), key=lambda c: c.geng)):
        if c.type not in vals.paths:
            continue
        for k in range(args.each):
            # with fewer values than starting tokens, they are spread over
            # the list, each constructor from a different place in it, so
            # that every kind is seen
            spread = k if args.each >= len(STARTS) else k * len(STARTS) // args.each + ci
            cases.append(vals.case(c, STARTS[spread % len(STARTS)]))
            wanted.append(c)
    unreached = sorted(c.geng for c in vals.ctors.values() if c.type not in vals.paths)
    WORK.mkdir(parents=True, exist_ok=True)
    benchdoc.WORK = WORK
    write_programs(cases)
    (WORK / "reports.tix").unlink(missing_ok=True)
    want = benchdoc.sh([str(build_haskell(args.coverage))], WORK).stdout.decode()
    if args.coverage:
        done = subprocess.run(["devbox", "run", "--", "hpc", "report", str(WORK / "reports.tix"), "--hpcdir", str(WORK / "hs" / "hpc"),
                               "--include=Reporting.Error.Syntax"], cwd=REPO / "compiler", capture_output=True, text=True)
        print(done.stdout.strip() or done.stderr.strip())
    geng_bin = benchdoc.build_geng(args.native)
    if args.native:
        got = benchdoc.sh(["sh", "-c", f'ulimit -s 1048576 && exec "{geng_bin}"'], WORK).stdout.decode()
    else:
        got = benchdoc.sh([str(run.devbox_bin() / "node"), "--stack-size=60000", str(geng_bin)], WORK).stdout.decode()
    (WORK / "haskell.out").write_text(want)
    (WORK / "geng.out").write_text(got)
    w, g = benchdoc.blocks(want), benchdoc.blocks(got)
    crashes = sorted({int(k.split()[0]) for k, v in w.items() if v.startswith("CRASH")})
    differ = sorted({int(k.split()[0]) for k in w if w.get(k) != g.get(k) and int(k.split()[0]) not in crashes})
    kinds = Counter(k.split()[1] for k in w if w.get(k) != g.get(k) and int(k.split()[0]) not in crashes)
    ctors = Counter(wanted[i].geng for i in differ)
    print(f"{len(cases)} errors (seed {args.seed}), {args.each} for each of {len(set(c.geng for c in wanted))} constructors; "
          f"{len(cases) - len(differ) - len(crashes)} reports the same in title, region, plain and colored text, "
          f"{len(differ)} differ, {len(crashes)} where the Haskell fails")
    if unreached:
        print(f"  not reachable from Error: {', '.join(unreached)}")
    if kinds:
        print("  differ in: " + ", ".join(f"{k} {n}" for k, n in kinds.most_common()))
        print("  constructors: " + ", ".join(f"{k} {n}" for k, n in ctors.most_common(15)))
    for i in differ[:4]:
        for k in ("title", "region", "plain", "ansi"):
            a, b = w.get(f"{i} {k}"), g.get(f"{i} {k}")
            if a != b:
                first = next((n for n, (x, y) in enumerate(zip(a.split("\n"), b.split("\n"))) if x != y), None)
                print(f"  {i} ({wanted[i].geng}) {k}, line {first}: haskell {a.split(chr(10))[first or 0]!r}, geng {(b or '').split(chr(10))[first or 0]!r}")
                break
    for i in crashes[:3]:
        print(f"  {i} ({wanted[i].geng}): the Haskell {next(v for k, v in w.items() if k.startswith(f'{i} ') and v.startswith('CRASH'))}")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
