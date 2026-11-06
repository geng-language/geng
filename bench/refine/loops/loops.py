#!/usr/bin/env python3
"""How many of Geng's indexed reads a checker proves, and with what: the path's
own tests, an invariant inferred for the loop around the read, or neither
(docs/m4-refine.md §RF10).

    loops.py --z3 Z3 DIR [DIR ...]          # the tables
    loops.py --z3 Z3 --show N DIR ...       # and N reads of each verdict

DIR is a GENG_DUMP_CORE directory. A *read* is a call that indexes a
container at an `Int`: `Array.get i a`, `Bytes.get i b`, and `core`'s
unchecked `arr_get`, `bytes_get_u8` and `tr_get` (directly or through a
one-primitive wrapper). Its goal is `0 <= i < length c`, which is what a
refined `getProven` would ask of its caller.

Facts come from three places:

  - the path: every `case` on a `Bool` between the function's top and the
    read, its test read as linear arithmetic where it is one (`<`, `<=`, `==`
    at `Int`, `&&`, `||`, `not`, through `core`'s wrappers too), and every
    `let` that binds an `Int` to a linear term;
  - an inferred loop invariant: for a function that calls itself, Houdini's
    method over a fixed set of candidate facts on its parameters, `0 <= x`,
    `x <= length c`, `x < length c`, `x == length c`, `x <= y`, `x < y`,
    `x == y`, `length c == length d`; a candidate survives when every call
    that enters the loop establishes it and every recursive call keeps it;
  - nothing else: an argument's refinement written by an author is not
    there to read, which is the point.

Each read is then `path` (its goal follows from the path alone), `loop` (it
follows once the loop's inferred invariant is added) or `open` (neither).
Arithmetic is over integers, each variable in Int's range and each length in
[0, 2^31 - 1]; overflow obligations are §RF8's subject, not this one's.
"""
import argparse
import collections
import itertools
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "wrap"))
import compares as C  # noqa: E402

MAX = 2**31 - 1

READS = {
    # name: (index position, container position) among the call's arguments
    "Array.get": (0, 1),
    "Bytes.get": (0, 1),
}
PRIM_READS = {"arr_get": (1, 0), "bytes_get_u8": (1, 0), "tr_get": (1, 0)}
MEASURE_NAMES = {"Array.length", "Bytes.length", "String.length", "Dict.count", "Set.size"}
PRIM_MEASURES = {"arr_length", "bytes_length", "str_length", "tr_length"}
ORDS = {"Basics.lt": "<", "Basics.le": "<=", "Basics.gt": ">", "Basics.ge": ">="}


# ---------------------------------------------------------------- terms
# A linear term is a dict {atom: coefficient} with the key 1 for the constant.
# Atoms are variable names and "len(x)" for a measure of variable x.


def lit(label):
    if label.endswith("i32"):
        try:
            return int(label[:-3])
        except ValueError:
            return None
    return None


def plus(a, b, k=1):
    out = dict(a)
    for key, v in b.items():
        out[key] = out.get(key, 0) + k * v
        if out[key] == 0 and key != 1:
            del out[key]
    return out


def const(n):
    return {1: n}


def prim_of(label):
    if label.startswith("prim "):
        return label[len("prim "):]
    return C.WRAPPERS.get(label)


def call_parts(node):
    """(function label, argument nodes) of an `app`, looking through `witapp`."""
    if node.label != "app" or not node.kids:
        return None
    fn = node.kids[0]
    if fn.label == "witapp" and fn.kids:
        return fn.kids[0].label, fn.kids[1:], node.kids[1:]
    return fn.label, [], node.kids[1:]


def is_var(node):
    label = node.label
    return not node.kids and (label[0].islower() or label[0] == "$") and "." not in label and lit(label) is None


def linear(node, env):
    """`node` as a linear term over variables and lengths, or None."""
    label = node.label
    n = lit(label)
    if n is not None:
        return const(n)
    if is_var(node):
        return env.get(label, {label: 1})
    if label.startswith("prim ") and len(node.kids) in (1, 2):
        p = label[len("prim "):]
        return linear_op(p, node.kids, env)
    parts = call_parts(node)
    if parts:
        fn, _, args = parts
        canon = C.canonical(fn)
        if canon == C.ADD and len(args) == 2:
            a, b = linear(args[0], env), linear(args[1], env)
            return plus(a, b) if a is not None and b is not None else None
        if canon == C.SUB and len(args) == 2:
            a, b = linear(args[0], env), linear(args[1], env)
            return plus(a, b, -1) if a is not None and b is not None else None
        if canon == C.MUL and len(args) == 2:
            a, b = linear(args[0], env), linear(args[1], env)
            if a is not None and b is not None:
                if set(a) <= {1}:
                    return {k: a.get(1, 0) * v for k, v in b.items()}
                if set(b) <= {1}:
                    return {k: b.get(1, 0) * v for k, v in a.items()}
            return None
        if (fn in MEASURE_NAMES or prim_of(fn) in PRIM_MEASURES or canon == "Array.length") and len(args) == 1 and container(args[0], env):
            return {f"len({container(args[0], env)})": 1}
    return None


def linear_op(p, kids, env):
    if p in PRIM_MEASURES and len(kids) == 1 and container(kids[0], env):
        return {f"len({container(kids[0], env)})": 1}
    if p in ("i32_add", "i32_sub") and len(kids) == 2:
        a, b = linear(kids[0], env), linear(kids[1], env)
        if a is None or b is None:
            return None
        return plus(a, b, 1 if p == "i32_add" else -1)
    return None


def container(node, env):
    """A container's name: a variable, through `let`s that rename it, or a
    field of one, `r.items`; None for anything else."""
    if is_var(node):
        return env.get(("alias", node.label), node.label)
    if node.label.startswith("access .") and len(node.kids) == 1:
        inner = container(node.kids[0], env)
        if inner is not None:
            return inner + node.label[len("access "):]
    return None


# ---------------------------------------------------------------- formulas
# A formula is ("ge", term) meaning term >= 0, ("and", [..]), ("or", [..]),
# ("not", f), ("true",), or None when it cannot be read.


def ge(a, b):
    return ("ge", plus(a, b, -1))


def gt(a, b):
    return ("ge", plus(plus(a, b, -1), const(-1)))


def comparison(node, env):
    parts = call_parts(node)
    op = None
    if parts:
        fn, wits, args = parts
        if fn in ORDS and wits and wits[0].label == "Basics.$i$Ord$Int":
            op = ORDS[fn]
        elif fn == C.EQ:
            op = "=="
        elif prim_of(fn) == "i32_lt":
            op = "<"
        elif prim_of(fn) == "i32_eq":
            op = "=="
    elif node.label in ("prim i32_lt", "prim i32_eq") and len(node.kids) == 2:
        op = "<" if node.label.endswith("lt") else "=="
        args = node.kids
    if op is None or len(args) != 2:
        return None
    a, b = linear(args[0], env), linear(args[1], env)
    if a is None or b is None:
        return ("unknown",)
    return {
        "<": gt(b, a),
        "<=": ge(b, a),
        ">": gt(a, b),
        ">=": ge(a, b),
        "==": ("and", [ge(a, b), ge(b, a)]),
    }[op]


def boolean(node, env):
    """A Bool expression as a formula; ("unknown",) when it is not readable."""
    label = node.label
    if label.startswith("Basics.True"):
        return ("true",)
    if label.startswith("Basics.False"):
        return ("not", ("true",))
    c = comparison(node, env)
    if c is not None:
        return c
    parts = call_parts(node)
    if parts and parts[0] == "Basics.not" and len(parts[2]) == 1:
        return ("not", boolean(parts[2][0], env))
    if label == "case" and node.kids:
        scrut = boolean(node.kids[0], env)
        alts = alternatives(node)
        if alts is not None and "True" in alts and "False" in alts:
            t, f = boolean(alts["True"], env), boolean(alts["False"], env)
            return ("or", [("and", [scrut, t]), ("and", [("not", scrut), f])])
    return ("unknown",)


def attach(node):
    """The dump writes `of` at its `case`'s indentation and `in` at its
    `let`'s, so `parse` reads them as siblings: make each a child of the node
    it closes."""
    kids = []
    for kid in node.kids:
        attach(kid)
        if kids and ((kid.label == "of" and kids[-1].label == "case") or (kid.label == "in" and kids[-1].label in ("let", "letrec"))):
            kids[-1].kids.append(kid)
        else:
            kids.append(kid)
    node.kids = kids


def alternatives(case):
    """{"True": body, "False": body} of a case on Bool, else None."""
    out = {}
    ofs = [k for k in case.kids if k.label == "of"]
    if not ofs:
        return None
    for kid in ofs[0].kids:
        if kid.label == "of":
            continue
        if kid.label.startswith("Basics.True") and kid.label.endswith("->") and kid.kids:
            out["True"] = kid.kids[0]
        elif kid.label.startswith("Basics.False") and kid.label.endswith("->") and kid.kids:
            out["False"] = kid.kids[0]
        elif kid.label.endswith("->"):
            return None
    return out or None


# ---------------------------------------------------------------- SMT


class Z3:
    def __init__(self, path):
        self.p = subprocess.Popen([path, "-in"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.send("(set-logic ALL)")
        self.calls = 0

    def send(self, text):
        self.p.stdin.write(text + "\n")

    def valid(self, facts, goal):
        """Whether `facts` imply `goal`, every atom in Int's range."""
        self.calls += 1
        atoms = set()
        for f in facts + [goal]:
            atoms |= atoms_of(f)
        lines = ["(push 1)"]
        for a in sorted(atoms):
            name = smt_name(a)
            lines.append(f"(declare-const {name} Int)")
            low = 0 if a.startswith("len(") else -(2**31)
            lines.append(f"(assert (and (<= {num(low)} {name}) (<= {name} {MAX})))")
        for f in facts:
            lines.append(f"(assert {smt(f)})")
        lines.append(f"(assert (not {smt(goal)}))")
        lines.append("(check-sat)")
        lines.append("(pop 1)")
        self.send("\n".join(lines))
        answer = self.p.stdout.readline().strip()
        return answer == "unsat"


def num(n):
    return str(n) if n >= 0 else f"(- {-n})"


def smt_name(atom):
    return "|" + atom + "|"


def term_smt(t):
    parts = []
    for k, v in sorted(t.items(), key=lambda kv: str(kv[0])):
        if k == 1:
            parts.append(num(v))
        else:
            parts.append(f"(* {num(v)} {smt_name(k)})")
    if not parts:
        return "0"
    return "(+ " + " ".join(parts) + ")" if len(parts) > 1 else parts[0]


def smt(f):
    tag = f[0]
    if tag == "ge":
        return f"(>= {term_smt(f[1])} 0)"
    if tag == "and":
        return "(and " + " ".join(smt(x) for x in f[1]) + " true)"
    if tag == "or":
        return "(or " + " ".join(smt(x) for x in f[1]) + " false)"
    if tag == "not":
        return f"(not {smt(f[1])})"
    if tag == "true":
        return "true"
    raise ValueError(f)


def atoms_of(f):
    tag = f[0]
    if tag == "ge":
        return {k for k in f[1] if k != 1}
    if tag in ("and", "or"):
        out = set()
        for x in f[1]:
            out |= atoms_of(x)
        return out
    if tag == "not":
        return atoms_of(f[1])
    return set()


def clean(f):
    """`f` with unknown parts replaced so that it stays sound as a fact:
    an unknown is dropped from an `and`, and makes an `or` or a `not`
    unknown, which as a fact is no fact."""
    tag = f[0]
    if tag in ("ge", "true"):
        return f
    if tag == "unknown":
        return None
    if tag == "and":
        kept = [clean(x) for x in f[1]]
        kept = [x for x in kept if x is not None]
        return ("and", kept)
    if tag == "or":
        kept = [clean_exact(x) for x in f[1]]
        return None if any(x is None for x in kept) else ("or", kept)
    if tag == "not":
        inner = clean_exact(f[1])
        return None if inner is None else ("not", inner)
    return None


def clean_exact(f):
    """`f` if it has no unknown part at all, else None."""
    tag = f[0]
    if tag in ("ge", "true"):
        return f
    if tag == "unknown":
        return None
    if tag in ("and", "or"):
        kept = [clean_exact(x) for x in f[1]]
        return None if any(x is None for x in kept) else (tag, kept)
    if tag == "not":
        inner = clean_exact(f[1])
        return None if inner is None else ("not", inner)
    return None


# ---------------------------------------------------------------- walking


class Site:
    def __init__(self, kind, facts, payload):
        self.kind, self.facts, self.payload = kind, facts, payload
        self.subject = None


def min_max(node, env):
    """("min" | "max", a, b) for `min a b` or `max a b` at Int, else None."""
    parts = call_parts(node)
    if parts:
        fn, wits, args = parts
        if fn in ("Basics.min", "Basics.max") and wits and wits[0].label == "Basics.$i$Ord$Int" and len(args) == 2:
            a, b = linear(args[0], env), linear(args[1], env)
            if a is not None and b is not None:
                return fn[len("Basics."):], a, b
    return None


def is_subject(case, site):
    """Whether `site`'s read is `case`'s subject."""
    scrut = case.kids[0]
    parts = call_parts(scrut)
    if not parts:
        return False
    _, _, args = parts
    idx, cont = site.payload[0], site.payload[1]
    return any(a is idx for a in args) and any(a is cont for a in args)


def calls_self(node, self_names):
    return any(n.label in self_names for n in C.walk(node))


def walk_function(body, params, self_names, env, facts, sites):
    """Collect reads, self-calls and other calls with the facts that hold."""
    label = body.label
    if label == "case" and body.kids:
        scrut = body.kids[0]
        walk_function(scrut, params, self_names, env, facts, sites)
        alts = alternatives(body)
        if alts is not None:
            f = boolean(scrut, env)
            for name, alt in alts.items():
                fact = f if name == "True" else ("not", f)
                c = clean(fact)
                walk_function(alt, params, self_names, env, facts + ([c] if c else []), sites)
            return
        before = len(sites)
        for kid in body.kids[1:]:
            walk_function(kid, params, self_names, env, facts, sites)
        # A read that is this case's subject, `when Array.get i a is`: say so,
        # and whether its `Nothing` branch goes round the loop again.
        mine = [x for x in sites[:before] if x.kind == "read" and x.payload[0] is not None and is_subject(body, x)]
        if mine:
            nothing = [alt for of in body.kids if of.label == "of" for alt in of.kids if "Nothing" in alt.label]
            recurses = any(calls_self(alt, self_names) for alt in nothing)
            for x in mine:
                x.subject = "nothing recurses" if recurses else "nothing ends"
        return
    if label == "of":
        for alt in body.kids:
            for kid in alt.kids:
                walk_function(kid, params, self_names, env, facts, sites)
        return
    if label == "let" or label == "letrec":
        new_env, new_facts = dict(env), list(facts)
        bound = body.kids[:-1] if label == "let" else body.kids
        for b in body.kids:
            if b.label.endswith(" =") and b.kids:
                name = b.label[: -len(" =")]
                value = b.kids[0]
                t = linear(value, new_env)
                mm = min_max(value, new_env)
                if t is not None:
                    new_facts.append(("and", [ge({name: 1}, t), ge(t, {name: 1})]))
                elif mm is not None:
                    which, a, b = mm
                    v = {name: 1}
                    if which == "min":
                        new_facts.append(("and", [ge(a, v), ge(b, v), ("or", [("and", [ge(v, a)]), ("and", [ge(v, b)])])]))
                    else:
                        new_facts.append(("and", [ge(v, a), ge(v, b), ("or", [("and", [ge(a, v)]), ("and", [ge(b, v)])])]))
                elif container(value, new_env) is not None:
                    new_env[("alias", name)] = container(value, new_env)
                walk_function(value, params, self_names, new_env, new_facts, sites)
            elif b.label == "in" and b.kids:
                walk_function(b.kids[0], params, self_names, new_env, new_facts, sites)
            elif not b.label.endswith(" =") and b.label != "in":
                walk_function(b, params, self_names, new_env, new_facts, sites)
        return
    parts = call_parts(body)
    if parts:
        fn, _, args = parts
        read = READS.get(fn) or PRIM_READS.get(prim_of(fn) or "")
        if read and len(args) > max(read):
            sites.append(Site("read", facts, (args[read[0]], args[read[1]], env, fn)))
        if fn in self_names:
            sites.append(Site("self", facts, (args, env)))
    if label.startswith("prim ") and prim_of(label) in PRIM_READS and len(body.kids) == 2:
        read = PRIM_READS[prim_of(label)]
        sites.append(Site("read", facts, (body.kids[read[0]], body.kids[read[1]], env, label)))
    for kid in body.kids:
        walk_function(kid, params, self_names, env, facts, sites)


def functions(name, module, tree):
    """(qualified name, params, body) of every top-level function."""
    for node in tree.kids:
        if node.label.endswith(" =") and node.kids and node.kids[0].label.startswith("\\"):
            lam = node.kids[0]
            if lam.label.startswith("\\wit"):
                if not lam.kids or not lam.kids[0].label.startswith("\\"):
                    continue
                lam = lam.kids[0]
            params = [p.strip() for p in lam.label[1:].rstrip("->").strip().split(",")]
            if lam.kids:
                yield module + "." + node.label[: -len(" =")], params, lam.kids[0]


def calls_to(qname, tree, env=None):
    """Every call to `qname` in `tree` outside its own definition, with facts."""
    out = []
    own = qname.rsplit(".", 1)[1] + " ="
    for node in tree.kids:
        if not node.label.endswith(" =") or not node.kids or node.label == own:
            continue
        sites = []
        lam = node.kids[0]
        body = lam
        while body.label.startswith("\\") and body.kids:
            body = body.kids[0]
        walk_calls(body, qname, {}, [], sites)
        caller = module_of(qname) + "." + node.label[: -len(" =")]
        for site in sites:
            site.caller = caller
        out += sites
    return out


def module_of(qname):
    return qname.rsplit(".", 1)[0]


def walk_calls(body, qname, env, facts, sites):
    sub = []
    walk_function(body, [], {qname}, env, facts, sub)
    sites += [s for s in sub if s.kind == "self"]


# ---------------------------------------------------------------- Houdini


def instantiate(fact, mapping):
    """`fact` over a loop's parameters, read at a call: each parameter
    replaced by its argument's term, `len(p)` by the argument container's."""
    tag = fact[0]
    if tag == "ge":
        out = {}
        for k, v in fact[1].items():
            if k == 1:
                out[1] = out.get(1, 0) + v
                continue
            repl = mapping.get(k)
            if repl is None:
                return None
            out = plus(out, {kk: vv * v for kk, vv in repl.items()})
        return ("ge", out)
    if tag == "and":
        parts = [instantiate(x, mapping) for x in fact[1]]
        return None if any(p is None for p in parts) else ("and", parts)
    return None


def candidates(ints, conts):
    out = []
    for x in ints:
        out.append(("0 <= " + x, ge({x: 1}, const(0))))
        out.append(("0 < " + x, gt({x: 1}, const(0))))
        for c in conts:
            L = {f"len({c})": 1}
            out.append((f"{x} <= len {c}", ge(L, {x: 1})))
            out.append((f"{x} < len {c}", gt(L, {x: 1})))
            out.append((f"{x} == len {c}", ("and", [ge(L, {x: 1}), ge({x: 1}, L)])))
    for x, y in itertools.permutations(ints, 2):
        out.append((f"{x} <= {y}", ge({y: 1}, {x: 1})))
        out.append((f"{x} < {y}", gt({y: 1}, {x: 1})))
    for x, y in itertools.combinations(ints, 2):
        out.append((f"{x} == {y}", ("and", [ge({y: 1}, {x: 1}), ge({x: 1}, {y: 1})])))
    for c, d in itertools.combinations(conts, 2):
        Lc, Ld = {f"len({c})": 1}, {f"len({d})": 1}
        out.append((f"len {c} == len {d}", ("and", [ge(Lc, Ld), ge(Ld, Lc)])))
    return out


def mapping_for(params, args, env, ints, conts):
    m = {}
    for p, a in zip(params, args):
        if p in ints:
            t = linear(a, env)
            if t is not None:
                m[p] = t
        if p in conts and container(a, env):
            m[f"len({p})"] = {f"len({container(a, env)})": 1}
    return m


def houdini(z3, params, ints, conts, selfs, entries, enclosing):
    cands = candidates(ints, conts)
    changed = True
    while changed and cands:
        changed = False
        kept = []
        for name, fact in cands:
            ok = True
            for site in entries:
                args, env = site.payload
                inst = instantiate(fact, mapping_for(params, args, env, ints, conts))
                around = [f for _, f in enclosing.get(site.caller, [])]
                if inst is None or not z3.valid(around + site.facts, inst):
                    ok = False
                    break
            if ok:
                for site in selfs:
                    args, env = site.payload
                    inst = instantiate(fact, mapping_for(params, args, env, ints, conts))
                    if inst is None or not z3.valid([f for _, f in cands] + site.facts, inst):
                        ok = False
                        break
            if ok:
                kept.append((name, fact))
            else:
                changed = True
        cands = kept
    return cands


# ---------------------------------------------------------------- main


def render_read(site):
    idx, cont, env, fn = site.payload
    return f"{fn} [{C.render(idx)}] of {C.render(cont)}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--z3", required=True)
    ap.add_argument("--show", type=int, default=0)
    ap.add_argument("--only", help="print one function's facts and inference")
    ap.add_argument("--unchecked", action="store_true", help="list every unchecked read left open")
    ap.add_argument("dirs", nargs="+")
    args = ap.parse_args()
    seen = {}
    for d in args.dirs:
        for path in sorted(pathlib.Path(d).glob("*.core")):
            seen.setdefault(path.name, path)
    trees = {}
    for name, path in sorted(seen.items()):
        tree = C.parse(path.read_text().splitlines())
        attach(tree)
        module = name[: -len(".core")].split(".", 1)[1]
        trees[name] = (module, tree)
        C.find_wrappers(module, tree)
    z3 = Z3(args.z3)
    verdicts = collections.Counter()
    by_package = collections.Counter()
    loops = collections.Counter()
    examples = collections.defaultdict(list)
    infos = []
    for name, (module, tree) in sorted(trees.items()):
        package = name.split(".")[0]
        for qname, params, body in functions(name, module, tree):
            if qname in C.WRAPPERS:
                continue  # a one-primitive wrapper is the primitive, not a reader of it
            sites = []
            walk_function(body, params, {qname}, {}, [], sites)
            reads = [s for s in sites if s.kind == "read"]
            selfs = [s for s in sites if s.kind == "self"]
            if not reads and not selfs:
                continue
            info = {"qname": qname, "package": package, "params": params, "reads": reads, "selfs": selfs, "sites": sites}
            if selfs:
                conts = sorted({p for p in params if any(f"len({p})" in atoms_of(f) for s in sites for f in s.facts)}
                               | {p for p in params for s in reads if container(s.payload[1], s.payload[2]) == p})
                ints = sorted({p for p in params if p not in conts and any(p in atoms_of(f) for s in sites for f in s.facts)}
                              | {p for p in params if p not in conts for s in reads if (linear(s.payload[0], s.payload[2]) or {}).get(p)})
                info.update(conts=conts, ints=ints, entries=calls_to(qname, tree))
            infos.append(info)
    # Invariants, outer loops' feeding the entries of loops they call, until
    # nothing changes (three rounds at most).
    invariants = {}
    for _ in range(3):
        before = {k: [n for n, _ in v] for k, v in invariants.items()}
        for info in infos:
            if info["selfs"] and info["entries"]:
                invariants[info["qname"]] = houdini(z3, info["params"], info["ints"], info["conts"], info["selfs"], info["entries"], invariants)
        if before == {k: [n for n, _ in v] for k, v in invariants.items()}:
            break
    for info in infos:
        qname, reads, selfs = info["qname"], info["reads"], info["selfs"]
        if not reads:
            continue
        invariant = invariants.get(qname, [])
        if selfs:
            loops["with an entry call" if info["entries"] else "no entry call in its module"] += 1
        if args.only == qname:
            for s_ in info["sites"]:
                print(s_.kind, "facts:", [smt(f) for f in s_.facts])
            print("ints", info.get("ints"), "conts", info.get("conts"), "invariant", [n for n, _ in invariant])
        for s in reads:
            idx, cont, env, fn = s.payload
            t = linear(idx, env)
            if t is None or container(cont, env) is None:
                verdict = "open: index or container not linear"
            else:
                goal = ("and", [ge(t, const(0)), gt({f"len({container(cont, env)})": 1}, t)])
                if z3.valid(s.facts, goal):
                    verdict = "path"
                elif invariant and z3.valid([f for _, f in invariant] + s.facts, goal):
                    verdict = "loop"
                elif selfs and s.subject == "nothing ends":
                    verdict = "open: in a loop, its Nothing ends the loop"
                elif selfs:
                    verdict = "open: in a loop"
                else:
                    verdict = "open: not in a loop"
            kind = "unchecked" if (fn in PRIM_READS or prim_of(fn) in PRIM_READS or fn.startswith("prim ")) else "Maybe"
            verdicts[(kind, verdict)] += 1
            by_package[(info["package"], verdict.split(":")[0])] += 1
            if args.unchecked and kind == "unchecked" and verdict not in ("path", "loop"):
                print(f"UNCHECKED {verdict}: {qname} read {render_read(s)} | invariant {', '.join(n for n, _ in invariant) or '-'}")
            if len(examples[verdict]) < args.show:
                examples[verdict].append(f"{qname}: {render_read(s)} | {', '.join(n for n, _ in invariant) or '-'}")
    total = sum(verdicts.values())
    print(f"modules: {len(trees)}; reads: {total}; solver calls: {z3.calls}")
    print(f"loops with reads: {dict(loops)}")
    for (kind, verdict), n in sorted(verdicts.items()):
        print(f"  {kind:10} {verdict:38} {n:5}")
    print("by package (path / loop / open):")
    packages = sorted({p for p, _ in by_package})
    for p in packages:
        print(f"  {p:48} {by_package[(p, 'path')]:4} {by_package[(p, 'loop')]:4} {by_package[(p, 'open')]:4}")
    for verdict, ex in sorted(examples.items()):
        print(f"\n## {verdict}")
        for e in ex:
            print("  " + e)


if __name__ == "__main__":
    main()
