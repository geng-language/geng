import sys,collections
rows=set()
for f in sys.argv[1:]:
    for l in open(f):
        p=l.rstrip('\n').split('\t')
        if len(p)==6: rows.add(tuple(p))
def owner(pkg):
    if pkg=='core': return 'core'
    if pkg=='app': return 'app'
    return pkg.replace('github.com/','')
c=collections.Counter((r[0],owner(r[1])) for r in rows)
checks=sorted({r[0] for r in rows})
owners=sorted({owner(r[1]) for r in rows}, key=lambda o:-sum(c[(k,o)] for k in checks))
print(f"{'':34}"+"".join(f"{k:>12}" for k in checks))
for o in owners: print(f"{o[:34]:34}"+"".join(f"{c[(k,o)]:>12}" for k in checks))
print(f"{'total':34}"+"".join(f"{sum(c[(k,o)] for o in owners):>12}" for k in checks))
print(len(rows),"sites")
