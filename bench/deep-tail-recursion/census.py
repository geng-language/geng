#!/usr/bin/env python3
"""How often mutual recursion occurs in Geng as written, and in what shape.

    ./census.py dump        # write every source's Core to .harness-work/tail-census
    ./census.py report      # read it back and print the census
    ./census.py report -v   # and every group, with where each call between members is

The pre-M3 gate's survey (`docs/open-items.md`, "Pre-M3 gate"). Three sources
are dumped, each as the wire Core `GENG_DUMP_PROGRAM_IR` writes for every
module a build holds, before the passes and after them:

  corpus    every accept case, as `harness/wire.py` builds it on `geng-hs`,
            which brings `core` and the packages the cases import
  suites    every program `harness/suites.py` builds for node, prebuilds with
            them; the BEAM suites build the same sources
  compiler  the fork's front end, `Main` as `build_front_end.sh` builds it,
            which holds the BEAM backend

A module is counted once however many builds hold it, under its package, which
the dump's file name carries.

A *group* is a set of functions that call one another: a local `letrec` of more
than one member, or a strongly connected set of more than one top-level
definition in one module. Each reference from one member to another member (its
own name included) is classified:

  tail       applied, saturated, in tail position of the member's body
  nontail    applied, saturated, anywhere else
  partial    applied to fewer or more arguments than the member takes
  value      named without being applied

and a group is *all-tail* when every reference between members is `tail`. That
is what the candidate rewrite reaches: one self-recursive function over a
member index, which `Core.Pass.TailCall` makes a loop.
"""

import argparse
import hashlib
import importlib.util
import os
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
HARNESS = REPO / "harness"
FORK = REPO / "compiler"
WORK = REPO / ".harness-work" / "tail-census"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, str(HARNESS))
wire = load("wire", HARNESS / "wire.py")


# --------------------------------------------------------------------------
# dumping


def dump_env(out: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{env.get('PATH', '')}"
    env["GENG_BIN"] = str(FORK / "geng")
    env["GENG_DEP_ERRORS"] = "1"
    env["GENG_DUMP_WIRE"] = str(out)
    env["GENG_DUMP_PROGRAM_IR"] = str(out)
    env["GENG_DUMP_PASSED"] = str(out / "passed")
    return env


def make(project: Path, module: str, out: Path) -> str | None:
    out.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(DEVBOX_BIN / "node"), str(FORK / "app"), "make", module, f"--output={out / 'program'}"],
        cwd=project,
        env=dump_env(out),
        capture_output=True,
        text=True,
        timeout=900,
    )
    if proc.returncode != 0:
        return (proc.stdout + proc.stderr)[-2000:]
    return None


def dump(only: str) -> int:
    failures = []
    if only in ("", "compiler"):
        print("compiler: Main")
        why = make(FORK, "Main", WORK / "compiler" / "Main")
        if why:
            failures.append(f"compiler Main:\n{why}")
    if only in ("", "suites"):
        suites = load("suites", HARNESS / "suites.py")
        for suite in suites.SUITES:
            if suite.kind in ("beam", "geng-test"):
                continue
            builds = [(where, module) for where, module, _ in suite.prebuild]
            builds += [(suite.project, run.module) for run in suite.runs]
            for where, module in builds:
                label = f"{suite.name}-{Path(where).name}-{module}"
                print(f"suites: {label}")
                why = make(REPO / where, module, WORK / "suites" / label)
                if why:
                    failures.append(f"suite {label}:\n{why}")
    if only in ("", "corpus"):
        harness = wire.load_run()
        target = harness.TARGETS["geng-hs"]
        compiler = wire.Compiler(harness, "tail-census")
        for case in harness.load_cases(["accept"]):
            if any(f not in target.features for f in case.requires):
                continue
            print(f"corpus: {case.name}")
            out = WORK / "corpus" / case.name.replace("/", "_")
            out.mkdir(parents=True, exist_ok=True)
            try:
                compiler.dump(case, out)
            except RuntimeError as e:
                failures.append(str(e)[-2000:])
    for f in failures:
        print(f"FAILED {f}")
    return 1 if failures else 0


# --------------------------------------------------------------------------
# reading


@dataclass
class Group:
    kind: str  # "local" or "top"
    source: str  # the population
    package: str
    module: str
    where: str  # the top-level definition holding a local group; the members of a top one
    members: list[str]
    arity: dict[str, int]
    # each member's parameter types, as type-table indices; None for a member
    # that is not a function
    params: dict[str, tuple | None] = field(default_factory=dict)
    # a member under a type or witness abstraction
    polymorphic: bool = False
    refs: Counter = field(default_factory=Counter)
    # (from member, to member, class) for each non-tail reference
    notes: list[tuple[str, str, str]] = field(default_factory=list)

    def all_tail(self) -> bool:
        return set(self.refs) <= {"tail"}

    def cross_tail(self) -> bool:
        """Every call from one member to *another* is a tail call; a member's
        calls to itself may not be."""
        return all(cls == "tail" for a, b, cls in self.notes if a != b)

    def same_signature(self) -> bool:
        """Every member takes the same parameter types, so the rewrite's one
        function takes a member index and those; otherwise it needs a sum type
        of argument tuples, a constructor built on every call."""
        sigs = set(self.params.values())
        return len(sigs) == 1 and None not in sigs

    def instance(self) -> bool:
        """A group the compiler wrote: an instance's table and its methods
        (`m1b-classes.md` D123, D125), which refer to each other as values."""
        return self.kind == "top" and any(m.startswith("$i$") for m in self.members)


class Module:
    def __init__(self, data: dict) -> None:
        self.data = data
        self.strings = data.get("strings", [])
        self.names = data.get("names", [])

    def s(self, i: int) -> str:
        return self.strings[i - 1].decode("utf-8") if isinstance(self.strings[i - 1], bytes) else self.strings[i - 1]

    def qual(self, i: int) -> tuple[str, str, str]:
        q = self.names[i - 1]
        home = q["home"]
        return (self.s(home["package"]), self.s(home["module"]), self.s(q["name"]))

    def name(self) -> tuple[str, str]:
        n = self.data["name"]
        return (self.s(n["package"]), self.s(n["module"]))


NODE_KEYS = (
    "var", "global", "lit", "lam", "app", "let", "letrec", "case", "ctor", "record", "update",
    "access", "array", "prim", "join", "jump", "ty_lam", "ty_app", "wit_lam", "wit_app", "crash",
)


def node(e: dict) -> tuple[str, object]:
    for k in NODE_KEYS:
        if k in e:
            return k, e[k]
    raise ValueError(f"an expression with no node: {sorted(e)}")


def arity_of(e: dict) -> int | None:
    """How many arguments a function value takes, looking through type and
    witness abstraction as D397 does; a witness lambda's binders are
    arguments, since a call names them with `wit_app`."""
    k, v = node(e)
    if k == "ty_lam":
        return arity_of(v["body"])
    if k == "wit_lam":
        return arity_of(v["body"])
    if k == "lam":
        return len(v.get("binders", []))
    return None


def head(e: dict) -> dict:
    """An application's function with type and witness application stripped."""
    k, v = node(e)
    if k in ("ty_app", "wit_app"):
        return head(v["fn"])
    return e


def member_body(e: dict) -> dict:
    k, v = node(e)
    if k in ("ty_lam", "wit_lam"):
        return member_body(v["body"])
    if k == "lam":
        return v["body"]
    return e


class Walker:
    """Classifies every reference to a set of names inside one expression."""

    def __init__(self, mod: Module, is_ref, arity: dict[str, int]) -> None:
        self.mod = mod
        self.is_ref = is_ref  # (kind, value, bound) -> member name or None
        self.arity = arity
        self.found: list[tuple[str, str]] = []  # (member, class)

    def walk(self, e: dict, tail: bool, bound: frozenset) -> None:
        k, v = node(e)
        target = self.is_ref(k, v, bound)
        if target is not None:
            self.found.append((target, "value"))
            return
        if k == "app":
            fn = head(v["fn"])
            fk, fv = node(fn)
            target = self.is_ref(fk, fv, bound)
            args = v.get("args", [])
            if target is not None:
                cls = "partial" if len(args) != self.arity.get(target) else ("tail" if tail else "nontail")
                self.found.append((target, cls))
                # the type and witness applications around it hold no calls of interest
            else:
                self.walk(v["fn"], False, bound)
            for a in args:
                self.walk(a, False, bound)
            return
        if k in ("lam", "wit_lam"):
            inner = bound | {self.mod.s(b["name"]) for b in v.get("binders", [])}
            # a lambda's body is a tail position of the lambda, not of what holds it
            self.walk(v["body"], False, inner)
            return
        if k == "ty_lam":
            self.walk(v["body"], tail, bound)
            return
        if k == "join":
            # A join point is jumped to from tail position only (C15), so its
            # body is in the tail position of what holds it.
            names = frozenset(self.mod.s(b["binder"]["name"]) for b in v.get("binds", []))
            inner = bound | names
            for b in v.get("binds", []):
                params = frozenset(self.mod.s(x["name"]) for x in lam_binders(b["value"]))
                self.walk(member_body(b["value"]), tail, inner | params)
            self.walk(v["body"], tail, inner)
            return
        if k in ("let", "letrec"):
            names = frozenset(self.mod.s(b["binder"]["name"]) for b in v.get("binds", []))
            inner = bound | names
            for b in v.get("binds", []):
                self.walk(b["value"], False, inner if k != "let" else bound)
            self.walk(v["body"], tail, inner)
            return
        if k == "case":
            self.walk(v["scrutinee"], False, bound)
            for alt in v.get("alts", []):
                inner = bound | pattern_names(self.mod, alt["pattern"])
                self.walk(alt["body"], tail, inner)
            if "fallback" in v:
                self.walk(v["fallback"], tail, bound)
            return
        for child in children(k, v):
            self.walk(child, False, bound)


def pattern_names(mod: Module, p: dict) -> frozenset:
    out = set()

    def go(p):
        if "var" in p:
            out.add(mod.s(p["var"]["name"]))
        for key, sub in p.items():
            if isinstance(sub, dict):
                go(sub)
            elif isinstance(sub, list):
                for x in sub:
                    if isinstance(x, dict):
                        go(x)

    go(p)
    return frozenset(out)


def children(k: str, v) -> list[dict]:
    if k in ("var", "global", "lit"):
        return []
    if k == "ctor":
        return v.get("args", [])
    if k == "record":
        return [f["value"] for f in v.get("fields", [])]
    if k == "update":
        return [v["base"]] + [f["value"] for f in v.get("fields", [])]
    if k == "access":
        return [v["base"]]
    if k == "array":
        return v.get("items", [])
    if k == "prim":
        return v.get("args", [])
    if k == "jump":
        return v.get("args", [])
    if k == "ty_app":
        return [v["fn"]]
    if k == "wit_app":
        return [v["fn"]] + v.get("args", [])
    if k == "crash":
        return [v["message"]] if "message" in v else []
    raise ValueError(k)


def every_expr(e: dict):
    """Every sub-expression, with nothing classified: for finding `letrec`s."""
    yield e
    k, v = node(e)
    if k in ("lam", "wit_lam", "ty_lam"):
        yield from every_expr(v["body"])
    elif k == "app":
        yield from every_expr(v["fn"])
        for a in v.get("args", []):
            yield from every_expr(a)
    elif k in ("let", "letrec", "join"):
        for b in v.get("binds", []):
            yield from every_expr(b["value"])
        yield from every_expr(v["body"])
    elif k == "case":
        yield from every_expr(v["scrutinee"])
        for alt in v.get("alts", []):
            yield from every_expr(alt["body"])
        if "fallback" in v:
            yield from every_expr(v["fallback"])
    else:
        for c in children(k, v):
            yield from every_expr(c)


def local_groups(mod: Module, source: str) -> list[Group]:
    package, module = mod.name()
    out = []
    for d in mod.data.get("defs", []):
        top = mod.s(d["binder"]["name"])
        for e in every_expr(d["value"]):
            k, v = node(e)
            if k != "letrec" or len(v.get("binds", [])) < 2:
                continue
            everything = {mod.s(b["binder"]["name"]): b for b in v["binds"]}
            # A letrec is split into its strongly connected parts, as the
            # rewrite would: the specializer puts every copy of a constrained
            # local into the one letrec (D357), and copies do not call each other.
            edges = {n: set() for n in everything}
            for n, b in everything.items():
                for sub in every_expr(b["value"]):
                    sk, sv = node(sub)
                    if sk == "var" and mod.s(sv) in everything:
                        edges[n].add(mod.s(sv))
            for part in sccs(edges):
                if len(part) >= 2:
                    out.append(local_group(mod, source, package, module, top, [(n, everything[n]) for n in sorted(part)]))
    return out


def local_group(mod: Module, source: str, package: str, module: str, top: str, members: list) -> "Group":
    binds = [b for _, b in members]
    names = [n for n, _ in members]
    arity = {n: arity_of(b["value"]) for n, b in zip(names, binds)}
    g = Group("local", source, package, module, top, names, arity)
    g.params = {n: signature(b["value"]) for n, b in zip(names, binds)}
    g.polymorphic = any(is_polymorphic(b["value"]) for b in binds)
    member_set = set(names)

    def is_ref(kind, value, bound, member_set=member_set):
        if kind == "var":
            n = mod.s(value)
            if n in member_set and n not in bound:
                return n
        return None

    for n, b in zip(names, binds):
        w = Walker(mod, is_ref, arity)
        if arity[n] is None:
            w.walk(b["value"], False, frozenset())
        else:
            shadow = frozenset(
                mod.s(x["name"]) for x in lam_binders(b["value"])
            )
            w.walk(member_body(b["value"]), True, shadow)
        for target, cls in w.found:
            g.refs[cls] += 1
            if cls != "tail":
                g.notes.append((n, target, cls))
    return g


def signature(e: dict) -> tuple | None:
    if arity_of(e) is None:
        return None
    return tuple(b.get("type") for b in lam_binders(e))


def is_polymorphic(e: dict) -> bool:
    k, _ = node(e)
    return k in ("ty_lam", "wit_lam")


def lam_binders(e: dict) -> list[dict]:
    k, v = node(e)
    if k == "ty_lam":
        return lam_binders(v["body"])
    if k in ("wit_lam", "lam"):
        inner = lam_binders(v["body"]) if k == "wit_lam" else []
        return v.get("binders", []) + inner
    return []


def top_groups(mod: Module, source: str) -> list[Group]:
    package, module = mod.name()
    defs = {mod.s(d["binder"]["name"]): d for d in mod.data.get("defs", [])}
    edges: dict[str, set[str]] = {n: set() for n in defs}
    for n, d in defs.items():
        for e in every_expr(d["value"]):
            k, v = node(e)
            if k == "global":
                p, m, x = mod.qual(v)
                if (p, m) == (package, module) and x in defs:
                    edges[n].add(x)
    out = []
    for comp in sccs(edges):
        if len(comp) < 2:
            continue
        names = sorted(comp)
        arity = {n: arity_of(defs[n]["value"]) for n in names}
        g = Group("top", source, package, module, ", ".join(names), names, arity)
        g.params = {n: signature(defs[n]["value"]) for n in names}
        g.polymorphic = any(is_polymorphic(defs[n]["value"]) for n in names)
        member_set = set(names)

        def is_ref(kind, value, bound, member_set=member_set):
            if kind == "global":
                p, m, x = mod.qual(value)
                if (p, m) == (package, module) and x in member_set:
                    return x
            return None

        for n in names:
            w = Walker(mod, is_ref, arity)
            if arity[n] is None:
                w.walk(defs[n]["value"], False, frozenset())
            else:
                w.walk(member_body(defs[n]["value"]), True, frozenset())
            for target, cls in w.found:
                g.refs[cls] += 1
                if cls != "tail":
                    g.notes.append((n, target, cls))
        out.append(g)
    return out


def sccs(edges: dict[str, set[str]]) -> list[set[str]]:
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on: set[str] = set()
    out: list[set[str]] = []
    counter = [0]

    def strong(v: str) -> None:
        # iterative Tarjan, since a module's call graph can be deep
        work = [(v, iter(sorted(edges[v])))]
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        while work:
            node_, it = work[-1]
            advanced = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter[0]
                    counter[0] += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(sorted(edges[w]))))
                    advanced = True
                    break
                if w in on:
                    low[node_] = min(low[node_], index[w])
            if advanced:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[node_])
            if low[node_] == index[node_]:
                comp = set()
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.add(w)
                    if w == node_:
                        break
                out.append(comp)

    for v in sorted(edges):
        if v not in index:
            strong(v)
    return out


def population(source: str, package: str) -> str:
    """Where a module's code was written: the program's own, or a package."""
    if package == "app":
        return f"{source} (own code)"
    return package


def report(verbose: bool, passed: bool, only: str = "") -> int:
    schema = wire.parse_schema(wire.SCHEMA)
    seen: dict[str, str] = {}
    groups: list[Group] = []
    instances: list[Group] = []
    modules = Counter()
    for source in ("corpus", "suites", "compiler") if not only else (only,):
        root = WORK / source
        if not root.exists():
            print(f"{root} is missing: run ./census.py dump")
            return 2
        for build in sorted(root.iterdir()):
            where = build / "passed" if passed else build
            for f in sorted(where.glob("*.corepb")):
                data = f.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                package = f.name.split(".", 1)[0]
                # An application's modules are its own; a package's are counted once.
                key = f"{source}/{build.name}/{f.name}" if package == "app" else f.name
                # After the passes a package module can differ between builds,
                # since the specializer copies what each program reaches; the
                # first build's is counted.
                if key in seen:
                    continue
                seen[key] = digest
                mod = Module(wire.decode_file(schema, data, wire.Census()))
                pkg, _ = mod.name()
                pop = population(source, pkg)
                modules[pop] += 1
                for g in local_groups(mod, pop) + top_groups(mod, pop):
                    if g.instance():
                        instances.append(g)
                    else:
                        groups.append(g)

    print(f"# Core {'after the passes' if passed else 'before the passes'}: "
          f"{sum(modules.values())} distinct modules")
    print()
    print(f"{'population':<48} {'modules':>7}  {'local':>5} {'l-tail':>6}  {'top':>4} {'t-tail':>6}")
    by = defaultdict(list)
    for g in groups:
        by[g.source].append(g)
    for pop in sorted(modules, key=lambda p: (-modules[p], p)):
        gs = by.get(pop, [])
        loc = [g for g in gs if g.kind == "local"]
        top = [g for g in gs if g.kind == "top"]
        if not gs and not verbose:
            continue
        print(f"{pop:<48} {modules[pop]:>7}  {len(loc):>5} {sum(g.all_tail() for g in loc):>6}  "
              f"{len(top):>4} {sum(g.all_tail() for g in top):>6}")
    quiet = [p for p in modules if not by.get(p)]
    if not verbose:
        print(f"{'(no group in ' + str(len(quiet)) + ' more populations)':<48} {sum(modules[p] for p in quiet):>7}")
    print()
    loc = [g for g in groups if g.kind == "local"]
    top = [g for g in groups if g.kind == "top"]
    print(f"local groups: {len(loc)}, all-tail {sum(g.all_tail() for g in loc)}, "
          f"tail between members {sum(g.cross_tail() for g in loc)}; "
          f"top-level groups: {len(top)}, all-tail {sum(g.all_tail() for g in top)}, "
          f"tail between members {sum(g.cross_tail() for g in top)}")
    print(f"instance groups (the compiler's, not counted above): {len(instances)}")
    for kind in ("local", "top"):
        reach = [g for g in groups if g.kind == kind and g.cross_tail()]
        print(f"{kind} groups with every call between members in tail position: {len(reach)}; "
              f"same signature {sum(g.same_signature() for g in reach)}, "
              f"polymorphic {sum(g.polymorphic for g in reach)}")
    sizes = Counter(len(g.members) for g in groups)
    print("members per group: " + ", ".join(f"{k}: {v}" for k, v in sorted(sizes.items())))
    refs = Counter()
    for g in groups:
        refs.update({f"{g.kind} {k}": v for k, v in g.refs.items()})
    print("references between members: " + ", ".join(f"{k} {v}" for k, v in sorted(refs.items())))
    if verbose:
        print()
        for g in sorted(groups, key=lambda g: (g.source, g.module, g.where)):
            status = "all-tail" if g.all_tail() else ("tail between members" if g.cross_tail() else "not all-tail")
            ar = ", ".join(f"{m}/{g.arity[m]}" for m in g.members)
            sig = "same signature" if g.same_signature() else "signatures differ"
            poly = ", polymorphic" if g.polymorphic else ""
            print(f"{g.kind:<5} {g.source} {g.module}.{g.where if g.kind == 'local' else ''}  [{ar}]  {status}; {sig}{poly}  {dict(g.refs)}")
            for a, b, cls in g.notes[:6]:
                print(f"        {a} -> {b}: {cls}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["dump", "report"])
    parser.add_argument("--only", default="", choices=["", "corpus", "suites", "compiler"])
    parser.add_argument("--passed", action="store_true", help="count the Core after the passes")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    if args.command == "dump":
        return dump(args.only)
    return report(args.verbose, args.passed, args.only)


if __name__ == "__main__":
    sys.exit(main())
