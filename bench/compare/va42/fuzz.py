"""m4-visiterm.md §VA42: random mixes of every sequence the probe handles, to
hold H1 (a region's turn kept, settled before any run of rows) to the probe
before it: region set and reset, line feeds in runs, scrolls (S T), inserted
and deleted lines (L M), reverse index, cursor moves, erases, the alternate
screen, SGR, ASCII and UTF-8 runs. Run each file through both builds and
compare their output line (checksum and pages).

python3 -I fuzz.py DIR COUNT OPS [FIRST_SEED]"""
import random, sys, os
def gen(seed, ops):
    r = random.Random(seed)
    out = bytearray()
    E = b'\x1b'
    for _ in range(ops):
        k = r.random()
        if k < 0.25:
            out += bytes(r.choice(b'abcxyz ') for _ in range(r.randint(1, 200)))
        elif k < 0.30:
            out += 'é漢'.encode() * r.randint(1, 3)
        elif k < 0.55:
            out += b'\r\n' * r.randint(1, 80)
        elif k < 0.60:
            t = r.randint(1, 50); b = r.randint(1, 50)
            out += E + b'[%d;%dr' % (t, b)
        elif k < 0.62:
            out += E + b'[r'
        elif k < 0.66:
            out += E + b'[%d%c' % (r.randint(1, 60), r.choice(b'STLM'))
        elif k < 0.70:
            out += E + r.choice([b'M', b'D', b'E']) * r.randint(1, 30)
        elif k < 0.80:
            out += E + b'[%d;%dH' % (r.randint(1, 50), r.randint(1, 160))
        elif k < 0.85:
            out += E + b'[%dJ' % r.randint(0, 2)
        elif k < 0.90:
            out += E + b'[%dK' % r.randint(0, 2)
        elif k < 0.94:
            out += E + (b'[?1049h' if r.random() < 0.5 else b'[?1049l')
        elif k < 0.97:
            out += E + b'[%d;%dm' % (r.randint(0, 1), r.randint(30, 37))
        else:
            out += E + b'[%d%c' % (r.randint(1, 20), r.choice(b'ABCDGd'))
    return bytes(out)
d = sys.argv[1]; n = int(sys.argv[2])
os.makedirs(d, exist_ok=True)
first = int(sys.argv[4]) if len(sys.argv) > 4 else 0
for s in range(first, first + n):
    open(f'{d}/f{s:04}.txt', 'wb').write(gen(s, int(sys.argv[3])))
