# §FD2's inputs: the same doubles, and pairs of doubles, for every runtime.
# Writes work/unary.txt and work/binary.txt as hex bit patterns, so no parser
# stands between a runtime and the value. Seeded; the output is the same every run.
import random, struct, math, sys
random.seed(20260920)
def b(x): return struct.unpack('<Q', struct.pack('<d', x))[0]
def f(u): return struct.unpack('<d', struct.pack('<Q', u))[0]
specials=[0.0,-0.0,1.0,-1.0,0.5,-0.5,2.0,10.0,math.pi,math.pi/2,math.pi/4,-math.pi,1e-300,5e-324,-5e-324,1e300,1.7976931348623157e308,float('inf'),float('-inf'),float('nan'),1e22,2**20*math.pi/2,1e10,0.1,3.0,100.0,1000.0]
def one():
    r=random.random()
    if r<0.2: return random.uniform(-1,1)
    if r<0.4: return random.uniform(-10,10)
    if r<0.55: return random.uniform(-1e6,1e6)
    if r<0.65: return random.uniform(0,2)
    if r<0.75: return random.choice([1,-1])*10**random.uniform(-300,300)
    while True:
        x=f(random.getrandbits(64))
        if not math.isnan(x): return x
N=20000
with open(sys.argv[1] + '/unary.txt','w') as o:
    for x in specials: o.write('%016x\n'%b(x))
    for _ in range(N): o.write('%016x\n'%b(one()))
with open(sys.argv[1] + '/binary.txt','w') as o:
    for x in specials:
        for y in specials: o.write('%016x %016x\n'%(b(x),b(y)))
    for _ in range(N):
        r=random.random()
        if r<0.5: x=random.uniform(0,10); y=random.uniform(-50,50)
        elif r<0.7: x=random.uniform(-10,10); y=float(random.randint(-40,40))
        else: x=one(); y=one()
        o.write('%016x %016x\n'%(b(x),b(y)))
