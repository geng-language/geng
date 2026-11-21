#!/usr/bin/env python3
"""Write a split: given a module file, a placement (item -> module name), the
module name kept by the original file, docs for each new module and the names
outside users need from each, emit each module with explicit exposing and
import lists. Every item's text is copied unchanged, in its original order."""
import re, os
from collections import defaultdict
from sections import strip

def parse_imports(header_lines):
    out=[]; cur=None
    for l in header_lines:
        if l.startswith('import '):
            cur=[l]; out.append(cur)
        elif cur is not None and (l.startswith(' ') or l.startswith('\t')) and l.strip():
            cur.append(l)
        else:
            cur=None
    return ['\n'.join(c) for c in out]

def import_used(imp, code):
    m=re.match(r'import\s+([\w.]+)(?:\s+as\s+(\w+))?(?:\s+exposing\s*\((.*)\))?',imp.replace('\n',' '),re.S)
    mod,alias,exp=m.group(1),m.group(2),m.group(3)
    q=(alias or mod)+'.'
    if re.search(r'(?<![\w.])'+re.escape(q),code): return True
    if exp:
        if '(..)' in exp: return True
        for n in re.findall(r'[A-Za-z_]\w*',exp):
            if re.search(r'(?<![\w.])'+re.escape(n)+r'\b',code): return True
    return False

def prune_exposing(imp, code):
    m=re.match(r'(import\s+[\w.]+(?:\s+as\s+\w+)?)(?:\s+exposing\s*\((.*)\))?\s*$',imp.replace('\n',' '),re.S)
    if not m or not m.group(2): return imp
    keep=[]
    for part in [p.strip() for p in m.group(2).split(',')]:
        n=re.match(r'[A-Za-z_]\w*',part).group(0)
        if part.endswith('(..)') or re.search(r'(?<![\w.])'+re.escape(n)+r'\b',code): keep.append(part)
    return m.group(1)+(' exposing ('+', '.join(keep)+')' if keep else '')

def emit(path, its, g, owner, mod, keep_name, prefix, docs, public, srcdir):
    """mod: item index -> module key; keep_name: key that keeps the original
    module name; docs: key -> (module name, doc text); public: key -> names
    users outside the split need."""
    lines=open(path).read().split('\n')
    first=next(i for i,l in enumerate(lines) if re.match(r'^-- [A-Z]',l))
    header=lines[:first]
    imports=parse_imports(header)
    # attach section headers and loose items to the module of the next real item
    owner_mod={}
    nxt=None
    for k in range(len(its)-1,-1,-1):
        if k in mod: nxt=mod[k]
        else: owner_mod[k]=nxt
    keys=sorted(set(mod.values()))
    # what each module defines (values, types, constructors)
    defines=defaultdict(dict)  # key -> name -> (kind, item)
    ctor_type={}
    type_names=defaultdict(set)
    for k,m in mod.items():
        it=its[k]
        if it['kind']=='type': type_names[m].add(it['name'])
        defines[m].setdefault(it['name'],it)
        if it['kind']=='type':
            code=strip('\n'.join(it['lines']))
            if not re.search(r'^type\s+alias',code,re.M):
                for c in re.findall(r'(?:=|\|)\s*([A-Z]\w*)',code):
                    defines[m].setdefault(c,it); ctor_type[c]=it['name']
    where={}
    for m,d in defines.items():
        for n in d: where[n]=m
    # per module: its items' text, and the names it uses from other modules
    body=defaultdict(list); uses=defaultdict(lambda: defaultdict(set))
    for k,it in enumerate(its):
        m=mod.get(k, owner_mod.get(k))
        if m is None: continue
        body[m].append(k)
    for m in keys:
        for k in body[m]:
            code=strip('\n'.join(its[k]['lines']))
            local=its[k].get('local',set())
            for n in set(re.findall(r'(?<![.\w])([A-Za-z_][A-Za-z0-9_]*)\b(?!\s*(?:=(?!=)|:(?!:)))',code)):
                if n in local: continue
                w=where.get(n)
                if w and w!=m:
                    uses[m][w].add(n)
    # exposing lists
    exposed=defaultdict(set)
    for m in keys:
        for w,ns in uses[m].items(): exposed[w]|=ns
    for m,ns in public.items(): exposed[m]|=set(ns)
    def exposing_list(m, names):
        items=set()
        for n in names:
            if n in type_names[m]: items.add(n)
            if n in ctor_type and where.get(ctor_type[n])==m: items.add(ctor_type[n]+'(..)')
            if n in type_names[m] or n in ctor_type: continue
            elif defines[m].get(n,{}).get('kind')=='type':
                items.add(n)
            else: items.add(n)
        # a type exposed with constructors replaces the bare one
        for t in [i[:-4] for i in items if i.endswith('(..)')]: items.discard(t)
        def key(s): return (0 if s[0].isupper() else 1, s.lower())
        return sorted(items,key=key)
    out={}
    for m in keys:
        name,doc=docs[m]
        exp=exposing_list(m, exposed[m])
        head='module '+name+' exposing\n    ( '+'\n    , '.join(exp)+'\n    )\n' if exp else 'module '+name+' exposing ()\n'
        text='\n'.join('\n'.join(its[k]['lines']) for k in body[m])
        code=strip(text)
        imps=[prune_exposing(i,code) for i in imports if import_used(i,code)]
        for w in sorted(uses[m], key=lambda w: docs[w][0]):
            ex=exposing_list(w, uses[m][w])
            imps.append('import '+docs[w][0]+' exposing ('+', '.join(ex)+')')
        imps.sort(key=lambda s: s.split()[1])
        if m==keep_name:
            # the original header up to its imports, with the new exposing list
            hdr='\n'.join(header)
            hdr=re.sub(r'^module\s+[\w.]+\s+exposing(?:\n\s+\((?:.*?)\n\s+\)[ \t]*\n| \([^\n]*\)[ \t]*\n)', lambda _: head, hdr, count=1, flags=re.S|re.M)
            hdr=re.sub(r'^import [^\n]*(?:\n[ \t]+[^\n]*)*\n?','',hdr,flags=re.M).rstrip('\n')
            src=hdr+'\n\n'+'\n'.join(imps)+'\n\n\n'+text.rstrip('\n')+'\n'
        else:
            src=head+'\n'+doc.rstrip('\n')+'\n\n'+'\n'.join(imps)+'\n\n\n'+text.rstrip('\n')+'\n'
        rel=name.replace('.','/')+'.geng'
        out[os.path.join(srcdir,rel)]=src
    return out
