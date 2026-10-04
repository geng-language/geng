#!/usr/bin/env python3
"""Every call in an emitted program.c to a Dict/Set function that builds a new
version, with the enclosing C function, the nearest #line, and whether the
enclosing function has a join label (a tail loop) and whether the call sits
after a geng_join_N label."""
import re, sys
path = sys.argv[1]
pat = re.compile(sys.argv[2] if len(sys.argv) > 2 else
    r'\b(g_core__(?:Dict__(?:setHelp|set|insert|update|updateHelp|remove|removeHelp|keepIf|diff|intersect|union|map|filter|fromArray|singleton)|Set__(?:set|insert|remove|keepIf|union|diff|intersect|fromArray|map|singleton))[A-Za-z0-9_]*)\(')
fn = None; line = None; joins = 0
defre = re.compile(r'^static [^;]*?\b(g_[A-Za-z0-9_]+|geng_[A-Za-z0-9_]+)\(.*\{$')
for raw in open(path):
    m = defre.match(raw)
    if m:
        fn = m.group(1); joins = 0; continue
    if raw.startswith('#line'):
        line = raw.split(None, 1)[1].strip(); continue
    if raw.startswith('geng_join_') and not raw.startswith('geng_join_end'):
        joins += 1
    for c in pat.finditer(raw):
        if fn and fn.startswith(c.group(1).split('_d')[0]) and False:
            pass
        print(f"{fn}\t{c.group(1)}\t{line}\tafter_join={joins}")
