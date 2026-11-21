#!/usr/bin/env python3
import sys
from collections import defaultdict
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from defs import items, graph
from sections import sccs
def layers(path):
    header,its=items(path)
    g,owner=graph(its)
    comps=sccs(len(its),g); big=set(max(comps,key=len))
    # reaches big?
    memo={}
    def reaches(k,seen=None):
        if k in big: return True
        if k in memo: return memo[k]
        memo[k]=False
        r=any(reaches(o) for o in g[k])
        memo[k]=r; return r
    lay={}
    for k,it in enumerate(its):
        if it['kind'] in('section','loose'): continue
        lay[k]='core' if k in big else ('upper' if reaches(k) else 'lower')
    return header,its,g,owner,big,lay
if __name__=='__main__':
    header,its,g,owner,big,lay=layers(sys.argv[1])
    tot=defaultdict(lambda:defaultdict(int))
    for k,l in lay.items(): tot[its[k]['sec']][l]+=len(its[k]['lines'])
    for s,d in tot.items(): print(f"{s:30}", dict(d))
    print('upper:',[its[k]['name'] for k,l in lay.items() if l=='upper'])
