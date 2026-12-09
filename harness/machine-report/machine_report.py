#!/usr/bin/env python3
"""A prototype (docs/m4-model-check.md §MK20): a step machine's
report, read from a module's Core dump (GENG_DUMP_IR), for a person or an LLM
writing or keeping a model of it.

Every path through an entry function's cases is followed, through the
module's own helpers and `let` bindings, keeping what each expression can
return: a case on a value known to be one constructor takes only its branch,
so a helper's constant argument, a helper that answers only some
constructors, and a `let` bound to a case are each followed exactly. Each
path is reported with the conditions taken along it (those the analysis
could not decide) and the constructors it builds of the types asked about:
the next place, the effect asked for, the outcome. A path through
`meant Reason.X` is marked as a fallback.

usage: machine_report.py CORE SOURCE ENTRY... --place T [--effect T]
       [--outcome T] [--json] [--coverage EDGES.tsv]
"""
import argparse, collections, json, re, sys

ap = argparse.ArgumentParser()
ap.add_argument("core")
ap.add_argument("source")
ap.add_argument("entry", nargs="+")
ap.add_argument("--place", action="append", default=[])
ap.add_argument("--effect", action="append", default=[])
ap.add_argument("--outcome", action="append", default=[])
ap.add_argument("--json", action="store_true")
ap.add_argument("--coverage")
ap.add_argument("--no-lines", action="store_true", help="leave source line numbers out, so two versions' reports diff cleanly")
args = ap.parse_args()

text = open(args.core).read()
src = open(args.source).read()
mod = re.search(r"^module (\S+)", text, re.M).group(1)


class Node:
    def __init__(self, line, indent):
        self.line, self.indent, self.kids = line, indent, []

    def flat(self):
        return " ".join([self.line] + [k.flat() for k in self.kids])


def parse(lines):
    root = Node("<root>", -1)
    stack = [root]
    for raw in lines:
        if not raw.strip():
            continue
        ind = len(raw) - len(raw.lstrip(" "))
        n = Node(raw.strip(), ind)
        while stack[-1].indent >= ind:
            stack.pop()
        stack[-1].kids.append(n)
        stack.append(n)
    return root


def exprs(nodes):
    """Sibling nodes grouped into expressions: `case` with its `of`, `let`
    with its `in`."""
    out, i = [], 0
    while i < len(nodes):
        if nodes[i].line in ("case", "let") and i + 1 < len(nodes) and nodes[i + 1].line in ("of", "in"):
            out.append([nodes[i], nodes[i + 1]])
            i += 2
        else:
            out.append([nodes[i]])
            i += 1
    return out


defs = {}
for m in re.finditer(r"^([a-z][A-Za-z0-9_]*) =\n(.*?)(?=^\S)", text, re.S | re.M):
    tree = parse(m.group(2).split("\n"))
    kids = tree.kids
    params = []
    if kids and kids[0].line.startswith("\\") and kids[0].line.endswith("->"):
        params = [p.strip() for p in kids[0].line[1:-2].split(",")]
        kids = kids[0].kids
    defs[m.group(1)] = (params, kids)


def ctors(tname):
    m = re.search(rf"^type {tname}\b[^\n]*\n((?:[ \t]+[^\n]*\n|\n)+)", src, re.M)
    if not m:
        return []
    return re.findall(r"^\s+[=|] ([A-Z][A-Za-z]*)", m.group(1), re.M)


kinds = {}
for role in ("place", "effect", "outcome"):
    for t in getattr(args, role):
        for c in ctors(t):
            kinds[c] = role

CTOR = re.compile(r"^\(?((?:[A-Z][A-Za-z0-9_]*\.)+)([A-Z][A-Za-z0-9_]*)#\d+")


def short(s):
    s = re.sub(r"#\d+", "", s)
    s = re.sub(rf"\b{re.escape(mod)}\.", "", s)
    s = re.sub(r"\b(Basics|Result|Maybe|Array|String|Dict)\.", lambda m: "" if m.group(1) in ("Basics", "Result", "Maybe") else m.group(0), s)
    s = re.sub(r"\bwitapp gt \$i\$Ord\$Int (\S+) (\S+)", r"\1 > \2", s)
    s = re.sub(r"\bwitapp (\w+) \$i\$\w+\$\w+ (\S+) (\S+)", r"\1 \2 \3", s)
    s = re.sub(r"\b(\d+)i32\b", r"\1", s)
    s = re.sub(r"\bapp ", "", s)
    s = re.sub(r"\baccess \.(\w+) (\w+)", r"\2.\1", s)
    return s.strip()


LIMIT = 20000

# an alternative: (conds tuple, built tuple, returned constructor or None)


def seq(exprlist, env, depth, stack):
    """Evaluate expressions one after another (arguments, a constructor's
    fields): their conditions and builds joined; no single return."""
    alts = [((), ())]
    for e in exprlist:
        mine = expr(e, env, depth, stack)
        alts = [(c1 + c2, b1 + b2) for (c1, b1) in alts for (c2, b2, _) in mine][:LIMIT]
    return [(c, b, None) for c, b in alts]


def expr(e, env, depth, stack):
    n = e[0]
    if n.line == "case" and len(e) == 2:
        return case(n.kids, e[1].kids, env, depth, stack)
    if n.line == "let" and len(e) == 2:
        inner = dict(env)
        for b in n.kids:
            bm = re.fullmatch(r"(\$?\w+) =", b.line)
            if bm:
                inner[bm.group(1)] = (b.kids, inner.copy(), None)
        body = exprs(e[1].kids)
        return expr(body[0], inner, depth, stack) if body else [((), (), None)]
    line = n.line
    if line.startswith("\\"):
        # a function passed on (to Array.keepIf, Task.andThen): its cases
        # are not this step's paths
        return [((), (), None)]
    if line == "app" and n.kids:
        groups = exprs(n.kids)
        fn, argx = groups[0][0], groups[1:]
        fm = re.fullmatch(rf"{re.escape(mod)}\.([a-z]\w*)", fn.line)
        if re.search(r"(^|\.)meant$", fn.line) and argx and argx[0][0].line.startswith("Reason."):
            rest = argx[1:]
            inner = rest[0] if len(rest) == 1 else None
            alts = expr([Node("app", 0)] if False else rest[0], env, depth, stack) if len(rest) == 1 else app_of(rest, env, depth, stack)
            return [((f"fallback {short(argx[0][0].line)}",) + c, b, r) for c, b, r in alts]
        if fm and fm.group(1) in defs and depth < 14 and fm.group(1) not in stack:
            params, body = defs[fm.group(1)]
            inner = {}
            for p, a in zip(params, argx):
                if len(a) == 1 and not a[0].kids and a[0].line in env:
                    inner[p] = env[a[0].line]
                else:
                    inner[p] = (a, env, None)
            bx = exprs(body)
            return expr(bx[0], inner, depth + 1, stack + (fm.group(1),)) if bx else [((), (), None)]
        return seq(argx, env, depth, stack)
    m = CTOR.match(line)
    if m:
        c = m.group(2)
        mine = (c,) if c in kinds else ()
        return [(cc, mine + b, c) for cc, b, _ in seq(exprs(n.kids), env, depth, stack)]
    if not n.kids and re.fullmatch(r"\$?[a-z]\w*", line) and line in env:
        nodes, benv, _ = env[line]
        if not nodes:
            return [((), (), None)]
        return expr(nodes if nodes[0].line in ("case", "let") and len(nodes) == 2 else [nodes[0]], benv, depth, stack)
    return seq(exprs(n.kids), env, depth, stack)


def app_of(groups, env, depth, stack):
    """`meant R f a b`: the call `f a b`."""
    synthetic = Node("app", 0)
    for g in groups:
        synthetic.kids.extend(g)
    return expr([synthetic], env, depth, stack)


def case(scrut, branches, env, depth, stack):
    sx = exprs(scrut)
    what = short(" ".join(s.flat() for s in scrut))
    outs = expr(sx[0], env, depth, stack) if sx else [((), (), None)]
    # a scrutinee whose returns are unknown on every path is a condition;
    # one known on a path takes the matching branch there
    result = []
    for sc, sb, ret in outs:
        for b in branches:
            pat = b.line[:-2].strip() if b.line.endswith("->") else b.line
            pm = CTOR.match(pat)
            if ret is not None:
                if pm and pm.group(2) != ret:
                    continue
                if not pm and pat != "_" and not re.fullmatch(r"[a-z]\w*", pat):
                    continue
                cond = ()
            else:
                cond = (f"{what} is {short(pat)}",)
            bx = exprs(b.kids)
            inner = env
            for c, bb, r in (expr(bx[0], inner, depth, stack) if bx else [((), (), None)]):
                result.append((sc + cond + c, sb + bb, r))
            if ret is not None:
                break
    return result[:LIMIT] or [((), (), None)]


rows = []
for entry in args.entry:
    params, body = defs[entry]
    bx = exprs(body)
    for conds, built, _ in expr(bx[0], {}, 0, (entry,)):
        frm = None
        rest = []
        for c in conds:
            m = re.match(r"^\S+\.pc is \(?([A-Z]\w*)", c)
            if m and frm is None:
                frm = m.group(1)
            else:
                rest.append(c)
        by = {r: [b for b in built if kinds.get(b) == r] for r in ("place", "effect", "outcome")}
        rows.append({"entry": entry, "from": frm, "when": rest, **by})

seen, uniq = set(), []
for r in rows:
    k = json.dumps(r, sort_keys=True)
    if k not in seen:
        seen.add(k)
        uniq.append(r)

cover = None
if args.coverage:
    cover = collections.defaultdict(set)
    for line in open(args.coverage):
        if line.startswith("EDGE"):
            _, e, _n = line.rstrip("\n").split("\t")
            a, b = re.match(r"(\S+) -\S*-> (\S+)", e).groups()
            cover[a].add(b)


def target(r):
    if r["place"]:
        return r["place"][-1]
    if r["outcome"]:
        return "Done " + r["outcome"][-1]
    return "-"


if args.json:
    print(json.dumps({"module": mod, "entries": args.entry,
                      "types": {t: ctors(t) for role in ("place", "effect", "outcome") for t in getattr(args, role)},
                      "paths": [{**r, "to": target(r)} for r in uniq]}, indent=1))
else:
    places = [c for t in args.place for c in ctors(t)]
    print(f"# {mod}.{', '.join(args.entry)}: {len(uniq)} paths\n")
    for role in ("place", "effect", "outcome"):
        for t in getattr(args, role):
            print(f"{role} type {t}: {', '.join(ctors(t))}")
    groups = collections.OrderedDict()
    for r in uniq:
        k = (r["from"] or r["entry"], ", ".join(r["effect"]) or "-", target(r))
        groups.setdefault(k, []).append(r)
    print(f"\n{len(groups)} transitions (from, effect asked, to), each with the conditions of its paths;")
    print("a condition is what the analysis could not decide; `_` is any other answer\n")
    for (frm, eff, to), rs in groups.items():
        flag = ""
        if cover is not None and to != "-" and not to.startswith("Done"):
            flag = "" if to in cover.get(frm, set()) else "   [never taken in the explorer]"
        fb = sorted({c for r in rs for c in r["when"] if c.startswith("fallback")})
        print(f"{frm} --{eff}--> {to}{flag}" + (f"   ({', '.join(fb)})" if fb else ""))
        conds = sorted({"; ".join(c for c in r["when"] if not c.startswith("fallback")) or "always" for r in rs}, key=lambda c: (len(c), c))
        for c in conds[:3]:
            print(f"    when {c}")
        if len(conds) > 3:
            print(f"    ... and {len(conds) - 3} more")
    meant = re.findall(r"^  (Reason\.\w+) at @\d+:(\d+):", text, re.M)
    if meant:
        lines = src.split("\n")
        print(f"\n{len(meant)} branches marked as fallbacks (`meant`), by source line:")
        for reason, ln in meant:
            at = "" if args.no_lines else f"{ln}: "
            print(f"    {at}{reason[7:]}: {lines[int(ln) - 1].strip()[:110]}")
    froms = {r["from"] for r in uniq}
    missing = [p for p in places if p not in froms]
    if missing:
        print(f"\nplaces with no branch of `{args.entry[0]}`: {', '.join(missing)}")
