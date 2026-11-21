#!/usr/bin/env python3
"""Definition-level graph of a .geng module: each top-level item (with its doc
comment) and the top-level names it refers to; the SCCs of that graph, and
how much of each section is in the big one."""
import re, sys
from collections import defaultdict
sys.path.insert(0, __import__('os').path.dirname(__file__))
from sections import strip, sccs, SECTION

def items(path):
    lines=open(path).read().split('\n')
    # header ends at the first section line
    first=next(i for i,l in enumerate(lines) if SECTION.match(l))
    out=[]; sec=None; cur=None; pending=[]
    i=first
    def start_item(i,kind,name):
        return {'start':i,'kind':kind,'name':name,'sec':sec,'lines':[]}
    while i<len(lines):
        l=lines[i]
        m=SECTION.match(l)
        if m:
            sec=m.group(1); out.append({'start':i,'kind':'section','name':sec,'sec':sec,'lines':[l]}); cur=None; i+=1; continue
        if l.startswith('{-|'):
            # doc comment belongs to the next item
            j=i
            while j<len(lines) and '-}' not in lines[j]: j+=1
            doc=lines[i:j+1]; i=j+1
            # skip blank lines to the item
            k=i
            while k<len(lines) and lines[k].strip()=='' : k+=1
            cur=None; pending=doc+lines[i:k]; i=k; continue
        tm=re.match(r'^type\s+(alias\s+)?([A-Z]\w*)',l)
        vm=re.match(r'^([a-z][A-Za-z0-9_]*)\s*:',l) or re.match(r'^([a-z][A-Za-z0-9_]*)\b[^=:]*=',l)
        if tm:
            cur={'start':i,'kind':'type','name':tm.group(2),'sec':sec,'lines':pending+[l]}; pending=[]; out.append(cur); i+=1; continue
        if vm and not (cur and cur['kind']=='value' and cur['name']==vm.group(1)):
            cur={'start':i,'kind':'value','name':vm.group(1),'sec':sec,'lines':pending+[l]}; pending=[]; out.append(cur); i+=1; continue
        if cur is None:
            out.append({'start':i,'kind':'loose','name':None,'sec':sec,'lines':pending+[l]}); pending=[]; i+=1; continue
        cur['lines'].append(l); i+=1
    return lines[:first], out

def graph(its):
    owner={}
    for k,it in enumerate(its):
        if it['kind']=='value': owner[it['name']]=k
        if it['kind']=='type':
            owner[it['name']]=k
            code=strip('\n'.join(it['lines']))
            if not re.search(r'^type\s+alias',code,re.M):
                for c in re.findall(r'(?:=|\|)\s*([A-Z]\w*)',code): owner[c]=k
    g=defaultdict(set)
    for k,it in enumerate(its):
        code=strip('\n'.join(it['lines']))
        it['code']=code
        local=set()
        first=code.split('\n')
        for l in first:
            m=re.match(r'^[a-z]\w*\s+([^=:]*)=',l)
            if m: local|=set(re.findall(r'[a-z]\w*',m.group(1)))
        for m in re.finditer(r'^[ \t]+([a-z]\w*)((?:[ \t]+[a-z_]\w*)*)[ \t]*=[ \t]*$',code,re.M):
            local.add(m.group(1)); local|=set(re.findall(r'[a-z]\w*',m.group(2)))
        for m in re.finditer(r'\\([^-\n]*)->',code): local|=set(re.findall(r'[a-z]\w*',m.group(1)))
        for m in re.finditer(r'^[ \t]+([^\n]*)->[ \t]*$',code,re.M):
            pat=m.group(1)
            if '\\' in pat: pat=pat.rsplit('\\',1)[1]
            local|=set(re.findall(r'(?<![.\w])([a-z]\w*)',pat))
        it['local']=local
        for n in set(re.findall(r'(?<![.\w])([A-Za-z_][A-Za-z0-9_]*)\b(?!\s*(?:=(?!=)|:(?!:)))',code)):
            if n in local: continue
            o=owner.get(n)
            if o is not None and o!=k: g[k].add(o)
    return g,owner

if __name__=='__main__':
    header,its=items(sys.argv[1])
    g,owner=graph(its)
    comps=sccs(len(its),g)
    big=max(comps,key=len)
    bigset=set(big)
    print('items',len(its),'values',sum(1 for i in its if i['kind']=='value'),'SCCs >1:',[len(c) for c in comps if len(c)>1])
    persec=defaultdict(lambda:[0,0])
    for k,it in enumerate(its):
        n=len(it['lines'])
        persec[it['sec']][1 if k in bigset else 0]+=n
    for s,(a,b) in persec.items(): print(f"{s:40} outside {a:5}  in big SCC {b:5}")
