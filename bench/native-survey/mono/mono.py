#!/usr/bin/env python3
"""What full monomorphization would make of a program, measured on its Core.

    ./mono.py BUILD...          # each a directory of a build's passed .corepb
    ./mono.py -v BUILD          # and every residue, and the most-copied definitions

The M3 survey (`docs/m3-native.md`). R2 gives native no uniform boxed
representation, so every polymorphic definition a program reaches is copied
once per type it is used at. The specializer that exists copies only
definitions a witness rides on (D126); nothing builds `ETyLam`/`ETyApp`. What
Core does carry is a type on every node (C2), so a use of a polymorphic global
says at what type it is used, and matching the definition's type against it
gives the instantiation. This walks a program from `main` doing exactly that,
without writing anything, and counts:

  copies      (definition, instantiation) pairs reached, against the distinct
              definitions reached: the code-size factor
  nodes       expression nodes in every copy, against every definition once
  layouts     distinct closed record types and datatype instantiations
  residue     nodes whose type is still open once every enclosing
              instantiation is applied, each classified by where it starts

A residue is a type variable nothing determines: `[]` never given an element,
`Nothing` never inspected, a phantom parameter. On JavaScript and the BEAM it
costs nothing; natively it has no layout, and a backend must choose one.
"""

import importlib.util
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("wire", REPO / "harness" / "wire.py")
wire = importlib.util.module_from_spec(spec)
sys.modules["wire"] = wire
spec.loader.exec_module(wire)
SCHEMA = wire.parse_schema(REPO / "schema" / "geng" / "core" / "v7.proto")

NODES = ("var", "global", "lit", "lam", "app", "let", "letrec", "case", "ctor", "record", "update",
         "access", "array", "prim", "join", "jump", "ty_lam", "ty_app", "wit_lam", "wit_app", "crash")


def node(e):
    for k in NODES:
        if k in e:
            return k, e[k]
    raise ValueError(sorted(e))


# ---------------------------------------------------------------- types
# ('v', name) | ('c', qual, args) | ('f', args, res) | ('r', fields, row) | ('A', vars, body)


class Mod:
    def __init__(self, data):
        self.d = data
        self.strings = data.get("strings", [])
        self.names = data.get("names", [])
        self.types = data.get("types", [])
        self.tmemo = {}
        n = data["name"]
        self.pkg, self.mod = self.s(n["package"]), self.s(n["module"])

    def s(self, i):
        x = self.strings[i - 1]
        return x.decode() if isinstance(x, bytes) else x

    def q(self, i):
        n = self.names[i - 1]
        return (self.s(n["home"]["package"]), self.s(n["home"]["module"]), self.s(n["name"]))

    def t(self, i):
        if i in self.tmemo:
            return self.tmemo[i]
        raw = self.types[i - 1]
        if "var" in raw:
            r = ("v", self.s(raw["var"]))
        elif "con" in raw:
            c = raw["con"]
            r = ("c", self.q(c["name"]), tuple(self.t(a) for a in c.get("args", [])))
        elif "fun" in raw:
            f = raw["fun"]
            r = ("f", tuple(self.t(a) for a in f.get("args", [])), self.t(f["result"]))
        elif "record" in raw:
            rec = raw["record"]
            fields = tuple((self.s(x["field"]), self.t(x["type"])) for x in rec.get("fields", []))
            r = ("r", fields, self.s(rec["row"]) if "row" in rec else None)
        elif "forall" in raw:
            fa = raw["forall"]
            r = ("A", tuple(self.s(v) for v in fa.get("vars", [])), self.t(fa["body"]))
        else:
            raise ValueError(raw)
        self.tmemo[i] = r
        return r


def norm(t):
    """C3's maximal collapse, again after a substitution: `(a, b -> value)`
    at `value = (c -> d)` is `(a, b, c -> d)`, and the census compares types
    structurally."""
    k = t[0]
    if k == "f":
        args, res = flat(t)
        return ("f", tuple(norm(a) for a in args), norm(res))
    if k == "c":
        return ("c", t[1], tuple(norm(a) for a in t[2]))
    if k == "r":
        return ("r", tuple((n, norm(x)) for n, x in t[1]), t[2])
    if k == "A":
        return ("A", t[1], norm(t[2]))
    return t


def free(t, out=None):
    out = set() if out is None else out
    k = t[0]
    if k == "v":
        out.add(t[1])
    elif k == "c":
        for a in t[2]:
            free(a, out)
    elif k == "f":
        for a in t[1]:
            free(a, out)
        free(t[2], out)
    elif k == "r":
        for _, x in t[1]:
            free(x, out)
        if t[2] is not None:
            out.add(t[2])
    elif k == "A":
        inner = free(t[2])
        out |= inner - set(t[1])
    return out


def apply(s, t):
    return norm(apply1(s, t)) if s else t


def apply1(s, t):
    k = t[0]
    if k == "v":
        return s.get(t[1], t)
    if k == "c":
        return ("c", t[1], tuple(apply1(s, a) for a in t[2]))
    if k == "f":
        return ("f", tuple(apply1(s, a) for a in t[1]), apply1(s, t[2]))
    if k == "r":
        fields = tuple((n, apply1(s, x)) for n, x in t[1])
        row = t[2]
        if row is not None and row in s:
            ext = s[row]
            if ext[0] == "r":
                merged = dict(fields)
                merged.update(dict(ext[1]))
                return ("r", tuple(sorted(merged.items())), ext[2])
            if ext[0] == "v":
                return ("r", fields, ext[1])
        return ("r", fields, row)
    if k == "A":
        inner = {v: x for v, x in s.items() if v not in t[1]}
        return ("A", t[1], apply1(inner, t[2]))
    raise ValueError(t)


class Mismatch(Exception):
    pass


def match(p, t, vars_, s):
    """Bind `vars_` in pattern `p` so that it equals `t`; `t` may be open."""
    k = p[0]
    if k == "v" and p[1] in vars_:
        if p[1] in s:
            if s[p[1]] != t:
                # an open target can differ only in its own variables; keep the first
                if not free(t) and not free(s[p[1]]):
                    raise Mismatch((p, t))
            return
        s[p[1]] = t
        return
    if k == "v":
        return
    if t[0] == "v":
        return  # an open target says nothing here
    if k != t[0]:
        raise Mismatch((p, t))
    if k == "c":
        if p[1] != t[1] or len(p[2]) != len(t[2]):
            raise Mismatch((p, t))
        for a, b in zip(p[2], t[2]):
            match(a, b, vars_, s)
    elif k == "f":
        # A use site's function type need not be in the definition's arity
        # shape (`Task.mapError`'s `composeL` is used at `(a, b) -> (c -> d)`
        # where it is declared `(a, b, c) -> d`), so arrows are flattened first.
        pa, pr = flat(p)
        ta, tr = flat(t)
        n = min(len(pa), len(ta))
        for a, b in zip(pa[:n], ta[:n]):
            match(a, b, vars_, s)
        if len(pa) == len(ta):
            match(pr, tr, vars_, s)
        elif len(pa) > len(ta):
            match(("f", tuple(pa[n:]), pr), tr, vars_, s)
        else:
            match(pr, ("f", tuple(ta[n:]), tr), vars_, s)
    elif k == "r":
        tf = dict(t[1])
        for n, x in p[1]:
            if n in tf:
                match(x, tf[n], vars_, s)
        if p[2] is not None and p[2] in vars_:
            rest = tuple((n, x) for n, x in t[1] if n not in dict(p[1]))
            s.setdefault(p[2], ("r", rest, t[2]))


SCALAR = {
    "Int": "I4", "UInt32": "I4", "Int32": "I4", "Char": "I4",
    "Int64": "I8", "UInt64": "I8",
    "Int16": "I2", "UInt16": "I2", "Int8": "I1", "UInt8": "I1",
    "Float": "F8", "Float32": "F4",
}


def shape(t, enums):
    """What a type variable's instantiation means to code that only moves the
    value: its size and register class. Every other value is a pointer (R2
    as the spike built it: a record, a datatype with a field, a closure, a
    string, an array), and pointers stay apart from `Int64` so that a precise
    collector could still be given a pointer map (DESIGN.md §4.3c)."""
    if t[0] == "c" and t[1][0] == "core" and t[1][1] in ("Basics", "Char") and t[1][2] in SCALAR:
        return SCALAR[t[1][2]]
    if t[0] == "c" and t[1] in enums:
        return "I4"
    if t[0] == "r" and not t[1] and t[2] is None:
        return "U"
    if t[0] == "v":
        return "?"
    return "P"


def layout(t, enums):
    if t[0] == "r":
        return ("R", tuple((n, shape(x, enums)) for n, x in t[1]), t[2])
    return shape(t, enums)


def row_vars(t, out=None):
    out = set() if out is None else out
    if t[0] == "r" and t[2] is not None:
        out.add(t[2])
    for c in children_t(t):
        row_vars(c, out)
    return out


def flat(t):
    args = []
    while t[0] == "f":
        args.extend(t[1])
        t = t[2]
    return args, t


def show(t):
    k = t[0]
    if k == "v":
        return t[1]
    if k == "c":
        n = t[1][1].split(".")[-1] + "." + t[1][2] if False else t[1][2]
        return n if not t[2] else "(" + " ".join([n] + [show(a) for a in t[2]]) + ")"
    if k == "f":
        return "(" + ", ".join(show(a) for a in t[1]) + " -> " + show(t[2]) + ")"
    if k == "r":
        body = ", ".join(f"{n} : {show(x)}" for n, x in t[1])
        return "{ " + (t[2] + " | " if t[2] else "") + body + " }"
    return "forall " + " ".join(t[1]) + ". " + show(t[2])


# ---------------------------------------------------------------- the walk


class Program:
    def __init__(self, build: Path):
        self.defs = {}  # qual -> (mod, bind)
        self.datas = set()
        self.enums = set()
        self.mods = []
        for f in sorted(build.glob("*.corepb")):
            m = Mod(wire.decode_file(SCHEMA, f.read_bytes(), wire.Census()))
            self.mods.append(m)
            for b in m.d.get("defs", []):
                self.defs[(m.pkg, m.mod, m.s(b["binder"]["name"]))] = (m, b)
            for dd in m.d.get("data_decls", []):
                self.datas.add((m.pkg, m.mod, m.s(dd["name"])))
                if all(not c.get("fields") for c in dd.get("ctors", [])):
                    self.enums.add((m.pkg, m.mod, m.s(dd["name"])))
        self.done = set()
        self.queue = []
        self.copies = Counter()  # qual -> instantiations
        self.shapes = set()  # (qual, shape of each type argument)
        self.def_nodes = {}
        self.nodes_mono = 0
        self.nodes_once = 0
        self.seen_defs = set()
        self.records = set()
        self.dataInst = set()
        self.residue = Counter()
        self.residue_where = defaultdict(set)
        self.open_insts = Counter()
        self.unknown = Counter()
        self.mismatch = []
        self.local_copies = 0
        self.local_generic = 0

    def roots(self):
        mains = [q for q in self.defs if q[0] == "app" and q[2] == "main"]
        return mains or [q for q in self.defs if q[0] == "app"]

    def run(self):
        for q in self.roots():
            self.enqueue(q, ())
        while self.queue:
            q, inst = self.queue.pop()
            self.instantiate(q, inst)

    def enqueue(self, q, inst):
        key = (q, inst)
        if key not in self.done:
            self.done.add(key)
            self.queue.append(key)

    def instantiate(self, q, inst):
        m, b = self.defs[q]
        self.copies[q] += 1
        # A row variable fixes the offsets of the fields around it, so it is
        # keyed by the record's layout (each field's name and shape), where an
        # ordinary variable bound to a record is only a pointer.
        rows = row_vars(m.t(b["binder"]["type"]))
        self.shapes.add((q, tuple(
            (v, layout(t, self.enums) if v in rows else shape(t, self.enums)) for v, t in inst)))
        subst = dict(inst)
        closed = not any(free(t) for _, t in inst)
        count_once = q not in self.seen_defs
        self.seen_defs.add(q)
        self.cur = q
        before = self.nodes_mono
        self.walk(m, b["value"], subst, {}, closed, count_once)
        self.def_nodes.setdefault(q, self.nodes_mono - before)

    def note_type(self, t, closed, where):
        if t[0] == "r" and not free(t):
            self.records.add(t)
        if t[0] == "c" and t[2] and t[1] in self.datas and not free(t):
            self.dataInst.add(t)
        for sub in children_t(t):
            self.note_type(sub, closed, where)

    def walk(self, m, e, s, env, closed, once, generic=frozenset()):
        k, v = node(e)
        t = apply(s, m.t(e["type"]))
        self.nodes_mono += 1
        if once:
            self.nodes_once += 1
        fv = free(t) - generic
        if fv and closed:
            self.residue[k] += 1
            self.residue_where[(self.cur, k)].add(show(t))
        self.note_type(t, closed, k)
        if k == "global":
            q = m.q(v)
            if q not in self.defs:
                self.unknown[q] += 1
                return
            dm, db = self.defs[q]
            bt = dm.t(db["binder"]["type"])
            if bt[0] != "A" and free(bt):
                # a top-level type's variables are quantified without a TForall
                bt = ("A", tuple(sorted(free(bt))), bt)
            if bt[0] == "A" and bt[1]:
                sub = {}
                try:
                    match(bt[2], t, set(bt[1]), sub)
                except Mismatch as x:
                    self.mismatch.append((self.cur, q, show(bt), show(t)))
                inst = tuple(sorted((vv, sub.get(vv, ("v", "?" + vv))) for vv in bt[1]))
                if any(free(x) for _, x in inst) and closed:
                    self.open_insts[q] += 1
                self.enqueue(q, inst)
            else:
                self.enqueue(q, ())
            return
        if k == "var":
            loc = env.get(m.s(v))
            if loc is not None:
                self.use_local(loc, t, closed)
            return
        if k in ("let", "letrec", "join"):
            inner = dict(env)
            pending = []
            for bd in v.get("binds", []):
                name = m.s(bd["binder"]["name"])
                bt = apply(s, m.t(bd["binder"]["type"]))
                if bt[0] != "A" and k != "join" and closed and free(bt):
                    # Core leaves a local binder unquantified too: under a closed
                    # instantiation, what is still free in its type is what it
                    # generalizes over (or nothing determines, which its uses show)
                    bt = ("A", tuple(sorted(free(bt))), bt)
                if bt[0] == "A" and bt[1] and k != "join":
                    inner[name] = Local(m, bd, bt, s)
                    self.local_generic += 1
                else:
                    inner.pop(name, None)
                    pending.append(bd)
            for bd in v.get("binds", []):
                if k == "letrec" or k == "join":
                    bd_env = inner
                else:
                    bd_env = env
                name = m.s(bd["binder"]["name"])
                if bd in pending:
                    self.walk(m, bd["value"], s, bd_env, closed, once, generic)
                else:
                    inner[name].env = bd_env
                    inner[name].once = once
            self.walk(m, v["body"], s, inner, closed, once, generic)
            return
        if k == "lam" or k == "wit_lam":
            inner = dict(env)
            for b in v.get("binders", []):
                inner.pop(m.s(b["name"]), None)
            self.walk(m, v["body"], s, inner, closed, once, generic)
            return
        if k == "case":
            self.walk(m, v["scrutinee"], s, env, closed, once, generic)
            for alt in v.get("alts", []):
                inner = dict(env)
                for n in pattern_names(m, alt["pattern"]):
                    inner.pop(n, None)
                self.walk(m, alt["body"], s, inner, closed, once, generic)
            if "fallback" in v:
                self.walk(m, v["fallback"], s, env, closed, once, generic)
            return
        if k == "app":
            self.walk(m, v["fn"], s, env, closed, once, generic)
            for a in v.get("args", []):
                self.walk(m, a, s, env, closed, once, generic)
            return
        for c in children(k, v):
            self.walk(m, c, s, env, closed, once, generic)

    def use_local(self, loc, t, closed):
        sub = {}
        try:
            match(loc.bt[2], t, set(loc.bt[1]), sub)
        except Mismatch:
            self.mismatch.append((self.cur, "local", show(loc.bt), show(t)))
        inst = tuple(sorted((vv, sub.get(vv, ("v", "?" + vv))) for vv in loc.bt[1]))
        key = inst
        if key in loc.done:
            return
        loc.done.add(key)
        self.local_copies += 1
        s2 = dict(loc.s)
        s2.update(dict(inst))
        once = loc.once and len(loc.done) == 1
        self.walk(loc.m, loc.bd["value"], s2, loc.env, closed and not any(free(x) for _, x in inst), once)


class Local:
    def __init__(self, m, bd, bt, s):
        self.m, self.bd, self.bt, self.s = m, bd, bt, s
        self.env = {}
        self.once = False
        self.done = set()


def children_t(t):
    k = t[0]
    if k == "c":
        return t[2]
    if k == "f":
        return t[1] + (t[2],)
    if k == "r":
        return tuple(x for _, x in t[1])
    if k == "A":
        return (t[2],)
    return ()


def pattern_names(m, p):
    out = set()

    def go(p):
        if isinstance(p, dict):
            if "var" in p and isinstance(p["var"], dict) and "name" in p["var"]:
                out.add(m.s(p["var"]["name"]))
            for x in p.values():
                go(x)
        elif isinstance(p, list):
            for x in p:
                go(x)

    go(p)
    return out


def children(k, v):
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
    if k in ("array",):
        return v.get("items", [])
    if k in ("prim", "jump"):
        return v.get("args", [])
    if k == "ty_app":
        return [v["fn"]]
    if k == "ty_lam":
        return [v["body"]]
    if k == "wit_app":
        return [v["fn"]] + v.get("args", [])
    if k == "crash":
        return [v["message"]] if "message" in v else []
    raise ValueError(k)


def main(argv):
    verbose = "-v" in argv
    builds = [Path(a) for a in argv if a != "-v"]
    print(f"{'build':<44} {'defs':>5} {'copies':>6} {'×':>5} {'nodes1':>7} {'nodesN':>7} {'×':>5} "
          f"{'recs':>4} {'data':>4} {'resid':>5} {'openI':>5} {'mism':>4} {'loc':>4} {'shape':>6} {'×':>5} {'nodesS':>7} {'×':>5}")
    tot = Counter()
    for b in builds:
        p = Program(b)
        p.run()
        defs = len(p.seen_defs)
        copies = sum(p.copies.values())
        r = sum(p.residue.values())
        ns = sum(p.def_nodes.get(q, 0) for q, _ in p.shapes)
        print(f"{b.parent.name if b.name == 'passed' else b.name:<44} {defs:>5} {copies:>6} {copies / max(defs, 1):>5.2f} "
              f"{p.nodes_once:>7} {p.nodes_mono:>7} {p.nodes_mono / max(p.nodes_once, 1):>5.2f} "
              f"{len(p.records):>4} {len(p.dataInst):>4} {r:>5} {sum(p.open_insts.values()):>5} "
              f"{len(p.mismatch):>4} {p.local_copies:>4} {len(p.shapes):>6} {len(p.shapes) / max(defs, 1):>5.2f} {ns:>7} {ns / max(p.nodes_once, 1):>5.2f}")
        tot["builds"] += 1
        tot["residue_builds"] += bool(r)
        if verbose:
            for (q, k), ts in sorted(p.residue_where.items()):
                print(f"   residue {k:<7} in {'.'.join(q[1:])}: {sorted(ts)[:3]}")
            for q, n in p.copies.most_common(12):
                print(f"   copies {n:>4}  {'.'.join(q[1:])}")
            for x in p.mismatch[:10]:
                print("   mismatch", x)
            for q, n in p.unknown.most_common(5):
                print("   unknown", q, n)
    print(tot)


if __name__ == "__main__":
    main(sys.argv[1:])
