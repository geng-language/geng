# m4-visiterm.md §VA16: a GENG_GC_PAUSES file (D899) summed up, the minor
# collections' count, 99th percentile and longest, and the full ones' count
# and longest.
#
# usage: pauses.py FILE
import sys
m=[];f=[]
for line in open(sys.argv[1]):
    if line.startswith('#'): continue
    k,nested,start,ns,mark,b=line.split()
    (m if k=='m' else f).append(int(ns))
m.sort();f.sort()
p=lambda xs,q: xs[min(len(xs)-1,int(len(xs)*q))]/1e6 if xs else 0
print(f"minor {len(m)} p99 {p(m,.99):.3f} max {p(m,1):.3f} ms; full {len(f)} max {p(f,1):.2f} ms")
