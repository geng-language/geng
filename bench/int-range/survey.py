#!/usr/bin/env python3
"""How many of D2's 32-bit wraps a range analysis could prove unneeded.

`docs/m2-beam-toptier.md` §TT44. Every `i32_add`, `i32_sub` and `i32_mul` in
the post-pass Core a backend reads (`GENG_DUMP_PASSED`; `wire.py` leaves the
corpus's under /tmp/geng-wire/dump) is a wrap on the BEAM:
`((X + 16#80000000) band 16#FFFFFFFF) - 16#80000000`. A site is *proved* when
its operands' intervals put the exact result inside [-2^31, 2^31 - 1], so the
wrap is the identity there and could be left out.

Two strengths, counted over the same sites, the ones the program reaches:

  local   literals; the bounds a `case` on `i32_lt` or `i32_eq` gives a
          variable in each branch (the comparison written in the scrutinee or
          bound by a `let` first), and a literal pattern; `let`s; and the
          primitives whose result is bounded on the BEAM whatever they are
          given (an array's length, a tuple being at most 2^24 - 1 elements; a
          char's code; the narrowing conversions; `and` with a non-negative
          operand; a remainder or quotient by a literal; `clz`; `ushr` by a
          literal). Every parameter is unknown.
  whole   also each function's, local function's and join's parameters as
          the join of what every call and jump passes, and what a known
          function returns, iterated to a fixed point with widening. A root
          (`main`, or an app module's exports where there is no `main`) and a
          function used other than by a saturated call keep unknown
          parameters.

A string's or a binary's length is not bounded: a BEAM binary can outgrow 32
bits, so the primitive's own result can wrap.

    ./survey.py [DUMP_DIR ...]            default: /tmp/geng-wire/dump/*/passed
    ./survey.py --sites DIR               one program's sites, each with why
"""
import argparse, hashlib, importlib.util, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("wire", ROOT / "harness" / "wire.py")
wire = importlib.util.module_from_spec(spec)
sys.modules["wire"] = wire
spec.loader.exec_module(wire)

MIN, MAX = -(2 ** 31), 2 ** 31 - 1
TOP = (MIN, MAX)
BOT = None   # no value: nothing reaches it


def prim_names():
    s = (ROOT / "internal/core-wire/src/Geng/Core/Prim.geng").read_text()
    i = s.index("names =")
    return re.findall(r'"([^"]+)"', s[i:s.index("\n\n\n", i)])


PRIMS = prim_names()
# Whether a comparison the inliner nested under `let`s is found (§TT44.2);
# off, the analysis is the one before that, for comparing the two.
LET_CMP = True
WRAPS = {"i32_add": "+", "i32_sub": "-", "i32_mul": "*"}
EXPR_KEYS = ("var", "global", "lit", "lam", "app", "let", "letrec", "case", "ctor", "record",
             "update", "access", "array", "prim", "join", "jump", "ty_lam", "ty_app", "wit_lam",
             "wit_app", "crash")

# --- intervals ----------------------------------------------------------------

def join(a, b):
    if a is BOT: return b
    if b is BOT: return a
    return (min(a[0], b[0]), max(a[1], b[1]))


def widen(old, new):
    if old is BOT: return new
    if new is BOT: return old
    return (old[0] if new[0] >= old[0] else MIN, old[1] if new[1] <= old[1] else MAX)


def meet(a, lo, hi):
    if a is BOT: return BOT
    lo2, hi2 = max(a[0], lo), min(a[1], hi)
    return (lo2, hi2) if lo2 <= hi2 else BOT


def arith(op, a, b):
    if a is BOT or b is BOT: return BOT
    if op == "+": return (a[0] + b[0], a[1] + b[1])
    if op == "-": return (a[0] - b[1], a[1] - b[0])
    ps = [x * y for x in a for y in b]
    return (min(ps), max(ps))


def fits(i):
    return i is BOT or (MIN <= i[0] and i[1] <= MAX)


def is_interval(v):
    return v is BOT or (isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], int))


def const(i):
    return i is not BOT and i[0] == i[1]


def bounded(name, args):
    """What a primitive other than a wrap answers, where that has a bound."""
    a = args[0] if args else TOP
    b = args[1] if len(args) > 1 else TOP
    if BOT in (a, b) and name.startswith("i32"): return BOT
    if name in ("arr_length", "tr_length"): return (0, 2 ** 24 - 1)
    if name == "char_to_i32": return (0, 0x10FFFF)
    if name == "i32_clz": return (0, 32)
    if name == "i32_to_u8": return (0, 255)
    if name == "i32_to_i8": return (-128, 127)
    if name == "i32_to_u16": return (0, 65535)
    if name == "i32_to_i16": return (-32768, 32767)
    if name == "i32_and":
        if a[0] >= 0 and b[0] >= 0: return (0, min(a[1], b[1]))
        if a[0] >= 0: return (0, a[1])
        if b[0] >= 0: return (0, b[1])
        return TOP
    if name == "i32_rem" and const(b) and b[0] != 0:
        k = abs(b[0]) - 1
        return (0, min(k, a[1])) if a[0] >= 0 else (-k, k)
    if name == "i32_div" and const(b) and b[0] > 0:
        return (int(a[0] / b[0]), int(a[1] / b[0]))
    if name == "i32_ushr" and const(b) and 0 < b[0] < 32:
        return (0, (2 ** 32 - 1) >> b[0])
    if name == "i32_neg" and a[0] > MIN:
        return (-a[1], -a[0])
    return TOP

# --- Core ---------------------------------------------------------------------

class Module:
    def __init__(self, path, decoded):
        self.path = path
        self.d = decoded
        self.strings = [s.decode() if isinstance(s, bytes) else s for s in decoded["strings"]]
        self.digest = hashlib.sha256(path.read_bytes()).hexdigest()
        h = decoded["name"]
        self.home = (self.s(h.get("package", 0)), self.s(h.get("module", 0)))
        self.exports = {self.qual(i)[2] for i in decoded.get("exports", [])}

    def s(self, i):
        return self.strings[i - 1] if i else ""

    def qual(self, i):
        n = self.d["names"][i - 1]
        h = n.get("home", {})
        return (self.s(h.get("package", 0)), self.s(h.get("module", 0)), self.s(n.get("name", 0)))


def strip(e):
    while True:
        if "ty_lam" in e: e = e["ty_lam"]["body"]
        elif "wit_lam" in e: e = e["wit_lam"]["body"]
        elif "ty_app" in e: e = e["ty_app"]["fn"]
        else: return e


def children(e):
    for k, v in e.items():
        if k == "type" or k.startswith("span"): continue
        yield from exprs_in(v)


def exprs_in(v):
    if isinstance(v, dict):
        if "type" in v and any(k in v for k in EXPR_KEYS):
            yield v
        else:
            for x in v.values(): yield from exprs_in(x)
    elif isinstance(v, list):
        for x in v: yield from exprs_in(x)


class Fn:
    """A function the analysis follows calls into: its parameters and return."""
    __slots__ = ("key", "lam", "module", "params", "ret", "root")

    def __init__(self, key, lam, module, root):
        self.key, self.lam, self.module, self.root = key, lam, module, root
        n = len(lam["lam"]["binders"])
        self.params = [TOP] * n if root else [BOT] * n
        self.ret = BOT


class Program:
    def __init__(self, name, modules, whole):
        self.name, self.modules, self.whole = name, modules, whole
        self.fns = {}          # key -> Fn
        self.globals = {}      # qual -> Fn
        self.cafs = []         # (module, value) of top-level non-functions
        has_main = any(m.home[0] == "app" and any(m.s(d["binder"]["name"]) == "main" for d in m.d.get("defs", []))
                       for m in modules)
        for m in modules:
            for d in m.d.get("defs", []):
                name = m.s(d["binder"]["name"])
                v = strip(d["value"])
                if "lam" in v:
                    root = (not whole) or (m.home[0] == "app" and (name == "main" or (not has_main and name in m.exports)))
                    f = Fn((*m.home, name), v, m, root)
                    self.globals[f.key] = f
                    self.fns[id(v)] = f
                else:
                    self.cafs.append((m, v))
        self.sites = {}        # id(prim node) -> [module, proved, name, a, b]

    def fn_for(self, key_obj, lam, module):
        f = self.fns.get(id(lam))
        if f is None:
            f = Fn(("local", id(lam)), lam, module, not self.whole)
            self.fns[id(lam)] = f
        return f

    def escape(self, f):
        if not f.root:
            f.root = True
            f.params = [TOP] * len(f.params)
            self.changed = True

    def run(self):
        for rounds in range(1, 40):
            self.changed = False
            self.sites = {}
            self.calls = defaultdict(lambda: None)
            for m, v in self.cafs:
                self.module = m
                self.expr(v, {})
            for f in list(self.fns.values()):
                if f.root or all(p is not BOT for p in f.params) and f.params:
                    self.body(f, {})
                elif not f.params and f.root:
                    self.body(f, {})
            if not self.whole:
                return rounds
            for key, args in self.calls.items():
                f = self.fns[key]
                if f.root: continue
                new = [widen(o, n) if rounds > 3 else join(o, n) for o, n in zip(f.params, args)]
                if new != f.params:
                    f.params = new
                    self.changed = True
            if not self.changed:
                return rounds
        return rounds

    def body(self, f, outer):
        env = dict(outer)
        for b, p in zip(f.lam["lam"]["binders"], f.params):
            env[b["name"]] = p
        self.module = f.module
        r = self.expr(f.lam["lam"]["body"], env)
        if self.whole:
            new = widen(f.ret, r) if f.ret is not BOT else r
            if new != f.ret:
                f.ret = new
                self.changed = True

    def call(self, f, args):
        if len(args) != len(f.params):
            self.escape(f)
            return TOP
        old = self.calls[id(f.lam)]
        self.calls[id(f.lam)] = list(args) if old is None else [join(a, b) for a, b in zip(old, args)]
        return f.ret if self.whole and f.ret is not BOT else (TOP if not self.whole else BOT)

    # --- expressions ---------------------------------------------------------

    def expr(self, e, env):
        if "lit" in e:
            lit = e["lit"]
            return (lit["i32"], lit["i32"]) if "i32" in lit else TOP
        if "var" in e:
            v = env.get(e["var"], TOP)
            if isinstance(v, Fn):
                self.escape(v)
                return TOP
            return v if is_interval(v) else TOP
        if "global" in e:
            f = self.globals.get(self.module.qual(e["global"]))
            if f: self.escape(f)
            return TOP
        if "prim" in e:
            return self.prim(e["prim"], env)
        if "let" in e or "letrec" in e:
            b = e.get("let") or e.get("letrec")
            env = dict(env)
            lams = []
            for bind in b["binds"]:
                v = strip(bind["value"])
                name = bind["binder"]["name"]
                if "lam" in v:
                    env[name] = self.fn_for(None, v, self.module)
                    lams.append(env[name])
                else:
                    c = self.comparison(v, env)
                    env[name] = c if c is not None else self.expr(v, env)
            for f in lams:
                self.walk_local(f, env)
            return self.expr(b["body"], env)
        if "join" in e:
            b = e["join"]
            env = dict(env)
            js = []
            for bind in b["binds"]:
                v = strip(bind["value"])
                f = self.fn_for(None, v, self.module) if "lam" in v else None
                if f:
                    env[bind["binder"]["name"]] = f
                    js.append(f)
            for f in js:
                self.walk_local(f, env)
            return self.expr(b["body"], env)
        if "jump" in e:
            j = e["jump"]
            args = [self.expr(a, env) for a in j.get("args", [])]
            f = env.get(j["join"])
            if isinstance(f, Fn):
                self.call(f, args)
            return BOT
        if "app" in e:
            a = e["app"]
            args = [self.expr(x, env) for x in a.get("args", [])]
            fn = strip(a["fn"])
            f = None
            if "var" in fn and isinstance(env.get(fn["var"]), Fn):
                f = env[fn["var"]]
            elif "global" in fn:
                f = self.globals.get(self.module.qual(fn["global"]))
            if f is not None:
                return self.call(f, args)
            self.expr(a["fn"], env)
            return TOP
        if "lam" in e:
            f = self.fn_for(None, e, self.module)
            self.escape(f)
            self.walk_local(f, env)
            return TOP
        if "case" in e:
            return self.case(e["case"], env)
        for child in children(e):
            self.expr(child, env)
        return TOP

    def walk_local(self, f, env):
        if f.root or (f.params and all(p is not BOT for p in f.params)) or not f.params:
            saved = self.module
            self.body(f, env)
            self.module = saved

    def prim(self, p, env):
        name = PRIMS[p.get("op", 0)]
        args = [self.expr(a, env) for a in p.get("args", [])]
        if name in WRAPS:
            exact = arith(WRAPS[name], args[0], args[1])
            prev = self.sites.get(id(p))
            proved = fits(exact)
            if prev is None:
                self.sites[id(p)] = [self.module, proved, name, args[0], args[1]]
            else:
                prev[1] = prev[1] and proved
            if exact is BOT: return BOT
            return exact if fits(exact) else TOP
        return bounded(name, args)

    def comparison(self, e, env):
        """`a < b` or `a == b` on Int: kept as the fact it gives a branch. The
        inliner often leaves it under `let`s that name an operand first."""
        e = strip(e)
        if LET_CMP and "let" in e and not any("lam" in strip(b["value"]) for b in e["let"]["binds"]):
            inner = dict(env)
            for bind in e["let"]["binds"]:
                c = self.comparison(bind["value"], inner)
                inner[bind["binder"]["name"]] = c if c is not None else self.expr(bind["value"], inner)
            # a body that is not a comparison is the caller's to walk, as the
            # whole value, with the same bindings
            return self.comparison(e["let"]["body"], inner)
        if "prim" in e and PRIMS[e["prim"].get("op", 0)] in ("i32_lt", "i32_eq"):
            a, b = e["prim"]["args"]
            ia, ib = self.expr(a, env), self.expr(b, env)
            return ("cmp", PRIMS[e["prim"].get("op", 0)][4:], a.get("var"), b.get("var"), ia, ib)
        return None

    def case(self, c, env):
        scrut = strip(c["scrutinee"])
        cond = self.comparison(scrut, env)
        if cond is None and "var" in scrut and isinstance(env.get(scrut["var"]), tuple) \
                and env[scrut["var"]] and env[scrut["var"]][0] == "cmp":
            cond = env[scrut["var"]]
        if cond is None:
            self.expr(scrut, env)
        subject = scrut.get("var")
        out = BOT
        for alt in c.get("alts", []):
            pat = alt["pattern"]
            env2 = dict(env)
            live = True
            if cond is not None:
                truth = self.truth(pat)
                if truth is not None:
                    live = refine(env2, cond, truth)
            if subject is not None and "lit" in pat and "i32" in pat["lit"]:
                n = pat["lit"]["i32"]
                env2[subject] = (n, n)
            unbind(pat, env2, self.module)
            if live:
                out = join(out, self.expr(alt["body"], env2))
        if c.get("fallback") is not None:
            out = join(out, self.expr(c["fallback"], env))
        return TOP if out is BOT else out

    def truth(self, pat):
        if "ctor" in pat:
            q = self.module.qual(pat["ctor"]["name"])
            if q[2] in ("True", "False"):
                return q[2] == "True"
        return None


def refine(env, cond, truth):
    """What the comparison being `truth` says of its variable operands; false
    when the branch cannot be taken."""
    _, kind, va, vb, ia, ib = cond
    if ia is BOT or ib is BOT: return False
    def narrow(v, lo, hi):
        if v is None: return True
        cur = env.get(v, TOP)
        if not is_interval(cur): return True
        n = meet(cur, lo, hi)
        if n is BOT: return False
        env[v] = n
        return True
    if kind == "lt":
        if truth: return narrow(va, MIN, ib[1] - 1) and narrow(vb, ia[0] + 1, MAX)
        return narrow(va, ib[0], MAX) and narrow(vb, MIN, ia[1])
    if truth: return narrow(va, ib[0], ib[1]) and narrow(vb, ia[0], ia[1])
    return True


def unbind(pat, env, module):
    """A variable a pattern binds shadows whatever its name held: a `var`
    pattern's binder, and a named (`as`) pattern's."""
    if isinstance(pat, dict):
        for key in ("var", "binder"):
            b = pat.get(key)
            if isinstance(b, dict) and "name" in b:
                env[b["name"]] = TOP
        for k, v in pat.items():
            if k not in ("var", "binder"):
                unbind(v, env, module)
    elif isinstance(pat, list):
        for x in pat:
            unbind(x, env, module)


# --- driving it ------------------------------------------------------------------

def load(dirs):
    schema = wire.parse_schema(wire.SCHEMA)
    cache = {}
    programs = []
    stale = 0
    for d in dirs:
        d = Path(d)
        mods = []
        try:
            for p in sorted(d.glob("*.corepb")):
                data = p.read_bytes()
                h = hashlib.sha256(data).hexdigest()
                if h not in cache:
                    cache[h] = Module(p, wire.decode_file(schema, data, wire.Census()))
                mods.append(cache[h])
        except wire.Invalid:
            # a dump an older compiler left, of a case since renamed
            stale += 1
            continue
        programs.append((d.parent.name if d.name == "passed" else d.name, mods))
    if stale:
        print(f"{stale} dump(s) left out: another schema version, from an older compiler")
    return programs


def analyse(programs):
    """Every site's verdict at each strength, over the sites whole reaches."""
    verdict = {}   # id(prim) -> {"module", "local", "whole", "name"}
    for name, mods in programs:
        whole = Program(name, mods, True)
        whole.run()
        local = Program(name, mods, False)
        local.run()
        for k, (m, proved, pname, a, b) in whole.sites.items():
            v = verdict.setdefault(k, {"module": m, "local": True, "whole": True, "name": pname,
                                       "operands": (a, b)})
            v["whole"] = v["whole"] and proved
            lv = local.sites.get(k)
            v["local"] = v["local"] and (lv[1] if lv else False)
    return verdict


def report(programs, verdict):
    per = Counter(); loc = Counter(); who = Counter()
    for v in verdict.values():
        pkg = v["module"].home[0] or "(app)"
        per[pkg] += 1; loc[pkg] += v["local"]; who[pkg] += v["whole"]
    mods = {m.digest for _, ms in programs for m in ms}
    print(f"{len(programs)} programs, {len(mods)} distinct modules, {sum(per.values())} reached wrap sites")
    print(f"{'package':30s} {'sites':>6s} {'local':>13s} {'whole':>13s}")
    for pkg in sorted(per, key=lambda k: -per[k]) + ["all"]:
        n = sum(per.values()) if pkg == "all" else per[pkg]
        l = sum(loc.values()) if pkg == "all" else loc[pkg]
        w = sum(who.values()) if pkg == "all" else who[pkg]
        print(f"{pkg:30s} {n:6d} {l:6d} {100*l/n:5.1f}% {w:6d} {100*w/n:5.1f}%")


def shapes(verdict):
    """What the sites whole cannot prove are made of."""
    c = Counter()
    for v in verdict.values():
        if v["whole"]: continue
        a, b = v["operands"]
        op = v["name"][4:]
        known = [x is not BOT and x != TOP for x in (a, b)]
        small = [x is not BOT and x[0] == x[1] and abs(x[0]) <= 64 for x in (a, b)]
        if op == "mul":
            c["a multiplication"] += 1
        elif any(small):
            c[f"{op} of a small constant to a value with no bound on that side"] += 1
        elif all(known):
            c[f"{op} of two bounded values whose sum can leave the range"] += 1
        elif any(known):
            c[f"{op} of a bounded value and an unbounded one"] += 1
        else:
            c[f"{op} of two unbounded values"] += 1
    n = sum(c.values())
    print(f"\nthe {n} sites whole leaves unproved:")
    for k, x in c.most_common():
        print(f"  {x:6d} {100*x/n:5.1f}%  {k}")


def show(i):
    if i is BOT: return "none"
    lo = "MIN" if i[0] == MIN else str(i[0])
    hi = "MAX" if i[1] == MAX else str(i[1])
    return f"[{lo},{hi}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="*")
    ap.add_argument("--sites", action="store_true", help="list every site and its verdicts")
    args = ap.parse_args()
    dirs = args.dirs or sorted(str(p) for p in Path("/tmp/geng-wire/dump").glob("*/passed"))
    programs = load(dirs)
    verdict = analyse(programs)
    report(programs, verdict)
    shapes(verdict)
    if args.sites:
        for v in sorted(verdict.values(), key=lambda v: (v["module"].home, v["name"])):
            print(f"  {'.'.join(v['module'].home)} {v['name']} {show(v['operands'][0])} {show(v['operands'][1])}"
                  f" local={v['local']} whole={v['whole']}")


if __name__ == "__main__":
    main()
