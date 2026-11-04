import sys,os,glob,re
R='/home/gram/prj/geng-lang'
PK={'core':R+'/vendor/gren-lang/core','github.com/geng-language/c-backend':R+'/packages/c-backend','github.com/geng-language/refine':R+'/packages/refine',
'github.com/gilramir/gren-format-lib':R+'/vendor/gilramir/gren-format-lib','github.com/gilramir/visiterm-vt':'/home/gram/prj/visiterm/vt',
'github.com/gilramir/gren-toml':R+'/vendor/gilramir/gren-toml','github.com/gilramir/gren-bignum':R+'/vendor/gilramir/gren-bignum',
'github.com/geng-language/compiler-node':R+'/vendor/gren-lang/compiler-node','github.com/geng-language/test':R+'/vendor/gren-lang/test',
'github.com/gilramir/gren-argparse':R+'/vendor/gilramir/gren-argparse','github.com/gilramir/gren-civil-time':R+'/vendor/gilramir/gren-civil-time',
'github.com/geng-language/compiler-common':R+'/vendor/gren-lang/compiler-common','github.com/geng-language/core-wire':R+'/packages/core-wire',
'github.com/geng-language/os':R+'/packages/os'}
APPROOTS=[R+'/corpus',R+'/vendor',R+'/packages','/home/gram/prj/visiterm/app',R+'/harness/geng-test',R+'/.harness-work/bench-self/quad-self-node']
rows=set()
for f in sys.argv[1:]:
    for l in open(f):
        p=l.rstrip('\n').split('\t')
        if len(p)==6: rows.add(tuple(p))
def files(pkg,mod):
    rel=mod.replace('.','/')
    if pkg in PK:
        return [x for e in ('geng','gren') for x in glob.glob(f"{PK[pkg]}/src/{rel}.{e}")]
    out=[]
    for root in APPROOTS:
        for e in ('geng','gren'):
            out+=glob.glob(f"{root}/**/{rel}.{e}",recursive=True)
    return [o for o in out if '/gren_packages/' not in o and '/.gren/' not in o and 'node_modules' not in o]
for r in sorted(rows):
    check,pkg,mod,d,sp,detail=r
    row=int(sp.split(':')[0])
    fn=d.split('.')[0]
    cands=[]
    for f in files(pkg,mod):
        try: L=open(f).read().split('\n')
        except: continue
        if row>len(L): continue
        win='\n'.join(L[max(0,row-400):row])
        if not fn or re.search(r'^'+re.escape(fn)+r'\b', win, re.M): cands.append(f)
    where=';'.join(c.replace(R+'/','') for c in cands[:3]) or '?'
    print('\t'.join([check,pkg.replace('github.com/',''),mod,d,sp,where,detail]))
