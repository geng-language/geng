# §FD13: pairs aimed at e_pow.c's edges, which the sweep does not reach --
# results near the overflow at 2^1024 and the underflow at 2^-1075, x within a
# few ulps of one against |y| from 2^20 to past 2^64, a negative x against odd
# and even integers up to and past 2^53, subnormal x, and a negative x to a
# non-integer y whose low word is zero. Writes
# work/powedges.txt as hex pairs. Seeded.
import math, random, struct, sys

random.seed(20260922)
b = lambda x: struct.unpack("<Q", struct.pack("<d", x))[0]
f = lambda u: struct.unpack("<d", struct.pack("<Q", u))[0]
pairs = set()
for _ in range(20000):
    x = random.uniform(1.0001, 50.0)
    for target in (1024.0, -1075.0, -1022.0):
        y = target / math.log2(x)
        for d in range(-4, 5):
            pairs.add((b(x), b(y) + d))
for k in range(1, 53):
    for d in (-3, -2, -1, 1, 2, 3):
        x = f(b(1.0) + d)
        for e in range(20, 70):
            for s in (1, -1):
                pairs.add((b(x), b(s * 2.0 ** e * random.uniform(1, 2))))
for _ in range(20000):
    x = -random.uniform(0.01, 10.0)
    y = float(random.randint(-60, 60))
    pairs.add((b(x), b(y)))
for e in range(50, 60):
    for d in (-2, -1, 0, 1, 2):
        pairs.add((b(-random.uniform(0.5, 1.5)), b(2.0 ** e + d)))
        pairs.add((b(-1.0000001), b(2.0 ** e + d)))
for _ in range(5000):
    x = f(random.getrandbits(52))  # subnormal
    pairs.add((b(x), b(random.uniform(-2.0, 2.0))))
# a negative x to a non-integer y whose low word is zero, and |y| past 2^64
# either side of |x| = 1
for x in (-2.0, -8.0, -0.5, -3.7):
    for y in (1.5, 0.5, 2.5, -1.5, 1.25, 3.75):
        pairs.add((b(x), b(y)))
for x in (2.0, 0.5, 1.0000001, 0.9999999, -2.0, -0.5):
    for y in (2.0 ** 70, -(2.0 ** 70), 2.0 ** 65, -(2.0 ** 65)):
        pairs.add((b(x), b(y)))
# a NaN whose high word is exactly 0x7ff00000, which only its low word makes one
snan = 0x7FF0000000000001
for other in (2.0, 0.5, -3.0):
    pairs.add((snan, b(other)))
    pairs.add((b(other), snan))
with open(sys.argv[1], "w") as o:
    for x, y in sorted(pairs):
        o.write("%016x %016x\n" % (x, y))
