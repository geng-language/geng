#!/usr/bin/env python3
"""m2-beam-toptier.md §TT44: the backend's emitted 32-bit wraps rewritten, for
measuring `bench/languages` as a backend change would build it.

    rewrap.py check SRC_DIR OUT_DIR      every wrap as a range check
    rewrap.py proved SRC_DIR OUT_DIR     the same, and fib's n - 1 and n - 2
                                         unwrapped, as §TT44's analysis proves
    rewrap.py local SRC_DIR OUT_DIR      `proved`, and fib's calls to itself
                                         local rather than qualified

The wrap is `(((X) + 16#80000000) band 16#FFFFFFFF) - 16#80000000` with X
balanced in parentheses; the check keeps X when it is in range and wraps it
otherwise, under a variable of its own, spelled so the pattern does not recur.
"""
import re, sys
from pathlib import Path

TAIL = ") + 16#80000000) band 16#FFFFFFFF) - 16#80000000"

def rewrite(text):
    n = 0
    while True:
        i = text.find(TAIL)
        if i < 0: return text, n
        # X ends at i; walk back over it to its opening parenthesis, then the
        # two that open the wrap itself
        depth, j = 0, i - 1
        while True:
            c = text[j]
            if c == ")": depth += 1
            elif c == "(":
                if depth == 0: break
                depth -= 1
            j -= 1
        x = text[j + 1:i]
        start = j - 2
        assert text[start:j + 1] == "(((", text[start:j + 1]
        v = f"Vw{n}_"
        n += 1
        repl = (f"(case ({x}) of {v} when {v} >= -2147483648, {v} =< 2147483647 -> {v}; "
                f"{v} -> (({v} + 16#80000000) band 16#FFFFFFFF) - 16#80000000 end)")
        text = text[:start] + repl + text[i + len(TAIL):]

def main():
    mode, src, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    total = 0
    for p in sorted(src.rglob("*.erl")):
        if p.name.startswith("geng_") or p.name == "geng.erl": continue
        text = p.read_text()
        if mode in ("proved", "local") and p.name == "app@Bench.erl":
            for k in ("1", "2"):
                old = f"(((((Va0_n) - ({k})) + 16#80000000) band 16#FFFFFFFF) - 16#80000000)"
                assert old in text, old
                text = text.replace(old, f"((Va0_n) - ({k}))")
            if mode == "local":
                text = text.replace("app@Bench:'fib$geng'(", "'fib$geng'(")
        new, n = rewrite(text)
        total += n
        if new != p.read_text():
            (out / p.name).write_text(new)
    print(f"{mode}: {total} wraps rewritten")

main()
