#!/usr/bin/env python3
"""Hold the reports of the checks after canonicalize to the Haskell's:
`Geng.Front.Report.Instance`, `Pattern`, `Literal`, `Main` and
`Capability` (docs/m4-self-host.md §SH62).

    bench/checks/run.py [--seed N] [--each K] [--native] [--coverage]

As `bench/canonicalize` does for canonicalize's errors, for five modules
in one pair of programs: K random values of each constructor of the five
`Error`s, each with a random source its regions are inside and a random
module header whose imports are the localizer, written as Haskell against
the compiler's own library and as Geng against the front. Each program
prints every report's title, region, plain text and colored text, and the
two are compared report by report. The fields' values are made from their
Haskell types, read by the generator's own reader
(`scripts/front-reports.py`)."""
import argparse
import importlib.util
import random
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "bench" / "doc"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


types = load("benchtypes", REPO / "bench" / "types" / "run.py")
benchdoc, syntax, canon, reports = types.benchdoc, types.syntax, types.canon, types.reports
T, prune = reports.T, reports.prune
# a directory a seed below, so that seeds may run at once
WORK = REPO / ".harness-work" / "bench-checks"
hs_str, geng_str, listed = types.hs_str, types.geng_str, types.listed
# values in one module: GHC's time on a list of them grows faster than
# the list, and the modules compile in parallel
CHUNK = 250

HS, FRONT, SOLVE = reports.HS, reports.FRONT, reports.SOLVE
# each family: its name, the Haskell module of its errors and its
# qualifier, and the Geng module and its qualifier
KINDS = {
    "Instance": (HS / "Reporting/Error/Instance.hs", "Instance", FRONT / "Resolve.geng", "Resolve"),
    "Pattern": (HS / "Nitpick/PatternMatches.hs", "P", FRONT / "Nitpick/PatternMatches.geng", "P"),
    "Literal": (HS / "Reporting/Error/Literal.hs", "Literal", FRONT / "Nitpick.geng", "Nitpick"),
    "Main": (HS / "Reporting/Error/Main.hs", "Main", FRONT / "Nitpick/Main.geng", "NitpickMain"),
    "Capability": (HS / "Nitpick/Capability.hs", "C", None, None),
}
CLASSES = [("Basics", "Eq"), ("Basics", "Ord"), ("Inspect", "Inspect"), ("Basics", "Num"), ("Codec", "Encode")]
NUMBERS = ["Int", "Int64", "UInt32", "UInt64", "Int8", "UInt8", "Int16", "UInt16", "Float", "Float32"]
INTEGERS = [0, 1, -1, 127, 128, 255, 256, -129, 32768, 65536, 2147483647, 2147483648, -2147483649, 4294967296,
            9223372036854775808, -9223372036854775809, 18446744073709551616]
# characters and strings as a source spells them
SPELLED = ["a", "", "abc", "\\n", "\\u{0041}", "\\\"", "日本", "é", "two words"]
INDEXES = [1, 2, 3, 4, 10, 11, 12, 13, 21, 22, 23, 101, 111]
ALLOWED = [["Program"], ["Task Never {}"], ["Html", "Svg", "Program"], []]


class Values(types.Values):
    """Random errors of the five kinds, written both ways."""

    def __init__(self, rng):
        self.rng = rng
        self.ctors = {}
        for kind, (hs_path, hq, geng_path, gq) in KINDS.items():
            data = [d for n in ("Error", "Wanted", "Context") for d in reports.haskell_data(hs_path, only=n)]
            geng = reports.geng_ctors(geng_path) if geng_path else {}
            aliases = {d[2]: (lambda n=d[2], k=kind: T(f"D:{k}.{n}")) for d in data}
            for n, t in (("Name.Name", "Name"), ("Name", "Name"), ("Pkg.Name", "Package"), ("Can.Class", "Class"),
                         ("Can.Type", "SolvedType"), ("Pattern", "Pattern")):
                aliases[n] = lambda t=t: T(t)
            for d in data:
                for ctor, fields in d[4]:
                    if kind == "Capability":
                        # the front has the one constructor as a record
                        names, gtypes = ["region", "home", "name", "package"], [""] * 4
                    else:
                        _, names, gtypes = geng[ctor]
                    fts = [reports.parse_type(toks, {}, aliases, d[1]) for toks in fields]
                    self.ctors.setdefault(f"{kind}.{d[2]}", []).append((ctor, fts, names, f"{hq}.{ctor}", f"{gq}.{ctor}" if gq else ""))

    # TYPES, the solver's in the front

    def solved(self, depth=0):
        rng = self.rng
        k = rng.choice(["type", "type", "applied", "lambda", "record", "alias", "var"] if depth < 3 else ["type", "var"])
        if k == "var":
            h, g = self.nm(rng.choice(types.VARS))
            return f"(Can.TVar {h})", f"(S.TVar {g})"
        if k in ("type", "applied"):
            pkg, mod, name, n = (*rng.choice(types.ATOMS), 0) if k == "type" else rng.choice(types.APPLIED)
            hh, hg = self.home(pkg, mod)
            nh, ng = self.nm(name)
            ah, ag = listed([self.solved(depth + 1) for _ in range(n)])
            return f"(Can.TType {hh} {nh} {ah})", f"(S.TType {{ home = {hg}, name = {ng}, args = {ag} }})"
        if k == "lambda":
            (ah, ag), (bh, bg) = self.solved(depth + 1), self.solved(depth + 1)
            return f"(Can.TLambda {ah} {bh})", f"(S.TLambda {{ arg = {ag}, result = {bg} }})"
        if k == "record":
            fields = sorted(rng.sample(types.FIELDS, rng.randint(0, 4)))
            orders = list(range(len(fields)))
            rng.shuffle(orders)
            parts = [(f, o, self.solved(depth + 1)) for f, o in zip(fields, orders)]
            fh = listed([(f"({self.nm(f)[0]}, Can.FieldType {o} {t[0]})", "") for f, o, t in parts])[0]
            fg = listed([("", f"{{ key = {geng_str(f)}, value = {{ order = {o}, tipe = {t[1]} }} }}") for f, o, t in parts])[1]
            ext = rng.random() < 0.3
            return (f"(Can.TRecord (Map.fromList {fh}) " + (f"(Just {self.nm('r')[0]})" if ext else "Nothing") + ")",
                    f"(S.TRecord {{ fields = Dict.fromStringPairs {fg}, ext = " + ('Just "r"' if ext else "Nothing") + " })")
        hh, hg = self.home(*(which := rng.choice(types.ALIASES))[:2])
        nh, ng = self.nm(which[2])
        args = [(v, self.solved(depth + 1)) for v in rng.sample(types.VARS, rng.choice([0, 0, 1, 2]))]
        body = self.solved(depth + 1)
        filled, nominal = rng.random() < 0.5, rng.choice(["True", "False"])
        c = "Filled" if filled else "Holey"
        ah = listed([(f"({self.nm(v)[0]}, {t[0]})", "") for v, t in args])[0]
        ag = listed([("", f"{{ name = {geng_str(v)}, tipe = {t[1]} }}") for v, t in args])[1]
        return (f"(Can.TAlias {hh} {nh} {ah} (Can.{c} {nominal} {body[0]}))",
                f"(S.TAlias {{ home = {hg}, name = {ng}, args = {ag}, aliasType = S.{c} {{ nominal = {nominal}, tipe = {body[1]} }} }})")

    def class_(self):
        mod, name = self.rng.choice(CLASSES)
        hh, hg = self.home("core", mod)
        nh, ng = self.nm(name)
        return f"(Can.Class {hh} {nh})", f"{{ home = {hg}, name = {ng} }}"

    # PATTERNS

    def pattern(self, depth=0):
        rng = self.rng
        k = rng.choice(["any", "literal", "array", "record", "ctor", "ctor"] if depth < 3 else ["any", "literal"])
        if k == "any":
            return "P.Anything", "P.Anything"
        if k == "literal":
            c = rng.choice(["Chr", "Str", "Int"])
            if c == "Int":
                v = rng.choice(INTEGERS)
                return f"(P.Literal (P.Int ({v})))", f"(P.Literal (P.Int {geng_str(str(v))}))"
            v = rng.choice(SPELLED)
            return f"(P.Literal (P.{c} (Utf8.fromChars {hs_str(v)})))", f"(P.Literal (P.{c} {geng_str(v)}))"
        if k == "array":
            h, g = listed([self.pattern(depth + 1) for _ in range(rng.randint(0, 3))])
            return f"(P.Array {h})", f"(P.Array {g})"
        if k == "record":
            fields = [(f, self.pattern(depth + 1)) for f in sorted(rng.sample(types.FIELDS, rng.randint(0, 3)))]
            h = listed([(f"({self.nm(f)[0]}, {p[0]})", "") for f, p in fields])[0]
            g = listed([("", f"{{ key = {geng_str(f)}, value = {p[1]} }}") for f, p in fields])[1]
            return f"(P.Record (Map.fromList {h}))", f"(P.Record (Dict.fromStringPairs {g}))"
        nh, ng = self.nm(rng.choice(types.UPPER))
        ah, ag = listed([self.pattern(depth + 1) for _ in range(rng.randint(0, 3))])
        return (f"(P.Ctor (Can.Union [] [] 0 Can.Normal) {nh} {ah})",
                f"(P.Ctor {{ union = {{ vars = [], alts = [], numAlts = 0, opts = Can.Normal }}, name = {ng}, args = {ag} }})")

    # VALUES

    def value(self, t, lines, kind):
        t = prune(t)
        rng, n = self.rng, t.name
        if n == "Region":
            return self.region(lines)
        if n == "Name":
            return self.nm(rng.choice(NUMBERS) if kind == "Literal" else self.name())
        if n == "Package":
            v = rng.choice(canon.PACKAGES)
            return f"(Pkg.fromUtf8 (Utf8.fromChars {hs_str(v)}))", geng_str(v)
        if n == "ModuleName":
            return self.module_name()
        if n == "Integer":
            v = rng.choice(INTEGERS)
            return f"({v})", geng_str(str(v))
        if n == "Int":
            v = str(rng.choice(INDEXES))
            return v, v
        if n == "Bool":
            return (v := rng.choice(["True", "False"])), v
        if n == "Class":
            return self.class_()
        if n == "SolvedType":
            return self.solved()
        if n == "Pattern":
            return self.pattern()
        if n.startswith("D:"):
            return self.error(n[2:], lines)
        if n == "(2)":
            # an instance on the way to the constraint
            (ch, cg), (th, tg) = (self.value(a, lines, kind) for a in t.args)
            return f"({ch}, {th})", f"{{ class = {cg}, tipe = {tg} }}"
        if n == "[]":
            inner = prune(t.args[0])
            if inner.name == "[]":
                return listed([(hs_str(v), geng_str(v)) for v in rng.choice(ALLOWED)])
            low = 1 if inner.name == "Pattern" else 0
            return listed([self.value(inner, lines, kind) for _ in range(rng.choice([low, 1, 2, 3]))])
        sys.exit(f"no values of a {n}")

    def error(self, type_, lines, ctor=None):
        kind = type_.split(".")[0]
        _, fts, names, hs, geng = ctor or self.rng.choice(self.ctors[type_])
        parts = [self.value(ft, lines, kind) for ft in fts]
        h = f"({' '.join([hs] + [p[0] for p in parts])})"
        if not parts:
            return h, geng
        if names == [""]:
            return h, f"({geng} {parts[0][1]})"
        return h, f"({geng} {{ " + ", ".join(f"{k} = {p[1]}" for k, p in zip(names, parts)) + " })"

    def case(self, kind, ctor):
        lines = [self.rng.choice(canon.LINES) for _ in range(self.rng.randint(1, 8))]
        self.taken = []
        h, g = self.error(f"{kind}.Error", lines, ctor)
        return "\n".join(lines) + "\n", self.header(), f"(Kinds.{kind} {h})", f"(Kinds.{kind} {g})"


HS_KINDS = """\
module Kinds (Error (..), toReport) where

import Nitpick.Capability qualified as C
import Nitpick.PatternMatches qualified as P
import Reporting.Error.Capability qualified as Capability
import Reporting.Error.Instance qualified as Instance
import Reporting.Error.Literal qualified as Literal
import Reporting.Error.Main qualified as Main
import Reporting.Error.Pattern qualified as Pattern
import Reporting.Render.Code qualified as Code
import Reporting.Render.Type.Localizer qualified as L
import Reporting.Report qualified as Report

data Error
  = Instance Instance.Error
  | Pattern P.Error
  | Literal Literal.Error
  | Main Main.Error
  | Capability C.Error

toReport :: L.Localizer -> Code.Source -> Error -> Report.Report
toReport localizer source err =
  case err of
    Instance e -> Instance.toReport localizer source e
    Pattern e -> Pattern.toReport source e
    Literal e -> Literal.toReport source e
    Main e -> Main.toReport localizer source e
    Capability e -> Capability.toReport source e
"""
GENG_KINDS = """\
module Kinds exposing (Error(..), toReport)

import Geng.Front.Nitpick as Nitpick
import Geng.Front.Nitpick.Main as NitpickMain
import Geng.Front.Nitpick.PatternMatches as P
import Geng.Front.Report exposing (Report)
import Geng.Front.Report.Capability as Capability
import Geng.Front.Report.Code as Code
import Geng.Front.Report.Instance as Instance
import Geng.Front.Report.Literal as Literal
import Geng.Front.Report.Main as Main
import Geng.Front.Report.Pattern as Pattern
import Geng.Front.Report.Type as RT
import Geng.Front.Resolve as Resolve


type Error
    = Instance Resolve.Error
    | Pattern P.Error
    | Literal Nitpick.LiteralError
    | Main NitpickMain.Error
    | Capability Nitpick.CapabilityError


toReport : RT.Localizer -> Code.Source -> Error -> Report
toReport localizer source err =
    when err is
        Instance e ->
            Instance.toReport localizer source e

        Pattern e ->
            Pattern.toReport source e

        Literal e ->
            Literal.toReport source e

        Main e ->
            Main.toReport localizer source e

        Capability e ->
            Capability.toReport source e
"""


def swap(text, *pairs):
    for a, b in pairs:
        assert text.count(a) == 1, a
        text = text.replace(a, b)
    return text


HASKELL_MAIN = swap(
    types.HASKELL_MAIN,
    ("import Reporting.Error.Type qualified as S", "import Kinds qualified as S"),
    ("(source, header, nominals, err)", "(source, header, err)"),
    ("S.toReport (Code.toSource (UTF8.fromString source)) localizer nominals err", "S.toReport localizer (Code.toSource (UTF8.fromString source)) err"))
GENG_MAIN = swap(
    types.GENG_MAIN,
    ("import Geng.Front.Report.Solve as Solve\n", ""), ("import Geng.Front.Report.TypeError as TypeError\n", ""),
    ("import Console\n", "import Console\nimport Kinds\n"),
    ("header : String, nominals : TypeError.Nominals, error : Values.Error", "header : String, error : Kinds.Error"),
    ("{ source, header, nominals, error }", "{ source, header, error }"),
    ("Solve.toReport (Code.toSource source) localizer nominals error", "Kinds.toReport localizer (Code.toSource source) error"))


def write_programs(cases):
    hs, gg = WORK / "hs", WORK / "geng" / "src"
    for d in (hs, gg):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    (hs / "Main.hs").write_text(HASKELL_MAIN)
    (hs / "Kinds.hs").write_text(HS_KINDS)
    (gg / "Main.geng").write_text(GENG_MAIN)
    (gg / "Kinds.geng").write_text(GENG_KINDS)
    chunks = [cases[i:i + CHUNK] for i in range(0, len(cases), CHUNK)]
    for i, chunk in enumerate(chunks):
        items = ",\n    ".join(f"({hs_str(src)}, {hs_str(head)}, {h})" for src, head, h, _ in chunk)
        (hs / f"Values{i}.hs").write_text(
            f"module Values{i} (values) where\n\n"
            "import AST.Canonical qualified as Can\nimport Data.Map qualified as Map\nimport Data.Name qualified as Name\n"
            "import Data.Utf8 qualified as Utf8\nimport Gren.ModuleName qualified as ModuleName\nimport Gren.Package qualified as Pkg\n"
            "import Kinds qualified\nimport Nitpick.Capability qualified as C\nimport Nitpick.PatternMatches qualified as P\n"
            "import Reporting.Annotation qualified as A\nimport Reporting.Error.Instance qualified as Instance\n"
            "import Reporting.Error.Literal qualified as Literal\nimport Reporting.Error.Main qualified as Main\n\n"
            f"values :: [(String, String, Kinds.Error)]\nvalues =\n  [ {items}\n  ]\n")
        items = "\n    , ".join(f"{{ source = {geng_str(src)}, header = {geng_str(head)}, error = {g} }}" for src, head, _, g in chunk)
        (gg / f"Values{i}.geng").write_text(
            f"module Values{i} exposing (values)\n\nimport Dict\nimport Geng.Front.Canonical as Can\nimport Geng.Front.Nitpick as Nitpick\n"
            "import Geng.Front.Nitpick.Main as NitpickMain\nimport Geng.Front.Nitpick.PatternMatches as P\n"
            "import Geng.Front.Resolve as Resolve\nimport Geng.Solve.Type as S\nimport Kinds\n\n\n"
            f"values : Array {{ source : String, header : String, error : Kinds.Error }}\nvalues =\n    [ {items}\n    ]\n")
    n = range(len(chunks))
    (hs / "Values.hs").write_text(
        "module Values (values) where\n\nimport Kinds qualified\n" + "".join(f"import Values{i} qualified\n" for i in n)
        + "\nvalues :: [(String, String, Kinds.Error)]\nvalues = concat [" + ", ".join(f"Values{i}.values" for i in n) + "]\n")
    (gg / "Values.geng").write_text(
        "module Values exposing (values)\n\nimport Kinds\n" + "".join(f"import Values{i}\n" for i in n)
        + "\n\nvalues : Array { source : String, header : String, error : Kinds.Error }\nvalues =\n    Array.flatten [ "
        + ", ".join(f"Values{i}.values" for i in n) + " ]\n")


def run_haskell(coverage):
    """The Haskell's reports; with `coverage`, from copies of the five
    modules compiled for `hpc`, which shadow the library's."""
    hs = WORK / "hs"
    if coverage:
        copies = hs / "Reporting" / "Error"
        copies.mkdir(parents=True)
        for kind in KINDS:
            shutil.copy(HS / "Reporting/Error" / f"{kind}.hs", copies)
    benchdoc.sh(
        ["devbox", "run", "--", "cabal", "exec", "--", "ghc", "-O0", "-j8", "-XImportQualifiedPost", "-package-id", syntax.LIBRARY,
         *(["-fhpc", "-hpcdir", str(hs / "hpc")] if coverage else []),
         "-package", "utf8-string", "-XPackageImports",
         "-i" + str(hs), "-outputdir", str(hs / "o"), "-o", str(hs / "reports"), str(hs / "Main.hs")],
        REPO / "compiler")
    (WORK / "reports.tix").unlink(missing_ok=True)
    out = benchdoc.sh([str(hs / "reports")], WORK).stdout.decode()
    said = []
    for kind in KINDS if coverage else []:
        done = subprocess.run(["devbox", "run", "--", "hpc", "report", str(WORK / "reports.tix"), "--hpcdir", str(hs / "hpc"),
                               f"--include=Reporting.Error.{kind}"], cwd=REPO / "compiler", capture_output=True, text=True)
        lines = (done.stdout or done.stderr).splitlines()
        said.append(f"  {kind}: " + ", ".join(ln.strip() for ln in lines if "expressions" in ln or "alternatives" in ln))
    return out, said


def run_geng(native):
    built = benchdoc.build_geng(native)
    if native:
        return benchdoc.sh(["sh", "-c", f'ulimit -s 1048576 && exec "{built}"'], WORK).stdout.decode()
    return benchdoc.sh([str(syntax.run.devbox_bin() / "node"), "--stack-size=60000", str(built)], WORK).stdout.decode()


def main():
    global WORK
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--each", type=int, default=200, help="values for each constructor")
    ap.add_argument("--native", action="store_true")
    ap.add_argument("--coverage", action="store_true", help="measure what the values reach of the Haskell's reports")
    args = ap.parse_args()
    WORK = WORK / f"seed-{args.seed}"
    vals = Values(random.Random(args.seed))
    cases, wanted = [], []
    for kind in KINDS:
        for c in vals.ctors[f"{kind}.Error"]:
            for _ in range(args.each):
                cases.append(vals.case(kind, c))
                wanted.append(f"{kind}.{c[0]}")
    WORK.mkdir(parents=True, exist_ok=True)
    benchdoc.WORK = syntax.WORK = WORK
    write_programs(cases)
    with ThreadPoolExecutor(2) as pool:
        haskell, geng = pool.submit(run_haskell, args.coverage), pool.submit(run_geng, args.native)
        (want, said), got = haskell.result(), geng.result()
    print("\n".join(said), end="\n" if said else "")
    (WORK / "haskell.out").write_text(want)
    (WORK / "geng.out").write_text(got)
    w, g = benchdoc.blocks(want), benchdoc.blocks(got)
    if len(w) != 4 * len(cases):
        sys.exit(f"the Haskell printed {len(w)} of {4 * len(cases)} blocks")
    crashes = sorted({int(k.split()[0]) for k, v in w.items() if v.startswith("CRASH")})
    differ = sorted({int(k.split()[0]) for k in w if w.get(k) != g.get(k) and int(k.split()[0]) not in crashes})
    print(f"{len(cases)} errors (seed {args.seed}), {args.each} for each of {len(set(wanted))} constructors; "
          f"{len(cases) - len(differ) - len(crashes)} reports the same in title, region, plain and colored text, "
          f"{len(differ)} differ, {len(crashes)} where the Haskell fails")
    if differ:
        print("  constructors: " + ", ".join(f"{k} {n}" for k, n in Counter(wanted[i] for i in differ).most_common()))
    for i in differ[:4]:
        for k in ("title", "region", "plain", "ansi"):
            a, b = w.get(f"{i} {k}"), g.get(f"{i} {k}")
            if a != b:
                first = next((n for n, (x, y) in enumerate(zip(a.split("\n"), (b or "").split("\n"))) if x != y), 0)
                print(f"  {i} ({wanted[i]}) {k}, line {first}: haskell {a.split(chr(10))[first]!r}, geng {(b or '').split(chr(10))[first:][:1]!r}")
                break
    for i in crashes[:3]:
        print(f"  {i} ({wanted[i]}): the Haskell {next(v for k, v in w.items() if k.startswith(f'{i} ') and v.startswith('CRASH'))}")
    return 1 if differ or crashes else 0


if __name__ == "__main__":
    sys.exit(main())
