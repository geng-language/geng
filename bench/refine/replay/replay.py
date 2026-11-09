#!/usr/bin/env python3
"""Replay the questions the refinement checker recorded through a Python port
of its solver, `Formula.valid` and `Omega.solve`, timing each and counting its
work (geng-lang `m4-refine-t1.md` TO19.3).

    GENG_REFINE_QUERIES=q.smt2 geng make ...      # record them
    replay.py q.smt2 [--variant FLAGS] [--top N] [--z3]

The port follows the checker step for step, so a change to the solver can be
measured on a program's own questions in seconds rather than by rebuilding
the compiler and the program. `--variant` names the steps, comma-separated:

- `tighten`: Omega keeps the tightest of the forms with one set of
  coefficients; without it, only an exactly opposite pair is an equality.
- `lazy`: an `or` is split only when the values the comparisons give break
  it; without it, each `or` is split in turn, pruned first (PR13).
- `last`: with `lazy`, the last broken `or` is split, not the first.
- `goalfirst`: the goal's negation goes before the hypotheses.

The default, `tighten,lazy,last`, is the checker's; `--variant old` is the
search before TO19.3. Each verdict is held to the recorded one, and `--z3`
puts every question whose verdict moved to Z3 (the oracle gate's binary).
A Lin is (coeffs: dict name -> nonzero int, const: int).
"""
import re, sys, time, collections

STATS = collections.Counter()
VARIANT = set()

# ---------- Lin ----------
def lin(coeffs, const):
    return ({k: v for k, v in coeffs.items() if v != 0}, const)

def l_add(a, b):
    c = dict(a[0])
    for k, v in b[0].items():
        c[k] = c.get(k, 0) + v
    return lin(c, a[1] + b[1])

def l_scale(k, a):
    if k == 0: return ({}, 0)
    return ({n: k * v for n, v in a[0].items()}, k * a[1])

def l_without(n, a):
    c = dict(a[0]); c.pop(n, None); return (c, a[1])

def l_sub_const(a, k):
    return (a[0], a[1] - k)

def l_neg(a):
    return l_scale(-1, a)

def l_subst(name, d, a):
    c = a[0].get(name, 0)
    if c == 0: return a
    return l_add(l_without(name, a), l_scale(c, d))

def l_value(m, a):
    return a[1] + sum(c * m.get(n, 0) for n, c in a[0].items())

# ---------- Omega ----------
SAT, UNSAT, UNKNOWN = "sat", "unsat", "unknown"
SPLINTER_BUDGET = 4096

def floordiv(a, d): return a // d
def ceildiv(a, d): return -((-a) // d)
from math import gcd as _g
def coeff_gcd(a):
    g = 0
    for n in sorted(a[0]): g = _g(g, a[0][n])
    return g

def mod_hat(a, m):
    return a - m * floordiv(2 * a + m, 2 * m)

def norm_ineq(a):
    if not a[0]: return ("trivial", a[1] >= 0)
    g = coeff_gcd(a)
    return ("keep", ({n: c // g for n, c in a[0].items()}, floordiv(a[1], g)))

def norm_eq(a):
    if not a[0]: return ("trivial", a[1] == 0)
    g = coeff_gcd(a)
    if a[1] % g == 0:
        return ("keep", ({n: c // g for n, c in a[0].items()}, a[1] // g))
    return ("trivial", False)

def norm_all(norm, items):
    out = []
    for it in items:
        t, v = norm(it)
        if t == "trivial":
            if not v: return None
        else: out.append(v)
    return out

def key_of(coeffs):
    return tuple(sorted(coeffs.items()))

def tighten(ineqs):
    """Variant: keep the tightest of forms with the same coefficients; an
    opposite pair whose constants sum below 0 is Unsat, to 0 an equality."""
    best = {}
    order = []
    for a in ineqs:
        k = key_of(a[0])
        if k in best:
            if a[1] < best[k][1]: best[k] = a
        else:
            best[k] = a; order.append(k)
    kept = [best[k] for k in order]
    for a in kept:
        nk = key_of({n: -c for n, c in a[0].items()})
        if nk in best:
            s = a[1] + best[nk][1]
            if s < 0: return None, None
            if s == 0: return kept, a
    return kept, None

def opposite(ineqs):
    keys = set((key_of(a[0]), a[1]) for a in ineqs)
    for a in ineqs:
        if (key_of({n: -c for n, c in a[0].items()}), -a[1]) in keys:
            return a
    return None

def solve(p):
    STATS["solve"] += 1
    STATS["rows"] += len(p["ineqs"])
    eqs = norm_all(norm_eq, p["eqs"]); ineqs = norm_all(norm_ineq, p["ineqs"])
    if eqs is None or ineqs is None: return (UNSAT, None)
    if eqs:
        return solve_eq(eqs[0], dict(p, eqs=eqs[1:], ineqs=ineqs))
    if "tighten" in VARIANT:
        kept, e = tighten(ineqs)
        if kept is None: return (UNSAT, None)
        if e is not None: return solve(dict(p, eqs=[e], ineqs=kept))
        return eliminate(dict(p, eqs=[], ineqs=kept))
    e = opposite(ineqs)
    if e is not None:
        return solve(dict(p, eqs=[e], ineqs=ineqs))
    return eliminate(dict(p, eqs=[], ineqs=ineqs))

def map_model(f, ans):
    return (SAT, f(ans[1])) if ans[0] == SAT else ans

def unit_var(e):
    for n in sorted(e[0]):
        if abs(e[0][n]) == 1: return n, e[0][n]
    return None

def subst_all(name, d, p):
    return dict(p, eqs=[l_subst(name, d, a) for a in p["eqs"]], ineqs=[l_subst(name, d, a) for a in p["ineqs"]])

def solve_eq(e, p):
    u = unit_var(e)
    if u:
        name, c = u
        d = l_scale(-c, l_without(name, e))
        def f(m): m = dict(m); m[name] = l_value(m, d); return m
        return map_model(f, solve(subst_all(name, d, p)))
    best = None
    for n in sorted(e[0]):
        c = e[0][n]
        if best is None or abs(c) < abs(best[1]): best = (n, c)
    if best is None: return solve(p)
    m = abs(best[1]) + 1
    sigma = "$sigma%d" % p["fresh"]
    hc = {n: mod_hat(c, m) for n, c in e[0].items()}
    hc = {n: c for n, c in hc.items() if c != 0}; hc[sigma] = -m
    hat = (hc, mod_hat(e[1], m))
    ck = hat[0].get(best[0], 0)
    d = l_scale(-ck, l_without(best[0], hat))
    def f(mo): mo = dict(mo); mo[best[0]] = l_value(mo, d); return mo
    return map_model(f, solve(subst_all(best[0], d, dict(p, eqs=[e] + p["eqs"], fresh=p["fresh"] + 1))))

def variables_of(items):
    s = set()
    for a in items: s.update(a[0])
    return sorted(s)

def bounds_of(ineqs, name):
    lowers = [a for a in ineqs if a[0].get(name, 0) > 0]
    uppers = [a for a in ineqs if a[0].get(name, 0) < 0]
    rest = [a for a in ineqs if a[0].get(name, 0) == 0]
    exact = all(abs(a[0][name]) == 1 for a in lowers) or all(abs(a[0][name]) == 1 for a in uppers)
    return dict(name=name, lowers=lowers, uppers=uppers, rest=rest, exact=exact)

def pick(b, m):
    m = dict(m)
    lo = [ceildiv(-l_value(m, l_without(b["name"], l)), l[0][b["name"]]) for l in b["lowers"]]
    hi = [floordiv(l_value(m, l_without(b["name"], u)), -u[0][b["name"]]) for u in b["uppers"]]
    lo = max(lo) if lo else None; hi = min(hi) if hi else None
    if lo is not None:
        v = (min(hi, 0) if hi is not None else 0) if lo < 0 else lo
    elif hi is not None: v = min(hi, 0)
    else: v = 0
    m[b["name"]] = v
    return m

def eliminate(p):
    al = [bounds_of(p["ineqs"], n) for n in variables_of(p["ineqs"])]
    for b in al:
        if not b["lowers"] or not b["uppers"]:
            return map_model(lambda m: pick(b, m), solve(dict(p, ineqs=b["rest"])))
    ex = [b for b in al if b["exact"]]
    pool = ex if ex else al
    if not pool: return (SAT, {})
    b = sorted(pool, key=lambda b: len(b["lowers"]) * len(b["uppers"]))[0]
    return eliminate_var(p, b)

def combine(name, less, lower, upper):
    a = lower[0][name]; b = -upper[0][name]
    s = l_add(l_scale(b, l_without(name, lower)), l_scale(a, l_without(name, upper)))
    if less: s = (s[0], s[1] - (a - 1) * (b - 1))
    return s

def shadow(dark, b):
    out = list(b["rest"])
    for lo in b["lowers"]:
        for up in b["uppers"]:
            out.append(combine(b["name"], dark, lo, up))
    STATS["shadow_rows"] += len(out)
    return out

def eliminate_var(p, b):
    if b["exact"]:
        return map_model(lambda m: pick(b, m), solve(dict(p, ineqs=shadow(False, b))))
    real = solve(dict(p, ineqs=shadow(False, b)))
    if real[0] == UNSAT: return real
    dark = solve(dict(p, ineqs=shadow(True, b)))
    if dark[0] == SAT: return (SAT, pick(b, dark[1]))
    STATS["grey"] += 1
    return grey(p, b, real[0] == UNKNOWN or dark[0] == UNKNOWN)

def grey(p, b, unk):
    name = b["name"]
    bmax = max([0] + [-u[0][name] for u in b["uppers"]])
    ans = (UNSAT, None)
    for lower in b["lowers"]:
        a = lower[0][name]
        limit = floordiv(bmax - (a - a * bmax), bmax)
        if limit > SPLINTER_BUDGET: ans = (UNKNOWN, None); break
        found = None
        for i in range(limit + 1):
            r = solve(dict(p, eqs=p["eqs"] + [(lower[0], lower[1] - i)]))
            if r[0] != UNSAT: found = r; break
        if found: ans = found; break
    if ans[0] == UNSAT and unk: return (UNKNOWN, None)
    return ans

def omega_sat(eqs, ineqs):
    STATS["omega"] += 1
    STATS["omega_rows"] += len(ineqs)
    return solve(dict(eqs=eqs, ineqs=ineqs, fresh=0))

# ---------- Formula ----------
# ("ge", lin) ("eq", lin) ("ne", lin) ("and", [..]) ("or", [..]) ("not", f) ("true",) ("false",)
BRANCH_BUDGET = 1024

def normal(pos, f):
    t = f[0]
    if t in ("true", "false"):
        return f if pos else (("false",) if t == "true" else ("true",))
    if t == "ge": return f if pos else ("ge", l_sub_const(l_neg(f[1]), 1))
    if t == "eq": return f if pos else ("ne", f[1])
    if t == "ne": return f if pos else ("eq", f[1])
    if t == "and": return ("and", [normal(pos, g) for g in f[1]]) if pos else ("or", [normal(False, g) for g in f[1]])
    if t == "or": return ("or", [normal(pos, g) for g in f[1]]) if pos else ("and", [normal(False, g) for g in f[1]])
    if t == "not": return normal(not pos, f[1])
    raise ValueError(t)

def search(conj, pending, left):
    while True:
        if left <= 0: return (UNKNOWN, None), 0
        if not pending:
            STATS["leaves"] += 1
            return omega_sat(conj[0], conj[1]), left - 1
        first, rest = pending[0], pending[1:]
        t = first[0]
        if t == "true": pending = rest; continue
        if t == "false": return (UNSAT, None), left
        if t == "ge": conj = (conj[0], conj[1] + [first[1]]); pending = rest; continue
        if t == "eq": conj = (conj[0] + [first[1]], conj[1]); pending = rest; continue
        if t == "ne":
            l = first[1]
            return pruned_or(conj, rest, [("ge", l_sub_const(l_neg(l), 1)), ("ge", l_sub_const(l, 1))], left)
        if t == "and": pending = first[1] + rest; continue
        if t == "or": return pruned_or(conj, rest, first[1], left)
        if t == "not": pending = [normal(False, first[1])] + rest; continue
        raise ValueError(t)

def plain_parts(f, conj):
    if f[0] == "ge": return (conj[0], conj[1] + [f[1]])
    if f[0] == "eq": return (conj[0] + [f[1]], conj[1])
    if f[0] == "and":
        for g in f[1]: conj = plain_parts(g, conj)
    return conj

def pruned_or(conj, rest, alts, left):
    known = conj
    for f in rest: known = plain_parts(f, known)
    STATS["prune"] += 1
    if omega_sat(known[0], known[1])[0] == UNSAT: return (UNSAT, None), left
    acc = (UNSAT, None)
    for alt in alts:
        if acc[0] == SAT: break
        tried, left = search(conj, [alt] + rest, left)
        if tried[0] == SAT: acc = tried; break
        if tried[0] == UNKNOWN: acc = (UNKNOWN, None)
    return acc, left

def conjuncts(f):
    if f[0] == "and": return [c for g in f[1] for c in conjuncts(g)]
    if f[0] == "true": return []
    return [f]

def fkey(f):
    return repr(f)

def holds(f, m):
    t = f[0]
    if t == "true": return True
    if t == "false": return False
    if t == "ge": return l_value(m, f[1]) >= 0
    if t == "eq": return l_value(m, f[1]) == 0
    if t == "ne": return l_value(m, f[1]) != 0
    if t == "and": return all(holds(g, m) for g in f[1])
    if t == "or": return any(holds(g, m) for g in f[1])
    raise ValueError(t)

def split_plain(fs, conj, ors):
    """Normal-form formulas into the comparisons that must hold and the
    disjunctions (`ne` as two alternatives) still to decide."""
    for f in fs:
        t = f[0]
        if t == "true": continue
        if t == "false": return None
        if t == "ge": conj = (conj[0], conj[1] + [f[1]])
        elif t == "eq": conj = (conj[0] + [f[1]], conj[1])
        elif t == "ne": ors = ors + [("or", [("ge", l_sub_const(l_neg(f[1]), 1)), ("ge", l_sub_const(f[1], 1))])]
        elif t == "and":
            r = split_plain(f[1], conj, ors)
            if r is None: return None
            conj, ors = r
        elif t == "or": ors = ors + [f]
        else: raise ValueError(t)
    return conj, ors

def lazy(conj, ors, left):
    if left <= 0: return (UNKNOWN, None), 0
    STATS["leaves"] += 1
    ans = omega_sat(conj[0], conj[1])
    left -= 1
    if ans[0] != SAT: return ans, left
    m = ans[1]
    idxs = range(len(ors) - 1, -1, -1) if "last" in VARIANT else range(len(ors))
    broken = next((i for i in idxs if not holds(ors[i], m)), None)
    if broken is None: return ans, left
    o = ors[broken]; rest = ors[:broken] + ors[broken + 1:]
    acc = (UNSAT, None)
    for alt in o[1]:
        r = split_plain([alt], conj, rest)
        if r is None: continue
        tried, left = lazy(r[0], r[1], left)
        if tried[0] == SAT: return tried, left
        if tried[0] == UNKNOWN: acc = (UNKNOWN, None)
    return acc, left

def valid(hyps, goal):
    given = {fkey(c) for h in hyps for c in conjuncts(h)}
    left = [c for c in conjuncts(goal) if fkey(c) not in given]
    if not left: return "proved"
    fs = [normal(True, f) for f in (([("not", ("and", left))] + hyps) if "goalfirst" in VARIANT else hyps + [("not", ("and", left))])]
    if "lazy" in VARIANT:
        r = split_plain(fs, ([], []), [])
        ans = (UNSAT, None) if r is None else lazy(r[0], r[1], BRANCH_BUDGET)[0]
    else:
        ans, _ = search(([], []), fs, BRANCH_BUDGET)
    return {UNSAT: "proved", SAT: "refuted", UNKNOWN: "undecided"}[ans[0]]

# ---------- SMT-LIB parsing ----------
TOK = re.compile(r"\(|\)|\|[^|]*\||[^\s()]+")
def parse_sexp(s):
    toks = TOK.findall(s); pos = 0
    def go():
        nonlocal pos
        t = toks[pos]; pos += 1
        if t == "(":
            out = []
            while toks[pos] != ")": out.append(go())
            pos += 1
            return out
        return t
    return go()

def term(e):
    if isinstance(e, str):
        if e.startswith("|"): return ({e[1:-1]: 1}, 0)
        return ({}, int(e))
    op = e[0]
    if op == "-" and len(e) == 2:
        return l_neg(term(e[1]))
    if op == "+":
        r = ({}, 0)
        for x in e[1:]: r = l_add(r, term(x))
        return r
    if op == "*":
        a, b = term(e[1]), term(e[2])
        if not a[0]: return l_scale(a[1], b)
        return l_scale(b[1], a)
    raise ValueError(e)

def formula(e):
    if e == "true": return ("true",)
    if e == "false": return ("false",)
    op = e[0]
    if op == ">=":
        return ("ge", term(e[1]))
    if op == "=": return ("eq", term(e[1]))
    if op == "not":
        inner = formula(e[1])
        if inner[0] == "eq": return ("ne", inner[1])
        return ("not", inner)
    if op == "and": return ("and", [formula(x) for x in e[1:]])
    if op == "or": return ("or", [formula(x) for x in e[1:]])
    raise ValueError(op)

def queries(path):
    t = open(path).read()
    for q in re.split(r"\n(?=; query )", t):
        m = re.match(r"; query (\d+) (\S+) (\S+) (.*)", q)
        if not m: continue
        body = q.split("; model")[0]
        asserts = [l[len("(assert "):-1] for l in body.split("\n") if l.startswith("(assert ")]
        fs = [formula(parse_sexp(a)) for a in asserts]
        goal = fs[-1]
        assert goal[0] == "not" or goal[0] == "ne", goal
        goal = goal[1] if goal[0] == "not" else ("eq", goal[1])
        yield int(m.group(1)), m.group(2) + " " + m.group(3), m.group(4).split()[-1], fs[:-1], goal

def main():
    args = sys.argv[1:]
    path = args[0]
    VARIANT.update(args[args.index("--variant") + 1].split(",") if "--variant" in args else ["tighten", "lazy", "last"])
    VARIANT.discard("old")
    z3 = "--z3" in args; moved = []
    top = int(args[args.index("--top") + 1]) if "--top" in args else 15
    rows = []; mism = 0; tot = collections.Counter()
    t0 = time.time()
    for idx, d, verdict, hyps, goal in queries(path):
        STATS.clear(); s = time.time()
        v = valid(hyps, goal)
        el = time.time() - s
        if v != verdict:
            mism += 1
            if v != "undecided": moved.append((idx, v))
        rows.append((el, idx, d, verdict, v, dict(STATS)))
        tot.update(STATS)
    print(f"{len(rows)} queries, {time.time()-t0:.1f}s, verdict mismatches {mism}")
    print("totals", dict(tot))
    by = collections.Counter()
    for r in rows: by[r[2]] += r[0]
    print("\nslowest definitions:")
    for d, s in by.most_common(top): print(f"  {s:8.2f}s  {d}")
    print("\nslowest queries:")
    for r in sorted(rows, reverse=True)[:top]: print(f"  {r[0]:8.2f}s #{r[1]} {r[2]} {r[3]}->{r[4]} {r[5]}")
    if z3: check_z3(path, moved)

def check_z3(path, moved):
    import shutil, subprocess
    binary = shutil.which("z3")
    if binary is None:
        print("no z3 on PATH"); return
    blocks = {int(re.match(r"; query (\d+)", b).group(1)): b
              for b in re.split(r"\n(?=; query )", open(path).read()) if b.startswith("; query")}
    bad = 0
    for idx, v in moved:
        out = subprocess.run([binary, "-in", "-T:60"], input=blocks[idx].split("; model")[0] + "\n(check-sat)\n",
                             capture_output=True, text=True).stdout.strip()
        if out != ("unsat" if v == "proved" else "sat"):
            bad += 1; print("z3 disagrees:", idx, v, out)
    print(f"z3: {len(moved)} moved verdicts checked, {bad} disagree")

if __name__ == "__main__":
    main()
