"""probe/src/Main.geng's 17 goals as QF_BV at 32 bits: the hypotheses, and
the goal negated, so unsat is proved and sat refuted, with a model
(m4-refine-wrap.md §WR21). Each is answered by Z3, then bit-blasted to CNF
by Z3's tactics, written as DIMACS and answered by Z3's SAT core alone,
whose decisions and conflicts are how hard the CNF is for a CDCL solver.

    queries.py Z3
"""
import os, sys, subprocess, time, re
D=os.path.dirname(os.path.abspath(__file__))
POP = """(define-fun pop ((x (_ BitVec 32))) (_ BitVec 32)
  (let ((a (bvadd (bvand x #x55555555) (bvand (bvlshr x #x00000001) #x55555555))))
  (let ((b (bvadd (bvand a #x33333333) (bvand (bvlshr a #x00000002) #x33333333))))
  (let ((c (bvand (bvadd b (bvlshr b #x00000004)) #x0f0f0f0f)))
  (bvlshr (bvmul c #x01010101) #x00000018)))))
(define-fun gray ((b (_ BitVec 32))) (_ BitVec 32) (bvxor b (bvashr b #x00000001)))
"""
def k(n): return "(_ bv%d 32)" % (n % 2**32)
G = {
 "restrict":   (["allowed","req"], [], "(= (bvand (bvand req allowed) (bvnot allowed)) %s)" % k(0)),
 "addFlag":    (["f","m"], ["(bvsle %s f)"%k(0),"(bvslt f %s)"%k(256),"(bvsle %s m)"%k(0),"(bvslt m %s)"%k(256)],
                "(let ((r (bvor f m))) (and (bvsle %s r) (bvslt r %s)))"%(k(0),k(256))),
 "removeFlags":(["f","g"], ["(bvsle %s f)"%k(0)], "(let ((r (bvand f (bvnot g)))) (and (bvsle %s r) (bvsle r f)))"%k(0)),
 "lowest":     (["s"], ["(bvsle %s s)"%k(0)], "(let ((r (bvand s (bvneg s)))) (and (bvsle (pop r) %s) (= (bvand r (bvnot s)) %s)))"%(k(1),k(0))),
 "lowestWrong":(["s"], ["(bvsle %s s)"%k(0)], "(let ((r (ite (= s %s) %s (bvand s (bvneg s))))) (= (bvand r (bvnot s)) %s))"%(k(0),k(1),k(0))),
 "clearLowest":(["s"], ["(bvslt %s s)"%k(0)], "(= (pop (bvand s (bvsub s %s))) (bvsub (pop s) %s))"%(k(1),k(1))),
 "oneFlag":    (["g"], ["(bvslt %s g)"%k(0),"(bvslt g %s)"%k(16),"(= (bvand g (bvsub g %s)) %s)"%(k(1),k(0))], "(= (pop g) %s)"%k(1)),
 "openMode":   (["m"], ["(bvsle %s m)"%k(1),"(bvsle m %s)"%k(3)], "(not (= (bvand m %s) %s))"%(k(3),k(0))),
 "bitAbove":   (["kk","s"], ["(bvsle %s kk)"%k(0),"(bvslt kk %s)"%k(31),"(bvsle %s s)"%k(0),"(bvsgt (bvshl %s kk) s)"%k(1)], "(= (bvand s (bvshl %s kk)) %s)"%(k(1),k(0))),
 "shifted":    (["kk"], ["(bvsle %s kk)"%k(0),"(bvslt kk %s)"%k(31)], "(let ((r (bvshl %s kk))) (and (bvsle %s r) (= (pop r) %s)))"%(k(1),k(1),k(1))),
 "shiftedTop": (["kk"], ["(bvsle %s kk)"%k(0),"(bvslt kk %s)"%k(32)], "(bvsle %s (bvshl %s kk))"%(k(1),k(1))),
 "pack":       (["r","g","b"], [f"(bvsle {k(0)} {v})" for v in "rgb"]+[f"(bvslt {v} {k(256)})" for v in "rgb"],
                "(let ((c (bvor (bvshl r %s) (bvor (bvshl g %s) b)))) (and (bvsle %s c) (bvslt c %s)))"%(k(16),k(8),k(0),k(16777216))),
 "unpackGreen":(["g","red","blue"], ["(bvsle %s g)"%k(0),"(bvslt g %s)"%k(256)],
                "(= (bvand %s (bvashr (bvor (bvshl (bvand %s red) %s) (bvor (bvshl g %s) (bvand %s blue))) %s)) g)"%(k(255),k(255),k(16),k(8),k(255),k(8))),
 "unpackLeaky":(["g","blue"], ["(bvsle %s g)"%k(0),"(bvslt g %s)"%k(256),"(bvsle %s blue)"%k(0)],
                "(= (bvand %s (bvashr (bvor (bvshl g %s) blue) %s)) g)"%(k(255),k(8),k(8))),
 "mixByte":    (["a","b"], ["(bvsle %s a)"%k(0),"(bvslt a %s)"%k(256),"(bvsle %s b)"%k(0),"(bvslt b %s)"%k(256)],
                "(let ((r (bvxor a b))) (and (bvsle %s r) (bvslt r %s)))"%(k(0),k(256))),
 "undo":       (["x","key"], [], "(= (bvxor (bvxor x key) key) x)"),
 "grayStep":   (["b"], ["(bvsle %s b)"%k(0),"(bvslt b %s)"%k(15)], "(= (pop (bvxor (gray b) (gray (bvadd b %s)))) %s)"%(k(1),k(1))),
}
def smt(name, tactic=None):
    vs,hyp,goal=G[name]
    s="(set-logic QF_BV)\n"+POP+"".join("(declare-const %s (_ BitVec 32))\n"%v for v in vs)
    s+="".join("(assert %s)\n"%h for h in hyp)+"(assert (not %s))\n"%goal
    s+= "(apply %s)\n"%tactic if tactic else "(check-sat)\n(get-model)\n"
    return s

def parse(text):
    stack=[[]]
    for t in re.findall(r"\(|\)|[^()\s]+",text):
        if t=="(": stack.append([])
        elif t==")": x=stack.pop(); stack[-1].append(x)
        else: stack[-1].append(t)
    return stack[0]

def cnf(z3, name, tactic):
    """The clauses Z3's tactic leaves, each a list of DIMACS literals, and the
    number of variables."""
    out=subprocess.run([z3,"-in"],input=smt(name,tactic),capture_output=True,text=True).stdout
    goals=parse(out)[0]
    assert goals[0]=="goals" and goals[1][0]=="goal", out[:200]
    goal=goals[1][1:]
    ids={}
    def lit(t):
        if isinstance(t,list):
            assert t[0]=="not" and isinstance(t[1],str), t
            return -lit(t[1])
        return ids.setdefault(t,len(ids)+1)
    clauses=[]; i=0
    while i<len(goal):
        f=goal[i]; i+=1
        if isinstance(f,str) and f.startswith(":"): i+=1; continue
        if f=="false": clauses.append([])
        elif f=="true": pass
        elif isinstance(f,list) and f[0]=="or": clauses.append([lit(t) for t in f[1:]])
        else: clauses.append([lit(f)])
    return len(ids), clauses

def sat(z3, name, nvars, clauses):
    p=os.path.join(D,name+".cnf")
    open(p,"w").write("p cnf %d %d\n"%(nvars,len(clauses))+"".join(" ".join(map(str,c))+" 0\n" for c in clauses))
    best=None
    for _ in range(5):
        t=time.perf_counter(); r=subprocess.run([z3,"-dimacs","-st",p],capture_output=True,text=True)
        e=time.perf_counter()-t; best=e if best is None else min(best,e)
    stat=lambda k:(re.search(r":sat-%s\s+(\d+)"%k,r.stdout) or [None,"0"])[1]
    return r.stdout.split("\n")[0][2:], stat("decisions"), stat("conflicts"), best*1000

def signed(h):
    v=int(h,16)
    return v-2**32 if v>=2**31 else v

if __name__=="__main__":
    z3=sys.argv[1]
    print("%-12s %-7s %5s %5s %7s %5s %7s %-6s %6s %6s %6s %6s %6s  %s"%("goal","Z3","ms","vars","clauses","vars","clauses","CNF","decide","confl","ms","confl","ms","model"))
    print("%-12s %-7s %5s %13s %13s %-6s %20s %13s"%("","","","simplified","bit-blast only","","SAT core, simplified","bit-blast only"))
    for n in G:
        p=os.path.join(D,n+".smt2"); open(p,"w").write(smt(n))
        r=subprocess.run([z3,"-st",p],capture_output=True,text=True)
        ans={"unsat":"proved","sat":"refuted"}.get(r.stdout.split("\n")[0],r.stdout.split("\n")[0])
        t=re.search(r":(?:total-)?time\s+([0-9.]+)",r.stdout)
        ms=float(t.group(1))*1000 if t else float("nan")
        model=" ".join("%s=%d"%(a,signed(b)) for a,b in re.findall(r"define-fun (\w+) \(\) \(_ BitVec 32\)\s*#x([0-9a-f]+)",r.stdout))
        v1,c1=cnf(z3,n,"(then simplify bit-blast tseitin-cnf)")
        v2,c2=cnf(z3,n,"(then bit-blast tseitin-cnf)")
        answer,decisions,conflicts,satms=sat(z3,n,v1,c1)
        answer2,_,conflicts2,satms2=sat(z3,n+"-raw",v2,c2)
        short={"UNSATISFIABLE":"unsat","SATISFIABLE":"sat"}
        assert short.get(answer)==short.get(answer2), (n,answer,answer2)
        print("%-12s %-7s %5.0f %5d %7d %5d %7d %-6s %6s %6s %6.1f %6s %6.1f  %s"%(n,ans,ms,v1,len(c1),v2,len(c2),short.get(answer,answer),decisions,conflicts,satms,conflicts2,satms2,model if ans=="refuted" else ""))
