"""A question of the refinement checker's that holds a bit operation between
values, put to Z3 as bit vectors. `docs/m4-refine-wrap.md` §WR26.

The checker writes each question over `Int` (`Geng.Refine.Check.queryText`),
and a call of `Bitwise` there is an atom whose meaning is in its name. Since
§WR26 such a question, when the Omega test does not prove it, is answered by
the bit-blaster, which reads the call exactly: over `Int`, Z3 would know only
the call's range and could not hold that answer. The checker writes what
each bit call and product means as a `; define` line:

    ; define (and Int8 |u[…]| (+ (* 1 |v1|) 0) (+ (* 1 |v2|) 0))
    ; define (product |p[x*y]| |x| |y|)

and this writes the whole question as `QF_BV` at one width `W` that no value
in it overflows, so that bit-vector arithmetic there is the integers': every
atom a word of `W` bits held to its type's range (a remainder or quotient of
exact arithmetic to its divisor's or dividend's, R7), each linear form's bound
`Σ|c|·2^bits + |k|` and each product's below `2^(W-2)`. A bit call is its
operands wrapped to its type's `n` bits (the low `n`), the method as `core`'s
`Bitwise` has it, and the result widened back, by its sign at a signed type;
a shift's count is wrapped to 32 bits, below 1 leaves the value and at `n`
or more saturates. Written here from `core`'s semantics with Z3's own
operators, apart from the blaster's code, so the two hold each other.
"""

from __future__ import annotations

import re
from urllib.parse import unquote

TOKEN = re.compile(r"\|[^|]*\||\(|\)|[^()\s|]+")

# The eight integer types (`Geng.Refine.Width`): bits, and whether signed.
TYPES = {
    "Int": (32, True),
    "Int8": (8, True),
    "UInt8": (8, False),
    "Int16": (16, True),
    "UInt16": (16, False),
    "UInt32": (32, False),
    "Int64": (64, True),
    "UInt64": (64, False),
}

# `core`'s `Bitwise.Bits` methods and how many arguments each takes, as the
# checker's `Width.bitsArity` has them at a fixed-width type
# (`bits_table.py` holds the three to each other, review-2026-11-21 §8.8).
BIT_METHODS = {
    "and": 2,
    "or": 2,
    "xor": 2,
    "complement": 1,
    "popCount": 1,
    "shiftLeftBy": 2,
    "shiftRightBy": 2,
    "shiftRightZfBy": 2,
}


def parse(text: str) -> list:
    """Every s-expression in `text`, an atom a string and a list a list."""
    stack: list[list] = [[]]
    for t in TOKEN.findall(text):
        if t == "(":
            stack.append([])
        elif t == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(t)
    if len(stack) != 1:
        raise ValueError(f"unbalanced: {text!r}")
    return stack[0]


def show(e) -> str:
    return e if isinstance(e, str) else "(" + " ".join(show(x) for x in e) + ")"


def is_symbol(e) -> bool:
    return isinstance(e, str) and e.startswith("|")


def type_of(symbol: str) -> tuple[int, bool]:
    """An atom's type by the name after its last `^`, else `Int` (an atom's
    name inside another's is escaped, `^` as `%5E`). A `BigInt` has
    none, and `oracle.py` puts no question with one as bit vectors."""
    name = symbol.strip("|")
    m = re.search(r"\^([A-Za-z][A-Za-z0-9]*)$", name)
    if m is None:
        return TYPES["Int"]
    if m.group(1) not in TYPES:
        raise ValueError(f"no width for {symbol!r}")
    return TYPES[m.group(1)]


MEASURE_BITS = 8

REMAINDER = re.compile(r"^r\[([a-z])/([^/]*)/([^/]*)\]$")


def decode_lin(text: str) -> tuple[int, list[tuple[int, str]]]:
    """A linear form as an atom's name holds it (`Atom.encodeLin`): the
    constant, then each coefficient and its atom's name, unescaped."""
    parts = text.split(";")
    terms = []
    for p in parts[1:]:
        c, a = p.split(":", 1)
        terms.append((int(c), unquote(a)))
    return int(parts[0]), terms


def remainder_parts(name: str):
    """A remainder's or quotient's kind, divisor and dividend (`Atom.remainderParts`),
    or None."""
    m = REMAINDER.match(re.sub(r"\^[A-Za-z][A-Za-z0-9]*$", "", name))
    if m is None:
        return None
    return m.group(1), decode_lin(m.group(2)), decode_lin(m.group(3))


def held_to_type(name: str) -> bool:
    """Whether an atom is within its type's range (`Atom.heldToType`): not a
    product, a measure's own atom, nor a remainder or quotient that can take a
    value its type does not hold. In a predicate arithmetic is exact, so
    `(x * y) // 1` may be past `Int`, and holding it there bounded its dividend
    (review-2026-11-21 R7, `m4-refine-wrap.md` §WR92); the quotient beside a
    `UInt64`'s remainder by 2 is named as an `Int`, and is not one
    (`m4-refine-wrap.md` §WR111); and `modBy (x + y) a` may be as much as `x + y`
    (§WR112)."""
    if name.startswith(("p[", "u:")):
        return False
    parts = remainder_parts(name)
    if parts is None:
        return True
    kind, divisor, dividend = parts
    low, high = type_range(name)
    k = divisor[0] if not divisor[1] else None
    if k and kind in ("m", "t"):
        last = k + 1 if k < 0 else k - 1
        if low <= last <= high and (kind == "m" or low <= -last <= high):
            return True
        return kind == "t" and form_held(name, dividend)
    if kind == "m":
        return form_held(name, divisor) and form_held(name, dividend)
    if kind == "f" and low == 0 and (k < 0 if k is not None else not form_held(name, divisor)):
        return False
    return form_held(name, dividend)


def form_held(outer: str, form: tuple[int, list[tuple[int, str]]]) -> bool:
    """Whether a form is a constant or one value, and of OUTER's type."""
    const, terms = form
    if not terms:
        low, high = type_range(outer)
        return low <= const <= high
    return len(terms) == 1 and const == 0 and terms[0][0] == 1 and held_to_type(terms[0][1]) and holds_type(outer, terms[0][1])


def type_range(name: str) -> tuple[int, int]:
    bits, signed = type_of(name)
    return (-(2 ** (bits - 1)), 2 ** (bits - 1) - 1) if signed else (0, 2**bits - 1)


def holds_type(outer: str, inner: str) -> bool:
    """Whether every value of the type of `inner` is one of `outer`'s."""
    (a, b), (c, d) = type_range(outer), type_range(inner)
    return a <= c and d <= b


def number(e) -> int | None:
    if isinstance(e, str) and re.fullmatch(r"\d+", e):
        return int(e)
    if isinstance(e, list) and len(e) == 2 and e[0] == "-" and isinstance(e[1], str) and re.fullmatch(r"\d+", e[1]):
        return -int(e[1])
    return None


def check_define(d: list) -> None:
    """A `; define` this reads, or a `ValueError`: one it would not read is
    not let through to be left out of the question."""
    if d[0] == "product" and len(d) == 4:
        return
    if d[0] not in BIT_METHODS:
        raise ValueError(f"a define of no method this knows: {show(d)}")
    if len(d) < 3 or d[1] not in TYPES:
        raise ValueError(f"a bit call at a type this does not know: {show(d)}")
    if len(d) - 3 != BIT_METHODS[d[0]]:
        raise ValueError(f"{d[0]} takes {BIT_METHODS[d[0]]} operand(s), not {len(d) - 3}: {show(d)}")


def has_bits(defines: list[str]) -> bool:
    parsed = [parse(d)[0] for d in defines]
    for d in parsed:
        check_define(d)
    return any(d[0] in BIT_METHODS for d in parsed)


class Question:
    """One question's declarations, definitions and assertions as `QF_BV`."""

    def __init__(self, body: list[str], defines: list[str]):
        self.defines = [parse(d)[0] for d in defines]
        self.asserts = []
        self.symbols: list[str] = []
        for line in body:
            if line.startswith(";") or not line.strip():
                continue
            for e in parse(line):
                if e[0] == "declare-const":
                    self.symbols.append(e[1])
                elif e[0] == "assert":
                    self.asserts.append(e[1])
                else:
                    raise ValueError(f"not a declaration or an assertion: {line!r}")
        self.products = {d[1]: (d[2], d[3]) for d in self.defines if d[0] == "product"}
        self.calls = {d[2]: d for d in self.defines if d[0] in BIT_METHODS}
        for d in self.defines:
            for s in self._symbols_in(d):
                if s not in self.symbols:
                    self.symbols.append(s)
        self.width = self._width()

    def _symbols_in(self, e) -> list[str]:
        if is_symbol(e):
            return [e]
        if isinstance(e, list):
            return [s for x in e for s in self._symbols_in(x)]
        return []

    def bound(self, symbol: str) -> int:
        """At least the magnitude of any value `symbol` takes."""
        if symbol in self.products:
            x, y = self.products[symbol]
            return self.bound(x) * self.bound(y)
        name = symbol.strip("|")
        if not held_to_type(name) and remainder_parts(name) is not None:
            return self.remainder_bound(name)
        bits, _ = type_of(symbol)
        if name.startswith("u:"):
            # a fold measure's, an integer of any size: room past its type
            bits += MEASURE_BITS
        if symbol in self.calls and self.calls[symbol][1] in TYPES:
            bits = max(bits, TYPES[self.calls[symbol][1]][0])
        return 2**bits

    def lin_bound(self, lin: tuple[int, list[tuple[int, str]]]) -> int:
        const, terms = lin
        return abs(const) + sum(abs(c) * self.bound(f"|{a}|") for c, a in terms)

    def remainder_bound(self, name: str) -> int:
        """A remainder or quotient of exact arithmetic: a remainder is nearer 0
        than its divisor, a quotient by a whole number no further from 0 than
        its dividend (by 0, 0). By 0 a remainder is its dividend."""
        kind, divisor, dividend = remainder_parts(name)
        if kind not in ("m", "t"):
            return self.lin_bound(dividend)
        return self.lin_bound(divisor) + (0 if divisor[0] and not divisor[1] else self.lin_bound(dividend))

    def _term_bound(self, e) -> int:
        n = number(e)
        if n is not None:
            return abs(n)
        if is_symbol(e):
            return self.bound(e)
        if isinstance(e, list) and e[0] == "+":
            return sum(self._term_bound(x) for x in e[1:])
        if isinstance(e, list) and e[0] == "*":
            return self._term_bound(e[1]) * self._term_bound(e[2])
        if isinstance(e, list) and e[0] in ("and", "or", "not", ">=", "<=", ">", "<", "=", "distinct"):
            return max([self._term_bound(x) for x in e[1:]] or [0])
        if e in ("true", "false"):
            return 0
        raise ValueError(f"not a term over Int the checker writes: {show(e)}")

    def _width(self) -> int:
        biggest = max(
            [self.bound(s) for s in self.symbols]
            + [self._term_bound(a) for a in self.asserts]
            + [self._term_bound(x) for d in self.defines for x in d[3:] if d[0] in BIT_METHODS]
        )
        return biggest.bit_length() + 2

    def const(self, n: int, width: int | None = None) -> str:
        w = width or self.width
        return f"(_ bv{n % 2**w} {w})"

    def term(self, e) -> str:
        n = number(e)
        if n is not None:
            return self.const(n)
        if is_symbol(e):
            return e
        if e in ("true", "false"):
            return e
        head, args = e[0], e[1:]
        if head == "+":
            return "(bvadd " + " ".join(self.term(x) for x in args) + ")" if len(args) > 1 else self.term(args[0])
        if head == "*":
            return f"(bvmul {self.term(args[0])} {self.term(args[1])})"
        if head in ("and", "or", "not"):
            return f"({head} " + " ".join(self.term(x) for x in args) + ")"
        ops = {">=": "bvsge", "<=": "bvsle", ">": "bvsgt", "<": "bvslt"}
        if head in ops:
            return f"({ops[head]} {self.term(args[0])} {self.term(args[1])})"
        if head == "=":
            return f"(= {self.term(args[0])} {self.term(args[1])})"
        raise ValueError(f"not a term over Int the checker writes: {show(e)}")

    def call(self, d) -> str:
        """A bit call's value at `W`."""
        method, type_name, _, *operands = d
        n, signed = TYPES[type_name]
        w = self.width
        wide = [self.term(o) for o in operands]

        def narrow(t: str) -> str:
            return f"((_ extract {n - 1} 0) {t})"

        def widen(t: str) -> str:
            return f"((_ {'sign_extend' if signed else 'zero_extend'} {w - n}) {t})"

        if method in ("and", "or", "xor"):
            return widen(f"(bv{method} {narrow(wide[0])} {narrow(wide[1])})")
        if method == "complement":
            return widen(f"(bvnot {narrow(wide[0])})")
        if method == "popCount":
            # summed at 7 bits, which hold 64, then widened
            v = narrow(wide[0])
            total = "(bvadd " + " ".join(f"((_ zero_extend 6) ((_ extract {i} {i}) {v}))" for i in range(n)) + ")"
            return f"((_ zero_extend {w - 7}) {total})"
        count = f"((_ extract 31 0) {wide[0]})"
        value = narrow(wide[1])
        if n == 32:
            amount = count
        elif n < 32:
            amount = f"((_ extract {n - 1} 0) {count})"
        else:
            amount = f"((_ zero_extend {n - 32}) {count})"
        if method == "shiftLeftBy":
            shifted, saturated = f"(bvshl {value} {amount})", self.const(0, n)
        elif method == "shiftRightBy" and signed:
            shifted, saturated = f"(bvashr {value} {amount})", f"(bvashr {value} {self.const(n - 1, n)})"
        else:
            shifted, saturated = f"(bvlshr {value} {amount})", self.const(0, n)
        return widen(
            f"(ite (bvslt {count} {self.const(1, 32)}) {value} (ite (bvsge {count} {self.const(n, 32)}) {saturated} {shifted}))"
        )

    def lines(self) -> list[str]:
        out = [f"(declare-const {s} (_ BitVec {self.width}))" for s in self.symbols]
        for s in self.symbols:
            if s in self.products:
                x, y = self.products[s]
                out.append(f"(assert (= {s} (bvmul {x} {y})))")
            elif s in self.calls:
                out.append(f"(assert (= {s} {self.call(self.calls[s])}))")
            elif not held_to_type(s.strip("|")) and remainder_parts(s.strip("|")) is not None:
                b = self.remainder_bound(s.strip("|"))
                out.append(f"(assert (and (bvsge {s} {self.const(-b)}) (bvsle {s} {self.const(b)})))")
            elif s.startswith("|u:"):
                b = self.bound(s)
                out.append(f"(assert (and (bvsge {s} {self.const(-b)}) (bvsle {s} {self.const(b)})))")
            else:
                bits, signed = type_of(s)
                lo, hi = (-(2 ** (bits - 1)), 2 ** (bits - 1) - 1) if signed else (0, 2**bits - 1)
                out.append(f"(assert (and (bvsge {s} {self.const(lo)}) (bvsle {s} {self.const(hi)})))")
        out += [f"(assert {self.term(a)})" for a in self.asserts]
        return out

    def model(self, lines: list[str]) -> list[str]:
        """A refutation's values, `(assert (= |a| N))`, as words."""
        out = []
        for line in lines:
            for e in parse(line):
                out.append(f"(assert {self.term(e[1])})")
        return out
