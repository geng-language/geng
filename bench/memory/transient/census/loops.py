#!/usr/bin/env python3
"""loops.py <passed-dir> [regex]: top-level definitions with a join loop ($tN)
whose type has a Dict or Set among its arguments (the loop's parameters are
the function's, for a self tail call) — whether or not the loop updates it."""
import re, os, sys
d = sys.argv[1]; rx = re.compile(sys.argv[2] if len(sys.argv) > 2 else '.')
for f in sorted(os.listdir(d)):
    if not f.endswith('.core') or not rx.search(f): continue
    L = open(os.path.join(d, f)).read().split('\n')
    sig = {}
    for i, l in enumerate(L):
        m = re.match(r'^([a-z_$][A-Za-z0-9_$]*) : (.*)$', l)
        if m: sig[m.group(1)] = m.group(2)
    top = None; seen = set()
    for i, l in enumerate(L):
        m = re.match(r'^([a-z_$][A-Za-z0-9_$]*) =\s*$', l)
        if m: top = m.group(1)
        if top and l.strip().startswith('$t') and l.strip().endswith(' =') and top not in seen:
            s = sig.get(top, '')
            args = s.rsplit('->', 1)[0] if '->' in s else ''
            if re.search(r'\b(Dict\.Dict|Set\.Set)\b', args):
                seen.add(top)
                print(f"{f[:-5]}\t{top}\t{L[i+1].strip()}\t{s[:160]}")
