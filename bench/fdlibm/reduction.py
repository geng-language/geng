# §FD12: inputs aimed at the argument reduction the sweep does not reach --
# the doubles nearest k*pi/2 and a few ulps either side, for k up to 2^19,
# which take e_rem_pio2.c's second and third iterations; random large
# arguments for k_rem_pio2.c; and the hardest known case for a reduction,
# 6381956970095103 * 2^797 (Muller, "Elementary Functions", table 11.1).
# Writes work/reduction.txt as hex bit patterns. Seeded.
import math, random, struct, sys
from fractions import Fraction

random.seed(20260921)
out = sys.argv[1]
b = lambda x: struct.unpack("<Q", struct.pack("<d", x))[0]
f = lambda u: struct.unpack("<d", struct.pack("<Q", u))[0]
# pi/2 to 60 digits, so k*pi/2 is rounded once, at the end
PIO2 = Fraction("1.57079632679489661923132169163975144209858469968755291048747")
xs = set()
for k in list(range(1, 2000)) + [random.randrange(1, 2 ** 19) for _ in range(3000)] + [2 ** 19, 2 ** 19 - 1]:
    u = b(float(k * PIO2))
    for d in range(-3, 4):
        xs.add(u + d)
for _ in range(100000):
    e = random.randrange(1043, 2047)
    xs.add((e << 52) | random.getrandbits(52))
xs.add(b(6381956970095103 * 2.0 ** 797))
xs.add(b(1.5707963267948966))
with open(out, "w") as o:
    for u in sorted(xs):
        for s in (0, 1 << 63):
            o.write("%016x\n" % (u | s))
