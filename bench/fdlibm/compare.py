# §FD2: fdlibm against StrictMath (must be zero), and V8 and Erlang against
# fdlibm, per function; prints one row of the table. NaNs compare equal
# whatever their sign, since only the value is at issue here.
import sys
fn,d=sys.argv[1],sys.argv[2]
def rd(p): return open(p).read().split()
c,j,n,e=rd(d+'/c.'+fn),rd(d+'/j.'+fn),rd(d+'/n.'+fn),rd(d+'/e.'+fn)
assert len(c)==len(j)==len(n)==len(e),(len(c),len(j),len(n),len(e))
def isnan(h):
  v=int(h,16); return (v>>52)&0x7ff==0x7ff and v&((1<<52)-1)!=0
def same(a,b): return a==b or (isnan(a) and isnan(b))
def ulp(a,b):
  x,y=int(a,16),int(b,16); return abs(x-y) if (x>>63)==(y>>63) else 10**30
cj=sum(not same(a,b) for a,b in zip(c,j))
nd=[ulp(a,b) for a,b in zip(c,n) if not same(a,b)]
fin=[(a,b) for a,b in zip(c,e) if b not in('nonfinite','raise')]
ed=[ulp(a,b) for a,b in fin if not same(a,b)]
raise_=sum(b=='raise' for b in e); nf=sum(b=='nonfinite' for b in e)
print(f"| `{fn}` | {len(c)} | {cj} | {len(nd)} ({100*len(nd)/len(c):.2f}%) | {max(nd,default=0)} | {len(fin)} | {len(ed)} ({100*len(ed)/max(1,len(fin)):.2f}%) | {max(ed,default=0)} | {raise_} |")
