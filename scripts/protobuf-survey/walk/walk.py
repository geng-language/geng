import sys, time
def varint(d, i):
    n = s = 0
    while True:
        b = d[i]; i += 1
        n |= (b & 0x7F) << s; s += 7
        if not b & 0x80: return n & ((1 << 64) - 1), i
def walk(d):
    i = c = 0
    while i < len(d):
        k, i = varint(d, i); w = k & 7
        if w == 0: _, i = varint(d, i); c += 1
        elif w == 1: i += 8; c += 1
        elif w == 5: i += 4; c += 1
        elif w == 2:
            n, i = varint(d, i); p = d[i:i+n]; i += n
            try: inner = walk(p)
            except Exception: inner = None
            c += 1 + (inner if inner is not None else 0)
        else: raise ValueError
    if i != len(d): raise ValueError
    return c
files = [open(p, "rb").read() for p in sys.argv[2:]]
rounds = int(sys.argv[1])
t0 = time.perf_counter()
fields = sum(walk(f[9:]) for _ in range(rounds) for f in files)
print("files", len(files), "bytes", sum(map(len, files)), "fields", fields, "rounds", rounds, "ms", round((time.perf_counter() - t0) * 1000))
