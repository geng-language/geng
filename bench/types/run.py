#!/usr/bin/env python3
"""Hold `Geng.Front.Report.Solve` to the Haskell's `Reporting.Error.Type`
on random type errors (docs/m4-self-host.md §SH61).

    bench/types/run.py [--seed N] [--count K] [--native] [--coverage]

As `bench/canonicalize` does for canonicalize's errors: K random errors,
each with a random source its regions are inside, a random module header
whose imports are the localizer, and random nominal aliases, written as
Haskell against the compiler's own library and as Geng against the front.
Each program prints every report's title, region, plain text and colored
text, and the two are compared report by report.

The reports turn on the two types an error holds more than on its
constructor, so the values are drawn differently from canonicalize's: the
categories, contexts and the rest are made from their Haskell types, read
by the generator's own reader (`scripts/front-reports.py`), but the types
are drawn as pairs, the second often the first changed in one place (a
field renamed or dropped, an argument more, `Int` for `Float`, a `Maybe`
around it), which is what the diffs and the hints look for."""
import argparse
import importlib.util
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "bench" / "doc"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


benchdoc = load("benchdoc", REPO / "bench" / "doc" / "run.py")
syntax = load("benchsyntax", REPO / "bench" / "syntax" / "run.py")
canon = load("benchcanonicalize", REPO / "bench" / "canonicalize" / "run.py")
reports = load("reports", REPO / "scripts" / "front-reports.py")
FAMILY = reports.FAMILIES["type"]
T, prune = reports.T, reports.prune
WORK = REPO / ".harness-work" / "bench-types"
hs_str, geng_str = benchdoc.haskell_string, benchdoc.geng_string

# names a report looks at: locals as a signature or a refinement types
# them, the operators the binop reports know, the functions they name
LOWER = ["x", "model", "update", "toString", "$sig$view", "$refined$n", "count", "a_b", "日本"]
UPPER = ["Just", "Point", "Model", "Html", "Msg", "Σ"]
OPS = ["+", "-", "*", "/", "//", "^", "++", "==", "/=", "<", ">", "<=", ">=", "&&", "||", "|>", "<|", "::", "%"]
FIELDS = ["x", "y", "name", "count", "value", "names", "nmae", "xs"]
VARS = ["a", "b", "msg", "comparable"]
# the types a report knows by name, and some it does not
ATOMS = [("core", "Basics", "Int"), ("core", "Basics", "Float"), ("core", "Basics", "Bool"),
         ("core", "String", "String"), ("core", "Char", "Char"), ("core", "Basics", "Int64"),
         ("core", "Basics", "UInt8"), ("core", "Basics", "BigInt"), ("core", "Basics", "Float32"),
         ("core", "Basics", "Order"), ("author/project", "Main", "Msg"), ("author/project", "Page", "Msg")]
APPLIED = [("core", "Maybe", "Maybe", 1), ("core", "Array", "Array", 1), ("core", "Dict", "Dict", 2),
           ("core", "Task", "Task", 2), ("gilramir/puritty", "Html", "Html", 1)]
ALIASES = [("author/project", "Main", "Point"), ("author/project", "Main", "Positive"),
           ("author/project", "Shape", "Point"), ("core", "Basics", "Model")]
# Type.Class's order, and the solver's bits
CLASSES = [("Num", 1), ("Integral", 2), ("Fractional", 4), ("Bits", 8)]
HEADERS = ["import Dict exposing (Dict)", "import Html as H", "import Html exposing (Html)", "import Page as P exposing (Msg)",
           "import Shape exposing (Point)", "import Maybe", "import Array exposing (Array)", "import Task"]


def listed(items):
    """Haskell's list and Geng's array of each item's two writings."""
    return "[" + ", ".join(x[0] for x in items) + "]", ("[ " + ", ".join(x[1] for x in items) + " ]" if items else "[]")


class Values(canon.Values):
    """Random type errors, written both ways."""

    def __init__(self, rng):
        self.rng = rng
        gengs = [(reports.geng_ctors(path), prefix) for path, prefix in FAMILY.geng_errors]
        data = []
        for path, a, b in FAMILY.error_sources:
            data += reports.haskell_data(path, a, b)
        names = {d[2] for d in data}
        aliases = {n: (lambda n=n: T("D:" + n)) for n in names}
        aliases["Name.Name"] = lambda: T("Name")
        aliases["Index.ZeroBased"] = lambda: T("ZeroBased")
        aliases["T.Type"] = lambda: T("ErrorType")
        aliases["Can.FieldUpdate"] = lambda: T("FieldUpdate")
        self.ctors = {}
        for d in data:
            first = FAMILY.ctor_renames.get(d[4][0][0], d[4][0][0])
            geng, prefix = next((g, p) for g, p in gengs if first in g)
            for ctor, fields in d[4]:
                gname = FAMILY.ctor_renames.get(ctor, ctor)
                _, gnames, gtypes = geng[gname]
                fts = [reports.parse_type(toks, {p: T("ErrorType") for p in d[3]}, aliases, d[1]) for toks in fields]
                self.ctors.setdefault(d[2], []).append((ctor, fts, gnames, gtypes, prefix + gname))
        self.pending = []
        # constructors to choose, by type, and an operator's name to give
        self.force = {}
        self.op = None

    def name(self):
        return self.rng.choice(self.rng.choice([LOWER, LOWER, UPPER, OPS]))

    def home(self, pkg, mod):
        return (f"(ModuleName.Canonical (Pkg.fromUtf8 (Utf8.fromChars {hs_str(pkg)})) (Name.fromChars {hs_str(mod)}))",
                f"{{ package = {geng_str(pkg)}, module_ = {geng_str(mod)} }}")

    def nm(self, v):
        return f"(Name.fromChars {hs_str(v)})", geng_str(v)

    # TYPES

    def atom(self, pkg, mod, name, args=()):
        hh, hg = self.home(pkg, mod)
        nh, ng = self.nm(name)
        ah, ag = listed(list(args))
        return f"(T.Type {hh} {nh} {ah})", f"(S.EType {{ home = {hg}, name = {ng}, args = {ag} }})", ("type", (pkg, mod, name), list(args))

    def supers(self):
        cs = [c for c in CLASSES if self.rng.random() < 0.4] or [self.rng.choice(CLASSES)]
        return ("(T.Super [" + ", ".join(f"Class.{c}" for c, _ in cs) + "])", str(sum(b for _, b in cs)))

    def var(self, kind, name):
        nh, ng = self.nm(name)
        if kind in ("FlexSuper", "RigidSuper"):
            sh, sg = self.supers()
            return f"(T.{kind} {sh} {nh})", f"(S.E{kind} {{ classes = {sg}, name = {ng} }})", (kind, name)
        return f"(T.{kind} {nh})", f"(S.E{kind} {ng})", (kind, name)

    def record(self, fields, ext):
        fh = "(Map.fromList [" + ", ".join(f"({self.nm(f)[0]}, {t[0]})" for f, t in sorted(fields.items())) + "])"
        fg = "(Dict.fromStringPairs " + listed([("", f"{{ key = {geng_str(f)}, value = {t[1]} }}") for f, t in sorted(fields.items())])[1] + ")"
        if ext[0] == "Closed":
            eh, eg = "T.Closed", "S.Closed"
        else:
            eh, eg = f"(T.{ext[0]} {self.nm(ext[1])[0]})", f"(S.{ext[0]} {geng_str(ext[1])})"
        return f"(T.Record {fh} {eh})", f"(S.ERecord {{ fields = {fg}, ext = {eg} }})", ("record", fields, ext)

    def alias(self, which, args, real):
        pkg, mod, name = which
        hh, hg = self.home(pkg, mod)
        nh, ng = self.nm(name)
        ah = "[" + ", ".join(f"({self.nm(n)[0]}, {t[0]})" for n, t in args) + "]"
        ag = listed([("", f"{{ name = {geng_str(n)}, tipe = {t[1]} }}") for n, t in args])[1]
        return (f"(T.Alias {hh} {nh} {ah} {real[0]})", f"(S.EAlias {{ home = {hg}, name = {ng}, args = {ag}, real = {real[1]} }})",
                ("alias", which, args, real))

    def lam(self, parts):
        a, b, cs = parts[0], parts[1], parts[2:]
        ch, cg = listed([(c[0], c[1]) for c in cs])
        return (f"(T.Lambda {a[0]} {b[0]} {ch})", f"(S.ELambda {{ arg = {a[1]}, result = {b[1]}, more = {cg} }})", ("lambda", parts))

    def error_type(self, depth=0):
        rng = self.rng
        kinds = ["atom"] * 6 + ["applied"] * 2 + ["var"] * 2 + ["record"] * 2 + ["lambda", "alias"]
        if depth < 1:
            kinds += ["record", "lambda", "alias", "applied"]
        if depth >= 2:
            kinds = ["atom", "atom", "var"]
        k = rng.choice(kinds)
        if k == "atom":
            if rng.random() < 0.04:
                return ("T.Infinite", "S.EInfinite", ("infinite",)) if rng.random() < 0.5 else ("T.Error", "S.EError", ("error",))
            return self.atom(*rng.choice(ATOMS))
        if k == "applied":
            pkg, mod, name, n = rng.choice(APPLIED)
            return self.atom(pkg, mod, name, [self.error_type(depth + 1) for _ in range(n)])
        if k == "var":
            return self.var(rng.choice(["FlexVar", "FlexVar", "FlexSuper", "RigidVar", "RigidSuper"]), rng.choice(VARS))
        if k == "record":
            fields = {f: self.error_type(depth + 1) for f in rng.sample(FIELDS, rng.randint(0, 4))}
            return self.record(fields, self.extension())
        if k == "lambda":
            return self.lam([self.error_type(depth + 1) for _ in range(rng.choice([2, 2, 2, 3, 4]))])
        args = [(v, self.error_type(depth + 1)) for v in rng.sample(VARS, rng.choice([0, 0, 1]))]
        real = self.error_type(depth + 1) if rng.random() < 0.2 else self.record(
            {f: self.error_type(depth + 1) for f in rng.sample(FIELDS, rng.randint(1, 3))}, self.extension())
        return self.alias(rng.choice(ALIASES), args, real)

    def extension(self):
        return self.rng.choice([("Closed",), ("Closed",), ("FlexOpen", "r"), ("RigidOpen", "a"), ("RigidOpen", "b")])

    def mutate(self, t):
        """`t` changed in one place, as a mismatch's two types often are."""
        rng = self.rng
        shape = t[2]
        k = shape[0]
        r = rng.random()
        if r < 0.15:
            return self.error_type()
        if r < 0.25:
            return self.var(rng.choice(["FlexVar", "FlexSuper", "RigidVar", "RigidSuper"]), rng.choice(VARS))
        if r < 0.32:
            return self.atom("core", "Maybe", "Maybe", [t])
        if r < 0.38:
            return self.atom("core", "Array", "Array", [t])
        if k == "type" and not shape[2]:
            return self.atom(*rng.choice(ATOMS[:5]))
        if k == "type":
            args = list(shape[2])
            i = rng.randrange(len(args))
            args[i] = self.mutate(args[i])
            if rng.random() < 0.3:
                # the same name from another module, a clash
                pkg, mod, name = shape[1]
                return self.atom("author/project", "Other", name, args)
            return self.atom(*shape[1], args)
        if k == "record":
            fields, ext = dict(shape[1]), shape[2]
            choice = rng.choice(["drop", "add", "rename", "field", "ext"])
            if choice == "drop" and fields:
                del fields[rng.choice(sorted(fields))]
            elif choice == "add":
                fields[rng.choice(FIELDS)] = self.error_type(1)
            elif choice == "rename" and fields:
                f = rng.choice(sorted(fields))
                fields[rng.choice(FIELDS)] = fields.pop(f)
            elif choice == "field" and fields:
                f = rng.choice(sorted(fields))
                fields[f] = self.mutate(fields[f])
            else:
                ext = self.extension()
            return self.record(fields, ext)
        if k == "lambda":
            parts = list(shape[1])
            if rng.random() < 0.4:
                parts = parts + [self.error_type(1)] if rng.random() < 0.5 or len(parts) == 2 else parts[:-1]
            else:
                i = rng.randrange(len(parts))
                parts[i] = self.mutate(parts[i])
            return self.lam(parts)
        if k == "alias":
            _, which, args, real = shape
            if rng.random() < 0.4:
                # the alias written out, or another alias of the shape
                return real if rng.random() < 0.5 else self.alias(rng.choice(ALIASES), args, real)
            return self.alias(which, args, self.mutate(real))
        return self.error_type()

    # NOMINALS AND HEADERS

    def nominals(self):
        rng = self.rng
        inv = []
        for which in ALIASES:
            if rng.random() < 0.4:
                inv.append((which, rng.choice([None, "n > 0", "x <= y"])))
        own = sorted({rng.choice(LOWER) for _ in range(rng.randint(0, 3))})
        ih = "(Map.fromList [" + ", ".join(
            f"(({self.home(p, m)[0]}, {self.nm(n)[0]}), " + (f"Just {hs_str(v)}" if v else "Nothing") + ")" for (p, m, n), v in inv) + "])"
        ig = "(Dict.empty" + "".join(
            f" |> Dict.set {{ first = {self.home(p, m)[1]}, second = {geng_str(n)} }} " + (f"(Just {geng_str(v)})" if v else "Nothing")
            for (p, m, n), v in inv) + ")"
        oh = "(Map.fromList [" + ", ".join(f"({self.nm(n)[0]}, ())" for n in own) + "])"
        og = "(Dict.empty" + "".join(f" |> Dict.set {geng_str(n)} {{}}" for n in own) + ")"
        return f"(Err.Nominals {ih} {oh})", f"{{ invariants = {ig}, own = {og} }}"

    def header(self):
        return "\n".join(["module Main exposing (..)"] + self.rng.sample(HEADERS, self.rng.randint(0, 5)) + ["", "x = 1"]) + "\n"

    # VALUES

    def value(self, t, lines, records):
        t = prune(t)
        n = t.name
        if n == "ErrorType":
            if self.pending:
                return self.pending.pop(0)[:2]
            return self.error_type()[:2]
        if n == "Name":
            return self.nm(self.name())
        if n == "Map":
            # a record update's fields, which the record may not have
            items = []
            for f in sorted(set(self.rng.sample(FIELDS, self.rng.randint(1, 3)))):
                rh, rg = self.region(lines)
                eh, _ = self.region(lines)
                items.append((f"({self.nm(f)[0]}, Can.FieldUpdate {rh} (Can.Expr Can.unnumbered {eh} (Can.VarLocal (Name.fromChars \"x\"))))",
                              f"{{ key = {geng_str(f)}, value = {{ region = {rg} }} }}"))
            return f"(Map.fromList {listed(items)[0]})", f"(Dict.fromStringPairs {listed(items)[1]})"
        if n.startswith("D:"):
            return self.error(n[2:], lines)
        return super().value(t, lines, records)

    def error(self, type_, lines, ctor=None):
        if type_ in self.force:
            ctor = next(c for c in self.ctors[type_] if c[0] == self.force[type_])
        c = ctor or self.rng.choice(self.ctors[type_])
        name, fts, names, gtypes, geng = c
        if name in ("OpLeft", "OpRight") and self.op is not None:
            h, g = self.nm(self.op)
            return f"(Err.{name} {h})", f"({geng} {g})"
        hs, gg = [], []
        for ft, gt in zip(fts, gtypes):
            records = [r for r in reports.geng_records(gt) if r != ["key", "value"]]
            h, g = self.value(ft, lines, records)
            hs.append(h)
            gg.append(g)
        h = "Err." + name if not hs else "(" + " ".join(["Err." + name] + hs) + ")"
        if not gg:
            g = geng
        elif names == [""]:
            g = f"({geng} {gg[0]})"
        else:
            g = f"({geng} {{ " + ", ".join(f"{k} = {v}" for k, v in zip(names, gg)) + " })"
        return h, g

    def side(self):
        """A type an operator's report looks for on one side."""
        rng = self.rng
        k = rng.choice(["Int", "Int", "Float", "Float", "String", "String", "Array", "Bool", "Char", "other", "lambda", "super"])
        if k == "Array":
            return self.atom("core", "Array", "Array", [self.error_type(2)])
        if k == "lambda":
            return self.lam([self.side(), self.side()])
        if k == "super":
            return self.var(rng.choice(["FlexSuper", "RigidSuper", "FlexVar"]), rng.choice(VARS))
        if k == "other":
            return self.error_type(1)
        return self.atom(*next(a for a in ATOMS if a[2] == k))

    def case(self, ctor):
        lines = [self.rng.choice(canon.LINES) for _ in range(self.rng.randint(1, 8))]
        self.taken = []
        expected = self.error_type()
        actual = self.mutate(expected) if self.rng.random() < 0.75 else self.error_type()
        self.force = {}
        if ctor[0] == "BadExpr" and self.rng.random() < 0.3:
            # an operator's side, which its own reports explain
            self.force = {"Expected": "FromContext", "Context": self.rng.choice(["OpLeft", "OpRight"])}
            self.op = self.rng.choice(OPS)
            expected, actual = self.side(), self.side()
        self.pending = [actual, expected]
        h, g = self.error("Error", lines, ctor)
        self.pending = []
        self.force = {}
        self.op = None
        nh, ng = self.nominals()
        return "\n".join(lines) + "\n", self.header(), nh, ng, h, g


HASKELL_MAIN = syntax.HASKELL_MAIN.replace(
    "import Reporting.Error.Syntax qualified as S", "import Reporting.Error.Type qualified as S\n"
    "import Parse.Module qualified as Parse\nimport Reporting.Render.Type.Localizer qualified as L").replace(
    "one (i, (source, err)) = do\n      let r = S.toReport (Code.toSource (UTF8.fromString source)) err",
    "one (i, (source, header, nominals, err)) = do\n"
    "      let localizer = either (error \"header\") L.fromModule (Parse.fromByteString Parse.Application (UTF8.fromString header))\n"
    "          r = S.toReport (Code.toSource (UTF8.fromString source)) localizer nominals err")
GENG_MAIN = syntax.GENG_MAIN.replace(
    "import Geng.Front.Report.Syntax as Syntax",
    "import Geng.Front.Compile as Compile\nimport Geng.Front.Report.Solve as Solve\nimport Geng.Front.Report.Type as RT\n"
    "import Geng.Front.Report.TypeError as TypeError").replace(
    "one : Int -> { source : String, error : Values.Error } -> String\none i { source, error } =\n    let\n        r =\n"
    "            Syntax.toReport (Code.toSource source) error\n",
    "one : Int -> { source : String, header : String, nominals : TypeError.Nominals, error : Values.Error } -> String\n"
    "one i { source, header, nominals, error } =\n    let\n        localizer =\n"
    "            when Compile.parse \"author/project\" header is\n                Ok m ->\n                    RT.fromModule m\n\n"
    "                Err _ ->\n                    RT.emptyLocalizer\n\n        r =\n"
    "            Solve.toReport (Code.toSource source) localizer nominals error\n")


def write_programs(cases):
    hs, gg = WORK / "hs", WORK / "geng"
    for d in (hs, gg / "src"):
        d.mkdir(parents=True, exist_ok=True)
    assert "Solve.toReport" in GENG_MAIN and "L.fromModule" in HASKELL_MAIN
    (hs / "Main.hs").write_text(HASKELL_MAIN)
    items = ",\n    ".join(f"({hs_str(src)}, {hs_str(head)}, {nh}, {h})" for src, head, nh, _, h, _ in cases)
    (hs / "Values.hs").write_text(
        "module Values (values) where\n\n"
        "import AST.Canonical qualified as Can\nimport Data.Index qualified as Index\nimport Data.Map qualified as Map\n"
        "import Data.Name qualified as Name\nimport Data.Utf8 qualified as Utf8\nimport Gren.ModuleName qualified as ModuleName\n"
        "import Gren.Package qualified as Pkg\nimport Reporting.Annotation qualified as A\n"
        "import Reporting.Error.Type qualified as Err\nimport Type.Class qualified as Class\nimport Type.Error qualified as T\n\n"
        f"values :: [(String, String, Err.Nominals, Err.Error)]\nvalues =\n  [ {items}\n  ]\n"
    )
    (gg / "src" / "Main.geng").write_text(GENG_MAIN)
    items = "\n    , ".join(f"{{ source = {geng_str(src)}, header = {geng_str(head)}, nominals = {ng}, error = {g} }}"
                             for src, head, _, ng, _, g in cases)
    (gg / "src" / "Values.geng").write_text(
        "module Values exposing (Error, values)\n\nimport Dict\nimport Geng.Front.Report.TypeError as E\n"
        "import Geng.Solve.Type as S\n\n\n"
        "type alias Error =\n    E.Error\n\n\n"
        f"values : Array {{ source : String, header : String, nominals : E.Nominals, error : E.Error }}\nvalues =\n    [ {items}\n    ]\n"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--count", type=int, default=4000, help="how many errors")
    ap.add_argument("--native", action="store_true")
    ap.add_argument("--coverage", action="store_true", help="measure what the values reach of the Haskell's reports")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    vals = Values(rng)
    # the solver's errors: the two mismatches far more often than the others
    ctors = {c[0]: c for c in vals.ctors["Error"]}
    weights = {"BadExpr": 12, "BadPattern": 4, "InfiniteType": 1, "AnnotationTooGeneral": 1}
    cases, wanted = [], []
    for _ in range(args.count):
        c = ctors[rng.choices(list(weights), list(weights.values()))[0]]
        cases.append(vals.case(c))
        wanted.append(c[0])
    WORK.mkdir(parents=True, exist_ok=True)
    benchdoc.WORK = WORK
    syntax.WORK = WORK
    syntax.FAMILY = FAMILY
    write_programs(cases)
    (WORK / "reports.tix").unlink(missing_ok=True)
    # with coverage, `Type/Error.hs`'s diff too: a copy beside the reports'
    diff = WORK / "hs" / "Type" / "Error.hs"
    if args.coverage:
        diff.parent.mkdir(parents=True, exist_ok=True)
        diff.write_text((reports.HS / "Type" / "Error.hs").read_text())
    else:
        diff.unlink(missing_ok=True)
    want = benchdoc.sh([str(syntax.build_haskell(args.coverage, "Type.hs"))], WORK).stdout.decode()
    if args.coverage:
        for module in ("Reporting.Error.Type", "Type.Error"):
            done = subprocess.run(["devbox", "run", "--", "hpc", "report", str(WORK / "reports.tix"), "--hpcdir", str(WORK / "hs" / "hpc"),
                                   f"--include={module}"], cwd=REPO / "compiler", capture_output=True, text=True)
            print(done.stdout.strip() or done.stderr.strip())
    geng_bin = benchdoc.build_geng(args.native)
    if args.native:
        got = benchdoc.sh(["sh", "-c", f'ulimit -s 1048576 && exec "{geng_bin}"'], WORK).stdout.decode()
    else:
        got = benchdoc.sh([str(syntax.run.devbox_bin() / "node"), "--stack-size=60000", str(geng_bin)], WORK).stdout.decode()
    (WORK / "haskell.out").write_text(want)
    (WORK / "geng.out").write_text(got)
    w, g = benchdoc.blocks(want), benchdoc.blocks(got)
    crashes = sorted({int(k.split()[0]) for k, v in w.items() if v.startswith("CRASH")})
    differ = sorted({int(k.split()[0]) for k in w if w.get(k) != g.get(k) and int(k.split()[0]) not in crashes})
    kinds = Counter(k.split()[1] for k in w if w.get(k) != g.get(k) and int(k.split()[0]) not in crashes)
    titles = Counter(w.get(f"{i} title") for i in range(len(cases)))
    print(f"{len(cases)} errors (seed {args.seed}); {len(cases) - len(differ) - len(crashes)} reports the same in title, region, "
          f"plain and colored text, {len(differ)} differ, {len(crashes)} where the Haskell fails")
    print("  titles: " + ", ".join(f"{k} {n}" for k, n in titles.most_common()))
    if kinds:
        print("  differ in: " + ", ".join(f"{k} {n}" for k, n in kinds.most_common()))
    for i in differ[:4]:
        for k in ("title", "region", "plain", "ansi"):
            a, b = w.get(f"{i} {k}"), g.get(f"{i} {k}")
            if a != b:
                first = next((n for n, (x, y) in enumerate(zip(a.split("\n"), (b or "").split("\n"))) if x != y), None)
                print(f"  {i} ({wanted[i]}) {k}, line {first}: haskell {a.split(chr(10))[first or 0]!r}, geng {(b or '').split(chr(10))[first or 0]!r}")
                break
    for i in crashes[:3]:
        print(f"  {i} ({wanted[i]}): the Haskell {next(v for k, v in w.items() if k.startswith(f'{i} ') and v.startswith('CRASH'))}")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
