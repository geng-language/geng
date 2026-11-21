#!/usr/bin/env python3
"""Read a .geng module: its header (up to the first section header), its
sections (at `-- NAME` lines in capitals), each section's top-level names,
and which sections each section refers to. Prints the graph and its SCCs."""
import re, sys
from collections import defaultdict

SECTION = re.compile(r'^-- ([A-Z][A-Z0-9 ,/&().\'-]*)$')

def strip(text):
    # drop block comments (nested), line comments, strings and chars
    out=[]; i=0; depth=0; n=len(text)
    while i<n:
        if text.startswith('{-',i): depth+=1; i+=2; continue
        if depth and text.startswith('-}',i): depth-=1; i+=2; continue
        if depth: i+=1; continue
        if text.startswith('--',i):
            j=text.find('\n',i); i=n if j<0 else j; continue
        if text.startswith('"""',i):
            j=text.find('"""',i+3); i=n if j<0 else j+3; out.append(' ""'); continue
        if text[i]=='"':
            j=i+1
            while j<n and text[j]!='"':
                j+= 2 if text[j]=='\\' else 1
            i=j+1; out.append(' ""'); continue
        if text[i]=="'" and i+2<n and (text[i+2]=="'" or text[i+1]=='\\'):
            j=text.find("'",i+2 if text[i+1]!='\\' else i+3); i=j+1; continue
        out.append(text[i]); i+=1
    return ''.join(out)

def parse(path):
    lines=open(path).read().split('\n')
    heads=[(i,m.group(1)) for i,l in enumerate(lines) if (m:=SECTION.match(l))]
    header='\n'.join(lines[:heads[0][0]])
    secs=[]
    for k,(i,name) in enumerate(heads):
        end=heads[k+1][0] if k+1<len(heads) else len(lines)
        secs.append({'name':name,'start':i,'end':end,'text':'\n'.join(lines[i:end])})
    for s in secs:
        code=strip(s['text'])
        vals=set(re.findall(r'^([a-z][A-Za-z0-9_]*)\b[^\n]*?(?::|=)',code,re.M))
        types=set(); ctors=set(); typeof={}
        for m in re.finditer(r'^type\s+(alias\s+)?([A-Z]\w*)[^\n]*\n?((?:[ \t]+[^\n]*\n?|\n)*)',code,re.M):
            t=m.group(2); types.add(t)
            if not m.group(1):
                for c in re.findall(r'(?:=|\|)\s*([A-Z]\w*)',m.group(0)): ctors.add(c); typeof[c]=t
        s['vals']=vals; s['types']=types; s['ctors']=ctors; s['typeof']=typeof
        s['code']=code
        s['idents']=set(re.findall(r'(?<![.\w])([A-Za-z_][A-Za-z0-9_]*)',code))
        s['fields']=set(re.findall(r'\.([a-z]\w*)',code))
    return header,secs

def deps(secs):
    owner={}
    for k,s in enumerate(secs):
        for n in s['vals']|s['types']|s['ctors']: owner.setdefault(n,k)
    g=defaultdict(set); why=defaultdict(set)
    for k,s in enumerate(secs):
        for n in s['idents']:
            o=owner.get(n)
            if o is not None and o!=k:
                g[k].add(o); why[(k,o)].add(n)
    return g,why,owner

def sccs(n,g):
    idx={};low={};st=[];on=set();out=[];c=[0]
    def go(v):
        idx[v]=low[v]=c[0];c[0]+=1;st.append(v);on.add(v)
        for w in g[v]:
            if w not in idx: go(w); low[v]=min(low[v],low[w])
            elif w in on: low[v]=min(low[v],idx[w])
        if low[v]==idx[v]:
            comp=[]
            while True:
                w=st.pop();on.discard(w);comp.append(w)
                if w==v:break
            out.append(sorted(comp))
    for v in range(n):
        if v not in idx: go(v)
    return out

if __name__=='__main__':
    header,secs=parse(sys.argv[1])
    g,why,owner=deps(secs)
    for k,s in enumerate(secs):
        print(f"{k:2} {s['name']:40} {s['end']-s['start']:5} lines -> {sorted(secs[o]['name'] for o in g[k])}")
    print()
    for comp in sccs(len(secs),g):
        print('SCC', [secs[k]['name'] for k in comp], sum(secs[k]['end']-secs[k]['start'] for k in comp))
    if len(sys.argv)>2:
        a,b=[int(x) for x in sys.argv[2].split(',')]
        print(secs[a]['name'],'->',secs[b]['name'],sorted(why[(a,b)])[:40])
