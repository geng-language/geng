#!/usr/bin/env python3
"""Every item of the original (but section headers) appears verbatim in
exactly one of the new files, and the new files hold nothing else but module
headers, docs, imports and section headers."""
import sys,glob,re
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from defs import items
orig=sys.argv[1]; files=sys.argv[2:]
header,its=items(orig)
texts={f:open(f).read() for f in files}
bad=0
for it in its:
    if it['kind']=='section': continue
    t='\n'.join(it['lines']).strip('\n')
    if not t.strip(): continue
    n=sum(s.count(t) for s in texts.values())
    if n!=1: bad+=1; print('count',n,it['kind'],it['name'],repr(t[:60]))
print('items checked',len(its),'problems',bad)
total_orig=len(open(orig).read().split('\n'))
print('lines orig',total_orig,'new',sum(s.count('\n') for s in texts.values()))
