#!/usr/bin/env python3
"""scan.py <passed-dir> [module-glob-regex]: every call in post-pass Core to a
Dict/Set function that makes a new version, with the chain of lambdas around
it: a join loop ($tN), a case join ($jN), a let-bound local function, a
top-level definition, or an anonymous lambda passed as argument N to a named
function. Prints TSV: module, top-level def, callee, chain (innermost first)."""
import re, sys, os
UPD = re.compile(r'^\s*((?:Dict|Set)\.(?:setHelp|set|insert|update|updateHelp|remove|removeHelp|union|fromArray|keepIf|diff|intersect|mapAndKeepJust|partition|map|toggle)(?:\$[A-Za-z0-9$]*)?)\s*$')
LAM = re.compile(r'^(\s*)\\.*->\s*$')
def ind(l): return len(l) - len(l.lstrip(' '))
def scan(path, mod):
    lines = open(path).read().split('\n')
    out = []
    top = None
    for i, l in enumerate(lines):
        if re.match(r'^[a-z_$][A-Za-z0-9_$]* =\s*$', l):
            top = l.split()[0]
        m = UPD.match(l)
        if not m or top is None:
            continue
        # A reference used as a value (e.g. `Dict.set$...` passed to a fold) vs called.
        prev = next(lines[j] for j in range(i - 1, -1, -1) if lines[j].strip())
        called = prev.strip() == 'app' and ind(prev) == ind(l) - 2
        chain = []
        cur = ind(l)
        for j in range(i - 1, -1, -1):
            lj = lines[j]
            if not lj.strip() or ind(lj) >= cur:
                continue
            mm = LAM.match(lj)
            if mm:
                cur = ind(lj)
                k = j - 1
                while not lines[k].strip(): k -= 1
                p = lines[k]
                ps = p.strip()
                if re.match(r'^\$t\d+ =$', ps):
                    chain.append('LOOP ' + ps[:-2])
                elif re.match(r'^\$j\d+ =$', ps):
                    chain.append('casejoin')
                elif ind(p) == 0:
                    chain.append('top ' + ps[:-2])
                    break
                elif ps.endswith(' ='):
                    chain.append('local ' + ps[:-2])
                else:
                    # an argument: find the `app` above at ind-2 and its callee
                    a = k
                    argn = 0
                    while a >= 0 and not (lines[a].strip() == 'app' and ind(lines[a]) == ind(lj) - 2):
                        if ind(lines[a]) == ind(lj) and lines[a].strip():
                            argn += 1
                        a -= 1
                    callee = lines[a + 1].strip() if a >= 0 else '?'
                    chain.append(f'arg{argn - 1} of {callee}' if a >= 0 else 'lambda?')
            else:
                cur = ind(lj)
        out.append((mod, top, m.group(1) + ('' if called else ' (as value)'), ' < '.join(chain)))
    return out
d = sys.argv[1]
rx = re.compile(sys.argv[2] if len(sys.argv) > 2 else '.')
for f in sorted(os.listdir(d)):
    if f.endswith('.core') and rx.search(f):
        for row in scan(os.path.join(d, f), f[:-5]):
            print('\t'.join(row))
