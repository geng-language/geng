#!/usr/bin/env python3
"""Choose an order of a module's sections (bottom first) and place each lower
item at min(its section, the lowest module that uses it), so every edge
points down. Search the order by adjacent swaps to minimise moved lines."""
import sys, random
from collections import defaultdict
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from layers import layers

def place(its,g,lay,order):
    pos={s:i for i,s in enumerate(order)}
    users=defaultdict(set)
    for k in lay:
        for o in g[k]: users[o].add(k)
    p={}
    for k,l in lay.items():
        if l=='core': p[k]=len(order)      # core above all lower modules
        elif l=='upper': p[k]=len(order)+1
        else: p[k]=pos[its[k]['sec']]
    changed=True
    while changed:
        changed=False
        for k in lay:
            if lay[k]!='lower': continue
            for u in users[k]:
                if p[u]<p[k]: p[k]=p[u]; changed=True
    return p

def cost(its,lay,p,order):
    pos={s:i for i,s in enumerate(order)}
    return sum(len(its[k]['lines']) for k in lay if lay[k]=='lower' and p[k]!=pos[its[k]['sec']])

def search(path, seed_order=None, iters=3000):
    header,its,g,owner,big,lay=layers(path)
    for k,l in lay.items():
        if l=='lower' and its[k]['kind']=='type': its[k]['sec']='TYPES'
    secs=['TYPES']
    for k,l in lay.items():
        if l=='lower' and its[k]['sec'] not in secs: secs.append(its[k]['sec'])
    order=seed_order or secs[:]
    best=cost(its,lay,place(its,g,lay,order),order)
    rnd=random.Random(1)
    for _ in range(iters):
        i,j=sorted(rnd.sample(range(1,len(order)),2))
        o2=order[:]; o2[i],o2[j]=o2[j],o2[i]
        c=cost(its,lay,place(its,g,lay,o2),o2)
        if c<=best: order,best=o2,c
    return header,its,g,owner,lay,order,place(its,g,lay,order),best

if __name__=='__main__':
    header,its,g,owner,lay,order,p,best=search(sys.argv[1])
    print('moved lines',best,'order (bottom first)',order)
    size=defaultdict(int)
    for k,l in lay.items():
        name='CORE' if l=='core' else 'TOP' if l=='upper' else order[p[k]]
        size[name]+=len(its[k]['lines'])
    for s in order+['CORE','TOP']: print(f"{s:14}{size[s]:6}")
