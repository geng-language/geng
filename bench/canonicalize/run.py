#!/usr/bin/env python3
"""Hold `Geng.Front.Report.Canonicalize` to the Haskell's
`Reporting.Error.Canonicalize` on every constructor of canonicalize's
`Error` (docs/m4-self-host.md §SH60).

    bench/canonicalize/run.py [--seed N] [--each K] [--native] [--coverage]

As `bench/syntax` does for the parser's errors: K random values of each
constructor, each with a random source its regions are inside, written as
Haskell against the compiler's own library and as Geng against the front.
Each program prints every report's title, region, plain text and colored
text, and the two are compared report by report. A field's value is made
from its Haskell type, read by the generator's own reader
(`scripts/front-reports.py`), so that a field added to an error is given
values without a change here."""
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
reports = load("reports", REPO / "scripts" / "front-reports.py")
FAMILY = reports.FAMILIES["canonicalize"]
T, prune = reports.T, reports.prune
WORK = REPO / ".harness-work" / "bench-canonicalize"

LINES = [
    "module Main exposing (..)", "import Dict exposing (Dict)", "type alias Point = { x : Int }", "x = 1",
    "type Maybe a = Just a | Nothing", "view model =", "    Html.text model.name", "update msg model = model",
    "", "日本 = 1", "f : Int -> Int", "f x = x + y", "    when x is", "        Just a -> a", "élan = 2",
]
LOWER = ["x", "foo", "model", "aLongerName", "élan", "日本", "a_b", "update", "view"]
UPPER = ["Main", "Dict", "Maybe", "Html", "Html.Attributes", "Task", "Point", "Σ", "Msg"]
# with those `UnknownOperator` gives advice on
OPS = ["+", "-", "&&", "|>", "<|", "++", "==", "::", "===", "!=", "!==", "**", "%"]
TEXTS = ["", "x", "a b", "value", "src/Main.geng", "日本", "\u202e"]
PACKAGES = ["core", "browser", "gilramir/puritty", "author/project"]


def tuples(t):
    """How many tuples type `t` has in it."""
    t = prune(t)
    if not isinstance(t, T):
        return 0
    return (1 if t.name.startswith("(") and t.name[1:-1].isdigit() else 0) + sum(tuples(a) for a in t.args)


class Values:
    """Random errors, written both ways."""

    def __init__(self, rng):
        self.rng = rng
        geng = reports.geng_ctors(FAMILY.geng_errors)
        data = []
        for path, a, b in FAMILY.error_sources:
            data += reports.haskell_data(path, a, b)
        self.types = {d[2] for d in data}
        aliases = {n: (lambda n=n: T("E." + n)) for n in self.types}
        aliases["PossibleNames"] = lambda: T("PossibleNames")
        # names and strings are both lists of characters to the generator;
        # here a name is written with `Name.fromChars`
        aliases["Name.Name"] = lambda: T("Name")
        aliases["Index.ZeroBased"] = lambda: T("ZeroBased")
        self.ctors = {}
        for d in data:
            for ctor, fields in d[4]:
                _, names, gtypes = geng[ctor]
                fts = [reports.parse_type(toks, {}, aliases, d[1]) for toks in fields]
                self.ctors.setdefault(d[2], []).append((ctor, fts, names, gtypes))

    def region(self, lines):
        """A region as the parser gives one: inside the source, ending
        where it starts or after, and apart from the error's other
        regions, as two places in a program are."""
        for _ in range(50):
            r1 = self.rng.randint(1, len(lines))
            c1 = self.rng.randint(1, len(lines[r1 - 1]) + 1)
            if self.rng.random() < 0.8:
                r2, c2 = r1, self.rng.randint(c1, len(lines[r1 - 1]) + 1)
            else:
                r2 = self.rng.randint(r1, len(lines))
                c2 = self.rng.randint(1 if r2 > r1 else c1, len(lines[r2 - 1]) + 1)
            span = ((r1, c1), (r2, c2))
            if all(span[1] < a or b < span[0] for a, b in self.taken):
                break
        self.taken.append(span)
        return ((f"(A.Region (A.Position {r1} {c1}) (A.Position {r2} {c2}))"),
                f"{{ start = {{ row = {r1}, col = {c1} }}, end = {{ row = {r2}, col = {c2} }} }}")

    def name(self):
        return self.rng.choice(self.rng.choice([LOWER, LOWER, UPPER, UPPER, OPS]))

    def text(self, v, as_name):
        h = benchdoc.haskell_string(v)
        return (f"(Name.fromChars {h})" if as_name else h), benchdoc.geng_string(v)

    def names(self, low=0, high=4, sort=False):
        out = [self.name() for _ in range(self.rng.randint(low, high))]
        return sorted(set(out)) if sort else out

    def listed(self, items, set_=False):
        hs = "[" + ", ".join(h for h, _ in items) + "]"
        return (f"(Set.fromList {hs})" if set_ else hs), "[ " + ", ".join(g for _, g in items) + " ]" if items else "[]"

    def module_name(self):
        pkg, mod = self.rng.choice(PACKAGES), self.rng.choice(UPPER + ["Task.Internal"])
        if mod == "Task.Internal" and self.rng.random() < 0.7:
            # where `Task` is declared, which an extern's report writes as
            # `Task`
            pkg = "core"
        return (f"(ModuleName.Canonical (Pkg.fromUtf8 (Utf8.fromChars {benchdoc.haskell_string(pkg)})) (Name.fromChars {benchdoc.haskell_string(mod)}))",
                f"{{ package = {benchdoc.geng_string(pkg)}, module_ = {benchdoc.geng_string(mod)} }}")

    def one_or_more(self, depth=0):
        if depth > 2 or self.rng.random() < 0.5:
            h, g = self.module_name()
            return f"(OneOrMore.one {h})", f"(One {g})"
        (lh, lg), (rh, rg) = self.one_or_more(depth + 1), self.one_or_more(depth + 1)
        return f"(OneOrMore.more {lh} {rh})", f"(More {{ left = {lg}, right = {rg} }})"

    def possible(self):
        locals_ = self.names(0, 5, sort=True)
        quals = sorted({self.rng.choice(UPPER) for _ in range(self.rng.randint(0, 3))})
        entries = [(q, self.names(0, 4, sort=True)) for q in quals]
        hs_locals = "(Set.fromList [" + ", ".join(self.text(n, True)[0] for n in locals_) + "])"
        hs_quals = "(Map.fromList [" + ", ".join(
            f"({self.text(q, True)[0]}, Set.fromList [" + ", ".join(self.text(n, True)[0] for n in ns) + "])" for q, ns in entries) + "])"
        g_locals = "[ " + ", ".join(benchdoc.geng_string(n) for n in locals_) + " ]" if locals_ else "[]"
        g_quals = "[ " + ", ".join(
            f"{{ key = {benchdoc.geng_string(q)}, value = " + ("[ " + ", ".join(benchdoc.geng_string(n) for n in ns) + " ]" if ns else "[]") + " }"
            for q, ns in entries) + " ]" if entries else "[]"
        return f"(Err.PossibleNames {hs_locals} {hs_quals})", f"{{ locals = {g_locals}, quals = {g_quals} }}"

    # types inside an error: written as each AST has them

    def src_type(self, lines, depth=0):
        rh, rg = self.region(lines)
        k = self.rng.choice(["var", "type", "qual", "lambda", "record", "parens"] if depth < 3 else ["var", "type"])
        if k == "var":
            h, g = self.text(self.rng.choice(LOWER[:4]), True)
            node = (f"(Src.TVar {h})", f"(Src.TVar {g})")
        elif k in ("type", "qual"):
            args = [self.src_type(lines, depth + 1) for _ in range(self.rng.randint(0, 2))]
            nh, ng = self.text(self.rng.choice(["Maybe", "Int", "Dict", "Point"]), True)
            ah = "[" + ", ".join(f"([], {h})" for h, _ in args) + "]"
            ag = "[ " + ", ".join(g for _, g in args) + " ]" if args else "[]"
            if k == "type":
                node = (f"(Src.TType {rh} {nh} {ah})", f"(Src.TType {{ region = {rg}, name = {ng}, args = {ag} }})")
            else:
                qh, qg = self.text(self.rng.choice(["Dict", "Html.Attributes"]), True)
                node = (f"(Src.TTypeQual {rh} {qh} {nh} {ah})",
                        f"(Src.TTypeQual {{ region = {rg}, qualifier = {qg}, name = {ng}, args = {ag} }})")
        elif k == "lambda":
            (ah, ag), (bh, bg) = self.src_type(lines, depth + 1), self.src_type(lines, depth + 1)
            node = (f"(Src.TLambda {ah} {bh} (SC.TLambdaComments [] []))", f"(Src.TLambda {{ argument = {ag}, result = {bg} }})")
        elif k == "record":
            fields = []
            for n in sorted(set(self.names(0, 3)) & set(LOWER)) or []:
                fh, fg = self.region(lines)
                th, tg = self.src_type(lines, depth + 1)
                nh, ng = self.text(n, True)
                fields.append((f"(A.At {fh} {nh}, {th}, SC.RecordFieldComments [] [] [] [])",
                               f"{{ name = {{ region = {fg}, value = {ng} }}, type_ = {tg} }}"))
            ext = self.rng.random() < 0.3
            eh, eg = self.region(lines)
            xh, xg = self.text("r", True)
            node = ("(Src.TRecord [" + ", ".join(h for h, _ in fields) + "] "
                    + (f"(Just (A.At {eh} {xh}, SC.UpdateComments [] []))" if ext else "Nothing") + ")",
                    "(Src.TRecord { fields = " + ("[ " + ", ".join(g for _, g in fields) + " ]" if fields else "[]")
                    + ", extension = " + (f"Just {{ region = {eg}, value = {xg} }}" if ext else "Nothing") + " })")
        else:
            ih, ig = self.src_type(lines, depth + 1)
            node = (f"(Src.TParens {ih} (SC.TParensComments [] []))", f"(Src.TParens {ig})")
        return f"(A.At {rh} {node[0]})", f"{{ region = {rg}, value = {node[1]} }}"

    def can_type(self, depth=0):
        k = self.rng.choice(["var", "type", "lambda", "record", "alias"] if depth < 3 else ["var", "type"])
        if k == "var":
            h, g = self.text(self.rng.choice(LOWER[:4]), True)
            return f"(Can.TVar {h})", f"(Can.TVar {g})"
        if k in ("type", "alias"):
            mh, mg = self.module_name()
            nh, ng = self.text(self.rng.choice(["Task", "Maybe", "Int", "Point"]), True)
            args = [self.can_type(depth + 1) for _ in range(self.rng.randint(0, 2))]
            if k == "type":
                return (f"(Can.TType {mh} {nh} [" + ", ".join(h for h, _ in args) + "])",
                        f"(Can.TType {{ home = {mg}, name = {ng}, args = " + ("[ " + ", ".join(g for _, g in args) + " ]" if args else "[]") + " })")
            named = [(self.text(LOWER[i], True), a) for i, a in enumerate(args)]
            bh, bg = self.can_type(depth + 1)
            return (f"(Can.TAlias {mh} {nh} [" + ", ".join(f"({n[0]}, {a[0]})" for n, a in named) + f"] (Can.Holey False {bh}))",
                    f"(Can.TAlias {{ home = {mg}, name = {ng}, args = "
                    + ("[ " + ", ".join(f"{{ name = {n[1]}, type_ = {a[1]} }}" for n, a in named) + " ]" if named else "[]")
                    + f", aliasType = Can.Holey {{ nominal = False, type_ = {bg} }} }})")
        if k == "lambda":
            (ah, ag), (bh, bg) = self.can_type(depth + 1), self.can_type(depth + 1)
            return f"(Can.TLambda {ah} {bh})", f"(Can.TLambda {{ argument = {ag}, result = {bg} }})"
        fields = sorted(set(self.rng.sample(LOWER, self.rng.randint(0, 3))))
        orders = list(range(len(fields)))
        self.rng.shuffle(orders)
        if self.rng.random() < 0.3:
            orders = [0] * len(fields)
        types = [self.can_type(depth + 1) for _ in fields]
        ext = self.rng.random() < 0.3
        return ("(Can.TRecord (Map.fromList [" + ", ".join(f"({self.text(f, True)[0]}, Can.FieldType {o} {t[0]})" for f, o, t in zip(fields, orders, types))
                + "]) " + ("(Just (Name.fromChars \"r\"))" if ext else "Nothing") + ")",
                "(Can.TRecord { fields = " + ("[ " + ", ".join(f"{{ key = {benchdoc.geng_string(f)}, value = {{ order = {o}, type_ = {t[1]} }} }}"
                                                              for f, o, t in zip(fields, orders, types)) + " ]" if fields else "[]")
                + ", extension = " + ("Just \"r\"" if ext else "Nothing") + " })")

    def core_type(self, depth=0):
        k = self.rng.choice(["var", "con", "fun", "record", "named"] if depth < 3 else ["var", "con"])
        if k == "var":
            h, g = self.text(self.rng.choice(LOWER[:4]), True)
            return f"(Core.TVar {h})", f"(Extern.TVar {g})"
        if k == "con":
            mh, mg = self.module_name()
            nh, ng = self.text(self.rng.choice(["Task", "Maybe", "Int", "Point"]), True)
            args = [self.core_type(depth + 1) for _ in range(self.rng.randint(0, 2))]
            return (f"(Core.TCon (Core.QualName {mh} {nh}) [" + ", ".join(h for h, _ in args) + "])",
                    f"(Extern.TCon {{ home = {mg}, name = {ng}, args = " + ("[ " + ", ".join(g for _, g in args) + " ]" if args else "[]") + " })")
        if k == "fun":
            args = [self.core_type(depth + 1) for _ in range(self.rng.randint(1, 3))]
            rh, rg = self.core_type(depth + 1)
            return (f"(Core.TFun [" + ", ".join(h for h, _ in args) + f"] {rh})",
                    "(Extern.TFun { args = [ " + ", ".join(g for _, g in args) + f" ], result = {rg} }})")
        fields = sorted(set(self.rng.sample(LOWER, self.rng.randint(0, 3))))
        types = [self.core_type(depth + 1) for _ in fields]
        fh = "[" + ", ".join(f"({self.text(f, True)[0]}, {t[0]})" for f, t in zip(fields, types)) + "]"
        fg = "[ " + ", ".join(f"{{ name = {benchdoc.geng_string(f)}, type_ = {t[1]} }}" for f, t in zip(fields, types)) + " ]" if fields else "[]"
        if k == "named":
            mh, mg = self.module_name()
            return (f"(Core.namedRecord (Core.QualName {mh} (Name.fromChars \"Point\")) {fh})",
                    f"(Extern.TRecord {{ fields = {fg}, row = Nothing, alias = Just {{ home = {mg}, name = \"Point\" }} }})")
        ext = self.rng.random() < 0.3
        return (f"(Core.TRecord {fh} " + ("(Just (Name.fromChars \"r\"))" if ext else "Nothing") + ")",
                f"(Extern.TRecord {{ fields = {fg}, row = " + ("Just \"r\"" if ext else "Nothing") + ", alias = Nothing })")

    def value(self, t, lines, records):
        """A value of Haskell type `t`, both ways; `records` the names the
        Geng's records have, in the order its declaration writes them."""
        t = prune(t)
        rng = self.rng
        n = t.name
        if n == "Region":
            return self.region(lines)
        if n == "Name":
            return self.text(self.name(), True)
        if n == "[]" and isinstance(prune(t.args[0]), T) and prune(t.args[0]).name == "Char":
            return self.text(rng.choice(TEXTS), False)
        if n == "[]":
            # each element's records are the same ones of the declaration
            k = tuples(t.args[0])
            mine, records[:] = records[:k], records[k:]
            items = [self.value(t.args[0], lines, list(mine)) for _ in range(rng.choice([0, 1, 1, 2, 3, 4]))]
            return self.listed(items)
        if n == "Set":
            items = sorted(set(self.names(0, 4)))
            return self.listed([self.text(x, True) for x in items], set_=True)
        if n == "Maybe":
            if rng.random() < 0.5:
                return "Nothing", "Nothing"
            h, g = self.text(rng.choice(UPPER), True) if prune(t.args[0]).name == "Name" else self.value(t.args[0], lines, records)
            return f"(Just {h})", f"(Just {g})"
        if n == "Int":
            v = rng.choice([0, 1, 1, 2, 2, 3, 4, 5, 10])
            return str(v), str(v)
        if n == "Integer":
            v = str(rng.choice([0, 1, 7, 2048, 65536, 65537, 3000000000, 10**24]))
            return v, f'"{v}"'
        if n == "ZeroBased":
            v = rng.choice([0, 1, 2, 3, 5])
            return "(" + "Index.next (" * v + "Index.first" + ")" * v + ")", str(v)
        if n == "Bool":
            v = rng.choice(["True", "False"])
            return v, v
        if n == "ModuleName":
            return self.module_name()
        if n == "OneOrMore":
            return self.one_or_more()
        if n == "PossibleNames":
            return self.possible()
        if n == "Located":
            rh, rg = self.region(lines)
            nh, ng = self.text(self.name(), True)
            return f"(A.At {rh} {nh})", f"{{ region = {rg}, value = {ng} }}"
        if n == "SrcType":
            return self.src_type(lines)
        if n == "CanType":
            return self.can_type()
        if n == "ExternProblem":
            k = rng.choice(["DoesNotCross", "UnitArgument", "FunctionPosition", "NeverPosition"])
            if k in ("UnitArgument", "NeverPosition"):
                return f"Extern.{k}", f"Extern.{k}"
            h, g = self.core_type()
            return f"(Extern.{k} {h})", f"(Extern.{k} {g})"
        if n.startswith("(") or n.startswith("rec:"):
            names = records.pop(0)
            parts = [self.value(a, lines, records) for a in t.args]
            return ("(" + ", ".join(h for h, _ in parts) + ")",
                    "{ " + ", ".join(f"{k} = {g}" for k, (_, g) in zip(names, parts)) + " }")
        if n.startswith("E."):
            return self.error(n[2:], lines)
        sys.exit(f"no values of a {n}")

    def error(self, type_, lines, ctor=None):
        options = self.ctors[type_]
        c = ctor or self.rng.choice(options)
        name, fts, names, gtypes = c
        hs, gg = [], []
        for ft, gt in zip(fts, gtypes):
            records = [r for r in reports.geng_records(gt) if r != ["key", "value"]]
            h, g = self.value(ft, lines, records)
            hs.append(h)
            gg.append(g)
        hs_ctor = "Err." + name
        h = hs_ctor if not hs else "(" + " ".join([hs_ctor] + hs) + ")"
        if not gg:
            g = "E." + name
        elif names == [""]:
            g = f"(E.{name} {gg[0]})"
        else:
            g = f"(E.{name} {{ " + ", ".join(f"{k} = {v}" for k, v in zip(names, gg)) + " })"
        return h, g

    def case(self, ctor):
        while True:
            lines = [self.rng.choice(LINES) for _ in range(self.rng.randint(1, 8))]
            self.taken = []
            h, g = self.error("Error", lines, ctor)
            # canonicalize finds an alias's variables messed up only when one
            # is unused or unbound
            if ctor[0] != "TypeVarsMessedUpInAlias" or "bindings = [], bindings2 = []" not in g:
                return "\n".join(lines) + "\n", h, g


HASKELL_MAIN = syntax.HASKELL_MAIN.replace(
    "import Reporting.Error.Syntax qualified as S", "import Reporting.Error.Canonicalize qualified as S")
GENG_MAIN = syntax.GENG_MAIN.replace("Geng.Front.Report.Syntax as Syntax", "Geng.Front.Report.Canonicalize as Syntax")


def write_programs(cases):
    hs, gg = WORK / "hs", WORK / "geng"
    for d in (hs, gg / "src"):
        d.mkdir(parents=True, exist_ok=True)
    (hs / "Main.hs").write_text(HASKELL_MAIN)
    items = ",\n    ".join(f"({benchdoc.haskell_string(src)}, {h})" for src, h, _ in cases)
    (hs / "Values.hs").write_text(
        "module Values (values) where\n\n"
        "import AST.Canonical qualified as Can\nimport AST.Source qualified as Src\nimport AST.SourceComments qualified as SC\n"
        "import Core.AST qualified as Core\nimport Core.Extern qualified as Extern\nimport Data.Map qualified as Map\n"
        "import Data.Index qualified as Index\nimport Data.Name qualified as Name\nimport Data.OneOrMore qualified as OneOrMore\nimport Data.Set qualified as Set\n"
        "import Data.Utf8 qualified as Utf8\nimport Gren.ModuleName qualified as ModuleName\nimport Gren.Package qualified as Pkg\n"
        "import Reporting.Annotation qualified as A\nimport Reporting.Error.Canonicalize qualified as Err\n\n"
        f"values :: [(String, Err.Error)]\nvalues =\n  [ {items}\n  ]\n"
    )
    (gg / "src" / "Main.geng").write_text(GENG_MAIN)
    items = "\n    , ".join(f"{{ source = {benchdoc.geng_string(src)}, error = {g} }}" for src, _, g in cases)
    (gg / "src" / "Values.geng").write_text(
        "module Values exposing (Error, values)\n\nimport Geng.Front.Canonical as Can\n"
        "import Geng.Front.Canonicalize.Error as E\nimport Geng.Front.Canonicalize.Extern as Extern\n"
        "import Geng.Front.Result exposing (OneOrMore(..))\nimport Geng.Front.Src as Src\n\n\n"
        "type alias Error =\n    E.Error\n\n\n"
        f"values : Array {{ source : String, error : E.Error }}\nvalues =\n    [ {items}\n    ]\n"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--each", type=int, default=60, help="values for each constructor")
    ap.add_argument("--native", action="store_true")
    ap.add_argument("--coverage", action="store_true", help="measure what the values reach of the Haskell's reports")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    vals = Values(rng)
    cases, wanted = [], []
    for c in sorted(vals.ctors["Error"], key=lambda c: c[0]):
        for _ in range(args.each):
            cases.append(vals.case(c))
            wanted.append(c[0])
    WORK.mkdir(parents=True, exist_ok=True)
    benchdoc.WORK = WORK
    syntax.WORK = WORK
    syntax.FAMILY = FAMILY
    write_programs(cases)
    (WORK / "reports.tix").unlink(missing_ok=True)
    want = benchdoc.sh([str(syntax.build_haskell(args.coverage, "Canonicalize.hs"))], WORK).stdout.decode()
    if args.coverage:
        done = subprocess.run(["devbox", "run", "--", "hpc", "report", str(WORK / "reports.tix"), "--hpcdir", str(WORK / "hs" / "hpc"),
                               "--include=Reporting.Error.Canonicalize"], cwd=REPO / "compiler", capture_output=True, text=True)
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
    ctors = Counter(wanted[i] for i in differ)
    print(f"{len(cases)} errors (seed {args.seed}), {args.each} for each of {len(set(wanted))} constructors; "
          f"{len(cases) - len(differ) - len(crashes)} reports the same in title, region, plain and colored text, "
          f"{len(differ)} differ, {len(crashes)} where the Haskell fails")
    if kinds:
        print("  differ in: " + ", ".join(f"{k} {n}" for k, n in kinds.most_common()))
        print("  constructors: " + ", ".join(f"{k} {n}" for k, n in ctors.most_common(15)))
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
