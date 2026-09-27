#!/usr/bin/env python3
"""glibc strtod against a correctly rounded reference (Python's float()).

Cases: hand-picked hard ones (exact halfway points, the subnormal boundary, the
2.2250738585072011e-308 hang, long mantissas), plus N random decimals of 1..40
significant digits and exponents across the whole range, plus N strings that
are exact midpoints between adjacent doubles (the cases a fast path gets wrong).
Usage: parse_check.py <path-to-parse-binary> [N]
"""
import random, struct, subprocess, sys
from decimal import Decimal, getcontext

getcontext().prec = 1200
binary = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 200000
rng = random.Random(20260927)

hard = [
    "0.1", "1e23", "8.98846567431158e307", "1.7976931348623157e308",
    "1.7976931348623158e308", "1.7976931348623159e308",  # rounds to max / to inf
    "2.2250738585072011e-308", "2.2250738585072012e-308",
    "4.9406564584124654e-324", "2.4703282292062327e-324", "2.4703282292062328e-324",
    "9007199254740993", "9007199254740993.0000000000000000000001",
    "1.00000000000000011102230246251565404236316680908203125",  # halfway 1 / 1+ulp: even -> 1
    "1.00000000000000011102230246251565404236316680908203124",
    "1.00000000000000011102230246251565404236316680908203126",
    "7.038531e-26", "3.0540412624164285e-16", "123456789012345678901234567890e-10",
    "0." + "0" * 340 + "1", "1" + "0" * 400,
]

def bits(x: float) -> str:
    return "%016x" % struct.unpack("<Q", struct.pack("<d", x))[0]

def midpoint(x: float) -> str:
    # The exact decimal midpoint between x and the next double up.
    lo = Decimal(x)
    import math
    hi = Decimal(math.nextafter(x, math.inf))
    return str((lo + hi) / 2)

cases = list(hard)
for _ in range(n):
    digits = rng.randint(1, 40)
    mant = str(rng.randint(10 ** (digits - 1), 10 ** digits - 1))
    exp = rng.randint(-340, 308)
    cases.append(f"{mant[0]}.{mant[1:] or '0'}e{exp}")
for _ in range(n // 4):
    x = struct.unpack("<d", struct.pack("<Q", rng.getrandbits(63)))[0]
    import math
    if math.isfinite(x) and x > 0 and math.isfinite(math.nextafter(x, math.inf)):
        cases.append(midpoint(x))

out = subprocess.run([binary], input="\n".join(cases) + "\n", capture_output=True, text=True, check=True).stdout.split()
bad = [(c, o, bits(float(c))) for c, o in zip(cases, out) if o != bits(float(c))]
print(f"{len(cases)} strings, {len(bad)} differ from the correctly rounded result")
for c, o, want in bad[:10]:
    print(f"  {c[:60]}: strtod {o}, correct {want}")
sys.exit(1 if bad else 0)
