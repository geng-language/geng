#!/usr/bin/env python3
"""`Compression` against zlib, on node and natively.

    ./run.py [--seed N] [--rounds N] [--built]

What `Compression` packs, zlib has to unpack to the same bytes. What zlib
packs, at every level and strategy, `Compression` has to unpack. And of packed
data that was damaged, cut short or never packed at all, the two have to accept
the same and make the same of it; where zlib would wait for more bytes, the
answer has to be `CutShort`. Both targets have to pack to the same bytes.
"""

import argparse
import os
import random
import struct
import subprocess
import sys
import tempfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
PACKS = {"gzip": (0, 31), "zlib": (1, 15), "deflate": (2, -15)}
KINDS = ["Ok", "WrongFormat", "CutShort", "Damaged", "WrongChecksum", "TooLarge"]
STRATEGIES = [zlib.Z_DEFAULT_STRATEGY, zlib.Z_FILTERED, zlib.Z_HUFFMAN_ONLY, zlib.Z_RLE, zlib.Z_FIXED]


def build(host: str) -> None:
    env = {**os.environ,
           "GENG_BIN": os.environ.get("GENG_BIN", str(REPO / "compiler/geng")),
           "GENG_STD": str(REPO / "std")}
    made = subprocess.run(["node", str(REPO / "compiler/app"), "make", "Main", "--optimize", "--output=out"],
                          cwd=HERE / host, env=env, capture_output=True, text=True)
    if made.returncode != 0:
        sys.exit(f"the {host} program does not build:\n{made.stdout}{made.stderr}")


def ask(host: str, questions: list) -> list:
    with tempfile.TemporaryDirectory(prefix="geng-zlib-") as where:
        with open(Path(where) / "questions", "wb") as f:
            for function, limit, data in questions:
                f.write(struct.pack("<BiI", function, limit, len(data)) + data)
        ran = subprocess.run([str(HERE / host / "out")], cwd=where, capture_output=True, timeout=300)
        if ran.returncode != 0 or ran.stderr:
            sys.exit(f"the {host} program failed: {ran.stderr.decode(errors='replace')[:2000]}")
        raw = (Path(where) / "answers").read_bytes()
    answers, at = [], 0
    while at < len(raw):
        status, n = struct.unpack_from("<BI", raw, at)
        answers.append((KINDS[status], raw[at + 5:at + 5 + n]))
        at += 5 + n
    assert len(answers) == len(questions), (len(answers), len(questions))
    return answers


def plain(r: random.Random, rounds: int) -> list:
    """Bytes to pack: the sizes where something changes, and random ones of
    several kinds."""
    source = b"".join(p.read_bytes() for p in sorted((REPO / "std/core/src").glob("*.geng")))
    made = [b"", b"a", b"ab", b"abc", b"aaaa", bytes(range(256)), b"\0" * 1000000, source[:3000000]]
    # frequencies like Fibonacci's numbers need codes longer than 15 bits
    a, b, deep = 1, 1, []
    for symbol in range(24):
        deep += [symbol] * a
        a, b = b, a + b
    r.shuffle(deep)
    made.append(bytes(deep))
    for n in [257, 258, 259, 260, 16383, 16384, 16385, 32767, 32768, 32769, 65535, 65536, 65537, 131071, 200000]:
        made += [r.randbytes(n), b"x" * n, source[n:2 * n]]
        # one copy from exactly as far back as a copy may reach, and farther
        made.append(b"needle in the hay" + r.randbytes(n - 17) + b"needle in the hay" if n > 17 else b"")
    for _ in range(rounds):
        n = int(2 ** r.uniform(0, 16))
        kind = r.randrange(5)
        if kind == 0:
            made.append(r.randbytes(n))
        elif kind == 1:
            at = r.randrange(len(source))
            made.append(source[at:at + n])
        elif kind == 2:
            made.append(bytes(r.choices(range(r.randrange(1, 256)), k=n)))
        elif kind == 3:
            made.append(bytes(min(255, int(r.expovariate(0.1))) for _ in range(n)))
        else:
            piece = r.randbytes(r.randrange(1, 300))
            made.append(b"".join(piece[:r.randrange(len(piece) + 1)] + r.randbytes(r.randrange(3)) for _ in range(n // 100 + 1)))
    return made


def damaged(r: random.Random, rounds: int) -> list:
    """Data that may not be packed data any more, each with its form."""
    made = []
    for _ in range(rounds):
        text = b"".join(r.choice([b"to be ", b"or not ", b"\0" * 9, r.randbytes(4)]) for _ in range(r.randrange(60)))
        form = r.choice(list(PACKS))
        packer = zlib.compressobj(r.choice([0, 1, 6, 9]), zlib.DEFLATED, PACKS[form][1], 9, r.choice(STRATEGIES))
        data = bytearray(packer.compress(text) + packer.flush())
        what = r.randrange(6)
        if what == 0:
            data = data[:r.randrange(len(data) + 1)]
        elif what == 1:
            data += r.randbytes(r.randrange(1, 9))
        elif what == 2:
            form, data = "deflate", bytearray(r.randbytes(r.randrange(80)))
        elif what == 3:
            # a block with codes of its own, of random lengths
            form, data = "deflate", bytearray([r.randrange(256) & ~7 | 4 | r.randrange(2)]) + r.randbytes(r.randrange(200))
        else:
            for _ in range(r.randrange(1, 4)):
                data[r.randrange(len(data))] ^= 1 << r.randrange(8)
        made.append((form, bytes(data)))
    return made


def judge(form: str, data: bytes) -> tuple:
    """What zlib makes of it: the bytes, or why not."""
    d = zlib.decompressobj(PACKS[form][1])
    try:
        out = d.decompress(data)
    except zlib.error as e:
        return "refused", str(e).encode()
    if not d.eof:
        return "CutShort", b""
    if d.unused_data:
        return "more", d.unused_data
    return "Ok", out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--rounds", type=int, default=400)
    parser.add_argument("--built", action="store_true", help="the programs are built already")
    args = parser.parse_args()
    r = random.Random(args.seed)
    big = 1 << 30
    questions, checks = [], []

    def expect(question, check):
        questions.append(question)
        checks.append(check)

    sizes = {"ours": 0, "zlib": 0}

    def packs(form, data):
        def check(kind, got):
            d = zlib.decompressobj(PACKS[form][1])
            sizes["ours"] += len(got)
            sizes["zlib"] += len(zlib.compress(data, 6))
            return kind == "Ok" and d.decompress(got) == data and d.eof and not d.unused_data
        return check

    texts = plain(r, args.rounds)
    for text in texts:
        for form, (function, _) in PACKS.items():
            expect((function, 0, text), packs(form, text))
        for form, (function, bits) in PACKS.items():
            packer = zlib.compressobj(r.randrange(10), zlib.DEFLATED, bits, r.randrange(1, 10), r.choice(STRATEGIES))
            data = packer.compress(text) + packer.flush()
            expect((function + 3, big, data), lambda kind, got, text=text: (kind, got) == ("Ok", text))
            # the limit is what may be made, and one less is too few
            expect((function + 3, len(text), data), lambda kind, got, text=text: (kind, got) == ("Ok", text))
            if text:
                expect((function + 3, len(text) - 1, data), lambda kind, got: kind == "TooLarge")
    verdicts = {}
    for form, data in damaged(r, args.rounds * 50):
        said, out = judge(form, data)
        verdicts[said] = verdicts.get(said, 0) + 1

        def check(kind, got, said=said, out=out, form=form):
            if said == "more":
                # gzip's zeros after the end are padding
                return kind != "Ok" or (form == "gzip" and not any(out))
            if said == "Ok":
                return (kind, got) == ("Ok", out)
            if said == "CutShort":
                return kind == "CutShort"
            return kind in ("WrongFormat", "Damaged", "WrongChecksum")
        expect((PACKS[form][0] + 3, big, data), check)

    with ThreadPoolExecutor() as pool:
        if not args.built:
            list(pool.map(build, ("node", "native")))
        node, native = pool.map(lambda host: ask(host, questions), ("node", "native"))
    failed = 0
    for question, check, one, two in zip(questions, checks, node, native):
        right = check(*one)
        if not right or one != two:
            failed += 1
            if failed <= 10:
                function, limit, data = question
                print(f"  function {function}, limit {limit}, {len(data)} bytes {data[:60].hex()}: node {one[0]} {one[1][:60]}, native {two[0]} {two[1][:60]}"
                      + ("" if function < 3 else f"; zlib {judge(list(PACKS)[function - 3], data)[0]} {judge(list(PACKS)[function - 3], data)[1][:60]}"))
    said = ", ".join(f"{n} {what}" for what, n in sorted(verdicts.items()))
    print(f"[{' FAIL ' if failed else '  ok  '}] compression: {len(questions)} questions, {failed} wrong; of the damaged zlib says {said}; "
          f"packed to {sizes['ours'] / sizes["zlib"]:.4f} of zlib's size")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
