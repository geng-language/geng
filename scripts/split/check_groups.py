#!/usr/bin/env python3
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from order import place
from layers import layers
from sections import sccs
from collections import defaultdict
def assign(path, order, group, core_mod, top_mod):
    header,its,g,owner,big,lay=layers(path)
    for k,l in lay.items():
        if l=='lower' and its[k]['kind']=='type': its[k]['sec']='TYPES'
    p=place(its,g,lay,order)
    mod={}
    for k,l in lay.items():
        mod[k]=core_mod if l=='core' else top_mod if l=='upper' else group[order[p[k]]]
    return header,its,g,owner,lay,mod
def report(its,g,mod):
    ms=sorted(set(mod.values())); idx={m:i for i,m in enumerate(ms)}
    G=defaultdict(set); size=defaultdict(int)
    for k,m in mod.items():
        size[m]+=len(its[k]['lines'])
        for o in g[k]:
            if o in mod and mod[o]!=m: G[idx[m]].add(idx[mod[o]])
    cyc=[[ms[i] for i in c] for c in sccs(len(ms),G) if len(c)>1]
    for m in ms: print(f"{m:12}{size[m]:6}")
    print('cycles',cyc)
    return cyc
