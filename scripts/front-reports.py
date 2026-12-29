#!/usr/bin/env python3
"""Generate internal/front's reports from the Haskell's
(docs/m4-self-host.md §SH59 to §SH63).

    scripts/front-reports.py FAMILY OUTPUT

FAMILY is one of the families below: `syntax` writes
`Geng.Front.Report.Syntax` from `Reporting/Error/Syntax.hs`,
`canonicalize`, `instance`, `pattern`, `literal`, `main` and `capability`
the module of their name from the Haskell's, `type` writes `Geng.Front.Report.Solve` from `Reporting/Error/Type.hs`, and
`exit` writes `Geng.Front.Report.Exit` from the part of
`Reporting/Exit.hs` that `make` and `docs` reach. Format OUTPUT afterwards,
as every module of the tree is formatted.

The reports are written in a part of Haskell, and the script reads that
part in three passes:

1. It parses the module, with the layout rule.
2. It infers every expression's type by unification, as GHC does. A
   string literal is a `String` or a `Doc`, whichever its place wants
   (`OverloadedStrings`); a number is an `Int`, a `Word16` or an
   `Integer`; `String` is a list of `Char`, as in Haskell.
3. It writes the Geng from the typed tree. A list of `Char` is a Geng
   `String`, so `map`, `length`, `:` and a list literal become
   `String`'s functions there and `Array`'s elsewhere. `Word16`
   arithmetic wraps. A guard that fails falls through to the alternatives
   after it. A name bound again is renamed, since Geng does not shadow.

The functions of the Haskell's libraries a report calls are in LIBRARY:
each its Haskell type and the Geng it is written as. Anything outside
this part of Haskell, or a function not in LIBRARY, stops the script with
its line, so that every message is the Haskell's own text and no report
is written by hand."""
import itertools
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HS = ROOT / "compiler/compiler/src"
FRONT = ROOT / "internal/front/src/Geng/Front"
SOLVE = ROOT / "internal/solve/src/Geng/Solve"


class Fail(Exception):
    pass


FILE = ["?"]


def fail(where, what):
    raise Fail(f"{FILE[0]}:{where}: {what}")


# LEXING

KEYWORDS = {"case", "of", "let", "in", "if", "then", "else", "data", "deriving", "where", "type", "module", "import",
            "newtype", "instance", "class", "do"}
SYMBOLS = set("!#$%&*+./<=>?@\\^|-~:")
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'", "0": "\0", "a": "\a", "b": "\b", "f": "\f",
           "v": "\v"}


class Tok:
    def __init__(self, kind, text, line, col, first):
        self.kind, self.text, self.line, self.col, self.first = kind, text, line, col, first

    def __repr__(self):
        return f"{self.kind}:{self.text!r}@{self.line}"


def lex(src, line0):
    toks = []
    i, line, col, first = 0, line0, 1, True
    n = len(src)

    def adv(k):
        nonlocal i, line, col, first
        for _ in range(k):
            if src[i] == "\n":
                line, col, first = line + 1, 1, True
            else:
                col += 1
            i += 1

    def escape(where):
        nonlocal i
        adv(1)
        c = src[i]
        if c in ESCAPES:
            adv(1)
            return ESCAPES[c]
        if c == "&":
            adv(1)
            return ""
        if c.isspace():
            while src[i].isspace():
                adv(1)
            if src[i] != "\\":
                fail(where, "a string gap that does not end")
            adv(1)
            return ""
        if c == "x":
            adv(1)
            j = i
            while src[i] in "0123456789abcdefABCDEF":
                adv(1)
            return chr(int(src[j:i], 16))
        if c.isdigit():
            j = i
            while src[i].isdigit():
                adv(1)
            return chr(int(src[j:i]))
        fail(where, f"an escape \\{c}")

    while i < n:
        c = src[i]
        if c.isspace():
            adv(1)
            continue
        if src.startswith("--", i) and (i + 2 >= n or src[i + 2] == "-" or src[i + 2] not in SYMBOLS):
            while i < n and src[i] != "\n":
                adv(1)
            continue
        if src.startswith("{-", i):
            depth = 0
            while True:
                if src.startswith("{-", i):
                    depth += 1
                    adv(2)
                elif src.startswith("-}", i):
                    depth -= 1
                    adv(2)
                    if depth == 0:
                        break
                else:
                    adv(1)
            continue
        tl, tc, tf = line, col, first
        first = False

        def tok(kind, text):
            toks.append(Tok(kind, text, tl, tc, tf))

        if c == '"':
            adv(1)
            out = []
            while src[i] != '"':
                if src[i] == "\\":
                    out.append(escape(tl))
                else:
                    out.append(src[i])
                    adv(1)
            adv(1)
            tok("str", "".join(out))
        elif c == "'" and (src[i + 1] == "\\" or src[i + 2] == "'"):
            adv(1)
            ch = escape(tl) if src[i] == "\\" else src[i]
            if src[i] != "'":
                adv(1)
            if src[i] != "'":
                fail(tl, "a character literal")
            adv(1)
            tok("chr", ch)
        elif c.isdigit():
            m = re.match(r"0[xX][0-9a-fA-F]+|\d+", src[i:])
            adv(len(m.group()))
            tok("int", int(m.group(), 0))
        elif c.isalpha() or c == "_":
            m = re.match(r"(?:[A-Z][A-Za-z0-9_']*\.)*[A-Za-z_][A-Za-z0-9_']*", src[i:])
            text = m.group()
            adv(len(text))
            last = text.rsplit(".", 1)[-1]
            if text in KEYWORDS:
                tok("kw", text)
            elif last[0].isupper():
                tok("con", text)
            else:
                tok("var", text)
            # a qualified operator: Map.! and the like
        elif c in "()[],;{}":
            adv(1)
            tok("special", c)
        elif c == "`":
            m = re.match(r"`([A-Za-z_.][A-Za-z0-9_'.]*)`", src[i:])
            adv(len(m.group()))
            tok("op", m.group(1))
        elif c in SYMBOLS:
            j = i
            while i < n and src[i] in SYMBOLS:
                adv(1)
            tok("op", src[j:i])
        else:
            fail(tl, f"a character {c!r}")
    toks.append(Tok("eof", "", line + 1, 0, True))
    return toks


# PARSING, WITH THE LAYOUT RULE

# (precedence, associativity)
OPS = {
    "$": (0, "r"), "||": (2, "r"), "&&": (3, "r"),
    "==": (4, "n"), "/=": (4, "n"), "<": (4, "n"), "<=": (4, "n"), ">": (4, "n"), ">=": (4, "n"), "elem": (4, "n"),
    "notElem": (4, "n"),
    "++": (5, "r"), ":": (5, "r"), "<>": (6, "r"), "<+>": (6, "r"), "+": (6, "l"), "-": (6, "l"), "*": (7, "l"),
    "div": (7, "l"), "mod": (7, "l"), ".": (9, "r"), "!!": (9, "l"), "|>": (0, "l"), "<$>": (4, "l"),
}
CLOSERS = {")", "]", ",", "in", "then", "else", "of", "|", "->", "=", "<-", "::", "@"}


class Parser:
    def __init__(self, toks):
        self.t, self.i, self.ctx, self.semi = toks, 0, [0], None

    def raw(self):
        return self.t[self.i]

    def peek(self):
        t = self.t[self.i]
        if t.kind == "eof":
            return Tok("vend", "", t.line, 0, True)
        if t.first and self.ctx:
            if t.col < self.ctx[-1]:
                return Tok("vend", "", t.line, t.col, True)
            if t.col == self.ctx[-1] and self.semi != self.i:
                return Tok("vsemi", "", t.line, t.col, True)
        return t

    def is_(self, kind, text=None):
        t = self.peek()
        return t.kind == kind and (text is None or t.text == text)

    def take(self, kind=None, text=None):
        t = self.peek()
        if (kind and t.kind != kind) or (text is not None and t.text != text):
            fail(t.line, f"expected {kind} {text!r}, saw {t.kind} {t.text!r}")
        if t.kind == "vsemi":
            self.semi = self.i
            return t
        if t.kind == "vend":
            fail(t.line, "a block ends here")
        self.i += 1
        return t

    def block(self, item):
        col = self.raw().col
        self.ctx.append(col)
        self.semi = self.i
        items = [item()]
        while self.is_("vsemi") or self.is_("special", ";"):
            self.take()
            items.append(item())
        self.ctx.pop()
        return items

    def skip_item(self):
        """Every token to the end of this item."""
        while not self.is_("vsemi") and not self.is_("vend"):
            self.take()

    # declarations

    def decls(self):
        out = []
        self.ctx = [1]
        self.semi = self.i
        while self.raw().kind != "eof":
            if self.is_("vsemi"):
                self.take("vsemi")
            out.append(self.decl())
        return out

    def decl(self):
        t = self.peek()
        if t.kind == "kw" and t.text in ("data", "newtype"):
            self.take()
            head = []
            while not self.is_("op", "="):
                head.append(self.take().text)
            self.take("op", "=")
            if self.is_("special", "{") or (self.is_("con") and self.t[self.i + 1].kind == "special" and self.t[self.i + 1].text == "{"):
                # a record type: kept as its tokens, which no report reads
                self.skip_item()
                return ("skip", t.line, head[0])
            alts = []
            while True:
                if self.is_("op", "|"):
                    self.take()
                ctor = self.take("con").text
                fields = []
                while self.is_("con") or self.is_("special", "(") or self.is_("special", "[") or self.is_("op", "!") or self.is_("var"):
                    if self.is_("op", "!"):
                        self.take()
                    fields.append(self.atype_tokens())
                alts.append((ctor, fields))
                if self.is_("op", "|"):
                    continue
                break
            if self.is_("kw", "deriving"):
                self.take()
                if self.is_("special", "("):
                    self.take()
                    while not self.is_("special", ")"):
                        self.take()
                    self.take()
                else:
                    self.take()
            return ("data", t.line, head[0], head[1:], alts)
        if t.kind == "kw" and t.text in ("instance", "class", "type"):
            self.take()
            self.skip_item()
            return ("skip", t.line, t.text)
        if t.kind == "special" and t.text == "(":
            # an operator's equation, which no report needs
            self.skip_item()
            return ("skip", t.line, "operator")
        name = self.take("var").text
        if self.is_("op", "::"):
            self.take()
            toks = []
            while not self.is_("vsemi") and not self.is_("vend"):
                toks.append(self.take())
            return ("sig", t.line, name, toks)
        args = []
        while not self.is_("op", "=") and not self.is_("op", "|"):
            args.append(self.apat())
        return ("def", t.line, name, args, self.rhs("="))

    def atype_tokens(self):
        """One field of a constructor: a type in parentheses or brackets,
        or one name."""
        t = self.take()
        if t.kind == "special" and t.text in "([":
            close = ")" if t.text == "(" else "]"
            toks, depth = [t], 1
            while depth:
                x = self.take()
                toks.append(x)
                if x.kind == "special" and x.text in "([":
                    depth += 1
                elif x.kind == "special" and x.text in ")]":
                    depth -= 1
            return toks
        return [t]

    def rhs(self, eq):
        """`= e`, or guards `| g = e`, then perhaps `where` and its
        bindings."""
        t = self.peek()
        if self.is_("op", "|"):
            guards = []
            while self.is_("op", "|"):
                self.take()
                g = self.expr()
                self.take("op", eq)
                guards.append((g, self.expr()))
            body = ("guarded", t.line, guards)
        else:
            self.take("op", eq)
            body = self.expr()
        if self.is_("kw", "where"):
            self.take()
            binds = self.block(self.binding)
            body = ("let", t.line, binds, body)
        return body

    # expressions

    def expr(self):
        e = self.opexpr(0)
        if self.is_("op", "::"):
            # an annotation: the type is the one inferred anyway
            self.take()
            depth = 0
            while True:
                x = self.peek()
                if x.kind in ("vsemi", "vend") or (depth == 0 and x.kind == "special" and x.text in ")],"):
                    break
                if x.kind == "special" and x.text in "([":
                    depth += 1
                if x.kind == "special" and x.text in ")]":
                    depth -= 1
                self.take()
        return e

    def operand(self):
        t = self.peek()
        if t.kind == "kw" and t.text == "let":
            self.take()
            binds = self.block(self.binding)
            self.take("kw", "in")
            return ("let", t.line, binds, self.expr())
        if t.kind == "kw" and t.text == "if":
            self.take()
            c = self.expr()
            self.take("kw", "then")
            a = self.expr()
            self.take("kw", "else")
            return ("if", t.line, c, a, self.expr())
        if t.kind == "kw" and t.text == "case":
            self.take()
            s = self.expr()
            self.take("kw", "of")
            return ("case", t.line, s, self.block(self.alt))
        if t.kind == "op" and t.text == "\\":
            self.take()
            pats = []
            while not self.is_("op", "->"):
                pats.append(self.apat())
            self.take("op", "->")
            return ("lam", t.line, pats, self.expr())
        if t.kind == "op" and t.text == "-":
            self.take()
            return ("neg", t.line, self.operand())
        f = self.aexp()
        if f is None:
            fail(t.line, f"an expression, saw {t.kind} {t.text!r}")
        args = []
        while True:
            a = self.aexp()
            if a is None:
                break
            args.append(a)
        return ("app", t.line, f, args) if args else f

    def opexpr(self, minprec):
        left = self.operand()
        while True:
            t = self.peek()
            if t.kind != "op" or t.text not in OPS:
                if t.kind == "op" and t.text not in CLOSERS:
                    fail(t.line, f"an operator {t.text!r}")
                return left
            prec, assoc = OPS[t.text]
            if prec < minprec:
                return left
            # a section's operator, `(e op)`, has no right side
            nxt = self.t[self.i + 1]
            if nxt.kind == "special" and nxt.text == ")":
                return left
            self.take()
            right = self.opexpr(prec + 1 if assoc in "ln" else prec)
            left = ("op", t.line, t.text, left, right)

    def aexp(self):
        t = self.peek()
        if t.kind in ("var", "con"):
            self.take()
            return (t.kind, t.line, t.text)
        if t.kind in ("str", "chr", "int"):
            self.take()
            return (t.kind, t.line, t.text)
        if t.kind == "special" and t.text == "(":
            self.take()
            # sections: (op), (op e), (e op)
            if self.is_("op") and self.peek().text not in ("\\", "-"):
                op = self.take().text
                if self.is_("special", ")"):
                    self.take()
                    return ("section", t.line, op, None, None)
                right = self.expr()
                self.take("special", ")")
                return ("section", t.line, op, None, right)
            if self.is_("op", "-") and self.t[self.i + 1].kind == "special" and self.t[self.i + 1].text == ")":
                self.take()
                self.take()
                return ("section", t.line, "-", None, None)
            if self.is_("special", ")"):
                self.take()
                return ("unit", t.line)
            items = [self.expr()]
            if self.is_("op") and self.peek().text in OPS:
                op = self.take().text
                self.take("special", ")")
                return ("section", t.line, op, items[0], None)
            while self.is_("special", ","):
                self.take()
                items.append(self.expr())
            self.take("special", ")")
            return ("paren", t.line, items[0]) if len(items) == 1 else ("tuple", t.line, items)
        if t.kind == "special" and t.text == "[":
            self.take()
            items = []
            if not self.is_("special", "]"):
                items.append(self.expr())
                if self.is_("op", "|"):
                    self.take()
                    quals = [self.qual()]
                    while self.is_("special", ","):
                        self.take()
                        quals.append(self.qual())
                    self.take("special", "]")
                    return ("comp", t.line, items[0], quals)
                if self.is_("op", ".."):
                    self.take()
                    end = self.expr()
                    self.take("special", "]")
                    return ("range", t.line, items[0], end)
                while self.is_("special", ","):
                    self.take()
                    items.append(self.expr())
            self.take("special", "]")
            return ("list", t.line, items)
        return None

    def qual(self):
        """A generator `p <- e` or a guard."""
        save = self.i
        try:
            p = self.pat()
            if self.is_("op", "<-"):
                self.take()
                return ("gen", p, self.expr())
        except Fail:
            pass
        self.i = save
        return ("guard", self.expr())

    def binding(self):
        t = self.peek()
        if t.kind == "var" and not (self.t[self.i + 1].kind == "op" and self.t[self.i + 1].text in ("@", ":")):
            name = self.take().text
            if self.is_("op", "::"):
                self.take()
                self.skip_item()
                return ("sig", t.line, name, None)
            args = []
            while not self.is_("op", "=") and not self.is_("op", "|"):
                args.append(self.apat())
            return ("bind", t.line, ("pvar", t.line, name), args, self.rhs("="))
        p = self.pat()
        return ("bind", t.line, p, [], self.rhs("="))

    def alt(self):
        t = self.peek()
        p = self.pat()
        return ("alt", t.line, p, self.rhs("->"))

    # patterns

    def pat(self):
        p = self.pat1()
        if self.is_("op", ":"):
            t = self.take()
            return ("pcons", t.line, p, self.pat())
        return p

    def pat1(self):
        t = self.peek()
        if t.kind == "con":
            self.take()
            args = []
            while True:
                a = self.apat(optional=True)
                if a is None:
                    break
                args.append(a)
            return ("pcon", t.line, t.text, args)
        return self.apat()

    def apat(self, optional=False):
        t = self.peek()
        if t.kind == "var":
            self.take()
            if self.is_("op", "@"):
                self.take()
                return ("pas", t.line, t.text, self.apat())
            return ("pwild", t.line) if t.text == "_" else ("pvar", t.line, t.text)
        if t.kind == "con":
            self.take()
            return ("pcon", t.line, t.text, [])
        if t.kind in ("str", "chr", "int"):
            self.take()
            return ("plit", t.line, t.kind, t.text)
        if t.kind == "special" and t.text == "(":
            self.take()
            if self.is_("special", ")"):
                self.take()
                return ("punit", t.line)
            items = [self.pat()]
            while self.is_("special", ","):
                self.take()
                items.append(self.pat())
            self.take("special", ")")
            return items[0] if len(items) == 1 else ("ptuple", t.line, items)
        if t.kind == "special" and t.text == "[":
            self.take()
            items = []
            if not self.is_("special", "]"):
                items.append(self.pat())
                while self.is_("special", ","):
                    self.take()
                    items.append(self.pat())
            self.take("special", "]")
            return ("plist", t.line, items)
        if optional:
            return None
        fail(t.line, f"a pattern, saw {t.kind} {t.text!r}")


# TYPES

class V:
    """A type variable: `ref` once it is known; `cls` "str" for a string
    literal's (a `[Char]` or a `Doc`), "num" for a number's."""
    count = itertools.count()

    def __init__(self, cls=None):
        self.id, self.ref, self.cls = next(V.count), None, cls

    def __repr__(self):
        return f"?{self.id}{self.cls or ''}" if self.ref is None else repr(self.ref)


class T:
    """A type applied to its arguments. A tuple's, unified with another
    tuple's, forwards to it (`fwd`), so that a record's names given one
    later are the other's too."""

    def __init__(self, name, args=()):
        self.name, self.args, self.fwd = name, list(args), None

    def __repr__(self):
        if self.name == "->":
            return f"({self.args[0]} -> {self.args[1]})"
        if self.name == "[]":
            return f"[{self.args[0]}]"
        return self.name if not self.args else f"({self.name} {' '.join(map(repr, self.args))})"


def prune(t):
    while (isinstance(t, V) and t.ref is not None) or (isinstance(t, T) and t.fwd is not None):
        t = t.ref if isinstance(t, V) else t.fwd
    return t


def fun(*ts):
    t = ts[-1]
    for a in reversed(ts[:-1]):
        t = T("->", [a, t])
    return t


def lst(t):
    return T("[]", [t])


def rec(names, args):
    """A record the Geng has where the Haskell has a tuple."""
    return T("rec:" + ",".join(names), args)


def rec_names(t):
    t = prune(t) if t is not None else None
    if isinstance(t, T) and t.name.startswith("rec:"):
        return t.name[4:].split(",")
    if isinstance(t, T) and t.name in NAMED_TUPLES:
        return NAMED_TUPLES[t.name][0]
    return None


CHAR, STRING_T = T("Char"), None
NUMS = {"Int", "Word16", "Integer"}


def occurs(v, t):
    t = prune(t)
    if t is v:
        return True
    return isinstance(t, T) and any(occurs(v, a) for a in t.args)


def unify(a, b, line):
    a, b = prune(a), prune(b)
    if a is b:
        return
    if isinstance(a, V) or isinstance(b, V):
        if not isinstance(a, V):
            a, b = b, a
        if isinstance(b, V):
            if a.cls and b.cls and a.cls != b.cls:
                fail(line, f"a string that is a number")
            b.cls = b.cls or a.cls
            a.ref = b
            return
        if occurs(a, b):
            fail(line, f"an infinite type {a} = {b}")
        if a.cls == "str":
            if b.name == "[]":
                a.ref = b
                unify(b.args[0], CHAR, line)
                return
            if b.name != "Doc":
                fail(line, f"a string literal where a {show_type(b)} is wanted")
        if a.cls == "num" and b.name not in NUMS:
            fail(line, f"a number where a {show_type(b)} is wanted")
        a.ref = b
        return
    for x, y in ((a, b), (b, a)):
        if x.name.startswith("rec:") and re.fullmatch(r"\(\d+\)", y.name) and len(x.args) == len(y.args):
            # a tuple where a record of named fields is wanted: it is that
            # record, wherever else it is held
            for p, q in zip(x.args, y.args):
                unify(p, q, line)
            y.fwd = x
            return
        if x.name in NAMED_TUPLES and re.fullmatch(r"\(\d+\)", y.name):
            types = NAMED_TUPLES[x.name][1]()
            if len(types) != len(y.args):
                fail(line, f"a tuple of {len(y.args)} where a {x.name} is wanted")
            for p, q in zip(types, y.args):
                unify(p, q, line)
            return
    if a.name != b.name or len(a.args) != len(b.args):
        fail(line, f"a {show_type(a)} where a {show_type(b)} is wanted")
    for x, y in zip(a.args, b.args):
        unify(x, y, line)
    if re.fullmatch(r"\(\d+\)", a.name) or a.name.startswith("rec:"):
        a.fwd = b


def resolve(t):
    """The type with every variable known replaced, and each literal's
    that is not given its default."""
    t = prune(t)
    if isinstance(t, V):
        if t.cls == "str":
            t.ref = lst(CHAR)
            return t.ref
        if t.cls == "num":
            t.ref = T("Int")
            return t.ref
        return t
    return T(t.name, [resolve(a) for a in t.args])


def show_type(t):
    t = prune(t)
    if isinstance(t, V):
        return "a" + str(t.id)
    if t.name == "[]" and prune(t.args[0]) is not None and isinstance(prune(t.args[0]), T) and prune(t.args[0]).name == "Char":
        return "String"
    return repr(t)


def is_string(t):
    t = prune(t)
    return isinstance(t, T) and t.name == "[]" and isinstance(prune(t.args[0]), T) and prune(t.args[0]).name == "Char"


def is_con(t, name):
    t = prune(t)
    return isinstance(t, T) and t.name == name


# Haskell type names, as the reports' signatures and the libraries'
# write them, and what they are here. A name not here is an error type of
# the family's own, or stops the script.
TYPE_NAMES = {
    "Code.Source": "Source", "Source": "Source", "Row": "Word16", "Col": "Word16", "Word16": "Word16", "Int": "Int",
    "Integer": "Integer", "Bool": "Bool", "Char": "Char", "Char.Char": "Char", "D.Doc": "Doc", "P.Doc": "Doc",
    "Doc": "Doc", "Report.Report": "Report", "A.Region": "Region", "A.Position": "Position", "Maybe": "Maybe",
    "Code.Next": "Next", "Index.ZeroBased": "Int", "ModuleName.Canonical": "ModuleName", "Set.Set": "Set",
    "Map.Map": "Map", "OneOrMore.OneOrMore": "OneOrMore", "A.Located": "Located",
    # the library's entries write these as themselves
    "Region": "Region", "Position": "Position", "Report": "Report", "Next": "Next", "Located": "Located",
    "ModuleName": "ModuleName", "GN.Suffix": "E.Suffix",
    "Src.Type": "SrcType", "Can.Type": "CanType", "Core.Type": "CoreType", "Extern.Problem": "ExternProblem",
    "RT.Context": "RTContext", "L.Localizer": "Localizer", "SrcType": "SrcType", "CanType": "CanType",
    "CoreType": "CoreType", "ExternProblem": "ExternProblem", "RTContext": "RTContext", "Localizer": "Localizer",
    "Index.ZeroBased": "Int", "Set": "Set", "Map": "Map", "OneOrMore": "OneOrMore",
}
STRINGS = {"Name.Name", "N.Name", "ES.String", "ModuleName.Raw", "String", "[Char]", "Name", "Pkg.Name", "V.Version", "FilePath"}


NONEMPTY = T("NonEmpty")


def parse_type(toks, env, aliases, line):
    """A Haskell type from its tokens; `env` maps its variables."""
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        pos[0] += 1
        return toks[pos[0] - 1]

    def typ():
        t = btype()
        x = peek()
        if x is not None and x.kind == "op" and x.text == "->":
            take()
            return fun(t, typ())
        return t

    def btype():
        head = atype()
        args = []
        while True:
            x = peek()
            if x is None or (x.kind == "op") or (x.kind == "special" and x.text in ")],"):
                break
            args.append(atype())
        if head == NONEMPTY:
            # a list with a first element, which the front has as an array
            return lst(args[0])
        if args:
            if not isinstance(head, T) or head.args:
                fail(line, "an applied type variable")
            return T(head.name, args)
        return head

    def atype():
        x = take()
        if x.kind == "special" and x.text == "(":
            if peek().kind == "special" and peek().text == ")":
                take()
                return T("()")
            items = [typ()]
            while peek().kind == "special" and peek().text == ",":
                take()
                items.append(typ())
            take()
            return items[0] if len(items) == 1 else T(f"({len(items)})", items)
        if x.kind == "special" and x.text == "[":
            t = typ()
            take()
            return lst(t)
        if x.kind == "var":
            if x.text not in env:
                env[x.text] = V()
            return env[x.text]
        if x.kind == "con" and x.text.startswith("R'"):
            # a record of named fields, as a library's type writes it
            return T("rec:" + ",".join(x.text.split("'")[1:]))
        if x.kind == "con":
            # the module's own types first: Syntax.hs hides the Prelude's
            # String and Char for its own
            if x.text in aliases:
                return aliases[x.text]()
            if x.text in STRINGS:
                return lst(CHAR)
            if x.text == "NE.List":
                return NONEMPTY
            if x.text in TYPE_NAMES:
                return T(TYPE_NAMES[x.text])
            fail(line, f"a type {x.text}")
        fail(line, f"a type, saw {x.text!r}")

    t = typ()
    if pos[0] != len(toks):
        fail(line, f"a type that goes on: {' '.join(x.text for x in toks[pos[0]:])}")
    return t


def type_of(text, aliases=None, line=0):
    """A type written as Haskell, for the library's entries."""
    return parse_type(lex(text, 0)[:-1], {}, aliases or {}, line)


# GENG TYPES, FOR THE SIGNATURES WRITTEN

GENG_TYPE_NAMES = {"SrcType": "Src.Type", "CanType": "Can.Type", "CoreType": "Extern.Type",
                   "ExternProblem": "Extern.Problem", "RTContext": "RT.Context", "Localizer": "RT.Localizer",
                   "Located": "Located", "Word16": "Int", "Integer": "String", "Source": "Code.Source", "Next": "Code.Next",
                   "ModuleName": "Can.ModuleName", "Position": "{ row : Int, col : Int }", "()": "{}"}
# A family whose Geng has the Haskell's maps as `Dict`s rather than their
# entries.
MAP_AS_DICT = [False]
# the family's own record types, by the name the generator has for them
RECORD_TYPES = set()
TUPLE_NAMES = ["first", "second", "third", "fourth", "fifth"]
# Types the library has as Haskell tuples and Geng as records: each its
# fields' names and types.
NAMED_TUPLES = {"Position": (["row", "col"], lambda: [T("Word16"), T("Word16")])}


def geng_type(t, names):
    t = prune(t)
    if isinstance(t, V):
        return "a" + str(t.id)
    if is_string(t):
        return "String"
    if t.name == "->":
        a = geng_type(t.args[0], names)
        return (f"({a})" if is_con(t.args[0], "->") else a) + " -> " + geng_type(t.args[1], names)
    if t.name == "[]" or t.name == "Set":
        return "Array " + paren(geng_type(t.args[0], names))
    if t.name == "Map" and MAP_AS_DICT[0]:
        return f"Dict {paren(geng_type(t.args[0], names))} {paren(geng_type(t.args[1], names))}"
    if t.name == "Map":
        return f"Array {{ key : {geng_type(t.args[0], names)}, value : {geng_type(t.args[1], names)} }}"
    if re.fullmatch(r"\(\d+\)", t.name) or t.name.startswith("rec:"):
        fields = rec_names(t) or TUPLE_NAMES
        return "{ " + ", ".join(f"{n} : {geng_type(a, names)}" for n, a in zip(fields, t.args)) + " }"
    head = names.get(t.name, GENG_TYPE_NAMES.get(t.name, t.name))
    return " ".join([head] + [paren(geng_type(a, names)) for a in t.args])


def paren(s):
    return f"({s})" if (" " in s and not s.startswith("{")) else s


# EMITTING

class Out:
    """An expression's Geng as lines; `atom` when it needs no parentheses
    as an argument; `block` when it is an `if`, a `when` or a `let`, which
    take everything after them."""

    def __init__(self, lines, atom, block=False):
        self.lines, self.atom, self.block = lines, atom, block

    def one(self):
        return len(self.lines) == 1

    def arg(self):
        if self.atom:
            return self
        if self.one():
            return Out(["(" + self.lines[0] + ")"], True)
        return Out(["(" + self.lines[0]] + [" " + ln for ln in self.lines[1:]] + [")"], True)


def flat(s, atom=True):
    return Out([s], atom)


def apply(f, args, atom=False):
    parts = [a.arg() for a in args]
    if not parts:
        return f
    f = f.arg() if f.block or (not f.atom and not re.fullmatch(r"[\w.]+", f.lines[0])) else f
    if all(p.one() for p in parts) and f.one() and len(f.lines[0]) + sum(len(p.lines[0]) + 1 for p in parts) < 100:
        return Out([" ".join([f.lines[0]] + [p.lines[0] for p in parts])], atom)
    lines = list(f.lines)
    for p in parts:
        lines += ["    " + ln for ln in p.lines]
    return Out(lines, atom)


def binop(left, op, right):
    l = left.arg() if left.block else left
    r = right.arg() if right.block else right
    if l.one() and r.one() and len(l.lines[0]) + len(r.lines[0]) < 100:
        return Out([f"{l.lines[0]} {op} {r.lines[0]}"], False)
    return Out(l.lines[:-1] + [l.lines[-1]] + ["    " + op + " " + r.lines[0]] + ["    " + ln for ln in r.lines[1:]], False)


def string_literal(s):
    out = []
    for c in s:
        if c == '"':
            out.append('\\"')
        elif c == "\\":
            out.append("\\\\")
        elif c == "\n":
            out.append("\\n")
        elif c == "\t":
            out.append("\\t")
        elif c == "\r":
            out.append("\\r")
        elif ord(c) < 0x20 or 0x7F <= ord(c) < 0xA0 or ord(c) in (0x2028, 0x2029) or 0x202A <= ord(c) <= 0x202E or 0x2066 <= ord(c) <= 0x2069:
            out.append(f"\\u{{{ord(c):04X}}}")
        else:
            out.append(c)
    return '"' + "".join(out) + '"'


def char_literal(c):
    if c == "'":
        return "'\\''"
    if c == "\\":
        return "'\\\\'"
    if c == "\n":
        return "'\\n'"
    if ord(c) < 0x20 or ord(c) >= 0x7F:
        return f"'\\u{{{ord(c):04X}}}'"
    return f"'{c}'"


def one_line(o, line):
    if o.one():
        return o
    text = " ".join(ln.strip() for ln in o.lines)
    if re.search(r"\b(when|let|if)\b", re.sub(r'"(\\.|[^"\\])*"', '""', text)):
        fail(line, "a condition with a block in it")
    return Out([text], o.atom)


def paren_if_op(o):
    if o.atom or not o.one():
        return o.arg()
    s = o.lines[0]
    return o.arg() if re.search(r" (\|\||&&|==|/=|<|>|<=|>=|\+|-|\*|\+\+|<<) ", s) or s.startswith(("modBy ", "\\")) else o


def binop_all(conds):
    """Guards that must all hold."""
    return flat(" && ".join(paren_if_op(c).lines[0] for c in conds))


def ifthen(c, a, b):
    return Out(["if " + c.lines[0] + " then"] + ["    " + ln for ln in a.lines] + ["", "else"]
               + ["    " + ln for ln in b.lines], False, True)


def record_out(fields):
    lines = []
    for i, (n, o) in enumerate(fields):
        lead = ("{ " if i == 0 else ", ") + n + " ="
        if o.one():
            lines.append(lead + " " + o.lines[0])
        else:
            lines.append(lead)
            lines += ["    " + ln for ln in o.lines]
    return Out(lines + ["}"], True)


def list_out(outs):
    if not outs:
        return flat("[]")
    if all(o.one() for o in outs) and sum(len(o.lines[0]) + 2 for o in outs) < 90:
        return flat("[ " + ", ".join(o.lines[0] for o in outs) + " ]")
    lines = []
    for i, o in enumerate(outs):
        lines.append(("[ " if i == 0 else ", ") + o.lines[0])
        lines += ["  " + ln for ln in o.lines[1:]]
    return Out(lines + ["]"], True)


GENG_KEYWORDS = {"when", "is", "meant", "exposing", "as", "alias", "port", "type", "module", "import", "where", "case",
                 "of", "let", "in", "if", "then", "else", "infix", "effect", "command", "subscription"}


# THE LIBRARY
#
# A Haskell function a report calls: its type, as Haskell writes it, and
# how it is written in Geng, either a name or a function of its arguments
# (each an Arg: its Geng, its type and its tree) that gives the Geng. A
# function given fewer arguments than its entry takes is written as a
# lambda of the rest.

class Arg:
    def __init__(self, out, type_, node):
        self.out, self.type, self.node = out, type_, node


def call_of(name):
    def emit(gen, args):
        return apply(flat(name), [a.out for a in args])
    return emit


def identity(gen, args):
    return args[0].out


def by_string(if_string, otherwise, at=1):
    """`map`, `length` and their like: `String`'s where the list is of
    characters, `Array`'s where it is not."""
    def emit(gen, args):
        name = if_string if is_string(args[at].type) else otherwise
        if callable(name):
            return name(gen, args)
        return apply(flat(name), [a.out for a in args])
    return emit


def tuple_record(names):
    """A tuple argument to a function whose Geng takes a record of these
    names: the record, from a tuple literal or a tuple's fields."""
    def to(gen, a):
        return gen.emit_record(a.node, gen.scope, names)
    return to


def is_identity(node):
    """Whether the expression is a library function that Geng writes as
    its argument, `Name.toChars` among them."""
    node = strip_paren(node)
    return node[0] == "var" and node[2] in LIBRARY and LIBRARY[node[2]][1] is identity


def strip_paren(node):
    while node[0] == "paren":
        node = node[2]
    return node


def field_of(arg, i):
    """A tuple's field: `fst`'s and `snd`'s."""
    if not arg.out.one():
        fail(arg.node[1], "a field of a tuple written on several lines")
    return flat(arg.out.arg().lines[0] + "." + (rec_names(arg.type) or TUPLE_NAMES)[i])


def show_emit(gen, args):
    t = prune(args[0].type)
    if is_con(t, "Int") or is_con(t, "Word16"):
        return apply(flat("String.fromInt"), [args[0].out])
    if is_con(t, "Integer"):
        return args[0].out
    fail(args[0].node[1], f"show of a {show_type(t)}")


def snippet(gen, args):
    pair = tuple_record(["before", "after"])(gen, args[3])
    return apply(flat("Code.toSnippet"), [args[0].out, args[1].out, args[2].out, pair])


def to_pair(gen, args):
    one = tuple_record(["oneStart", "oneEnd"])(gen, args[3])
    two = tuple_record(["twoStart", "twoMiddle", "twoEnd"])(gen, args[4])
    return apply(flat("Code.toPair"), [args[0].out, args[1].out, args[2].out, one, two])


def report(gen, args):
    return record_out([("title", args[0].out), ("region", args[1].out), ("message", args[3].out)])


def region(gen, args):
    return record_out([("start", args[0].out), ("end", args[1].out)])


def position(gen, args):
    return record_out([("row", args[0].out), ("col", args[1].out)])


def cons_emit(gen, args):
    if is_string(args[1].type):
        return binop(apply(flat("String.fromChar"), [args[0].out]), "++", args[1].out)
    return apply(flat("Array.pushFirst"), [args[0].out, args[1].out])


def append_emit(gen, args):
    if is_con(args[0].type, "Doc"):
        return apply(flat("D.append"), [args[0].out, args[1].out])
    return binop(args[0].out, "++", args[1].out)


def elem_emit(gen, args):
    xs = strip_paren(args[1].node)
    if is_string(args[1].type) and xs[0] == "list" and all(x[0] == "chr" for x in xs[2]):
        return apply(flat("Array.member"), [args[0].out, list_out([flat(char_literal(x[2])) for x in xs[2]])])
    if is_string(args[1].type):
        return apply(flat("Array.member"), [args[0].out, apply(flat("String.toArray"), [args[1].out])])
    return apply(flat("Array.member"), [args[0].out, args[1].out])


def maybe_emit(gen, args):
    return apply(flat("Maybe.withDefault"), [args[0].out, apply(flat("Maybe.map"), [args[1].out, args[2].out])])


def compose(gen, args):
    return binop(paren_if_op(args[0].out), "<<", paren_if_op(args[1].out))


LIBRARY = {
    # Reporting.Doc
    "D.reflow": ("String -> Doc", "RD.reflow"),
    "D.stack": ("[Doc] -> Doc", "RD.stack"),
    "D.toSimpleNote": ("String -> Doc", "RD.toSimpleNote"),
    "D.toSimpleHint": ("String -> Doc", "RD.toSimpleHint"),
    "D.toFancyNote": ("[Doc] -> Doc", "RD.toFancyNote"),
    "D.toFancyHint": ("[Doc] -> Doc", "RD.toFancyHint"),
    "D.fromChars": ("String -> Doc", "RD.fromChars"),
    "D.fromName": ("String -> Doc", "RD.fromChars"),
    "D.reflowLink": ("String -> String -> String -> Doc", "RD.reflowLink"),
    "D.link": ("String -> String -> String -> String -> Doc", "RD.link"),
    "D.fancyLink": ("String -> [Doc] -> String -> [Doc] -> Doc", "RD.fancyLink"),
    "D.commaSep": ("Doc -> (Doc -> Doc) -> [Doc] -> [Doc]", "RD.commaSep"),
    "D.args": ("Int -> String", "RD.args"),
    "D.moreArgs": ("Int -> String", "RD.moreArgs"),
    "D.intToOrdinal": ("Int -> String", "RD.intToOrdinal"),
    "D.ordinal": ("Int -> String", "RD.ordinal"),
    "D.cycle": ("Int -> String -> [String] -> Doc", "RD.cycle"),
    # the document library, which Reporting.Doc exports
    "D.fillSep": ("[Doc] -> Doc", "D.fillSep"),
    "D.vcat": ("[Doc] -> Doc", "D.vcat"),
    "D.hsep": ("[Doc] -> Doc", "D.hsep"),
    "D.hcat": ("[Doc] -> Doc", "D.hcat"),
    "D.sep": ("[Doc] -> Doc", "D.sep"),
    "D.cat": ("[Doc] -> Doc", "D.cat"),
    "D.vsep": ("[Doc] -> Doc", "D.vsep"),
    "D.indent": ("Int -> Doc -> Doc", "D.indent"),
    "D.hang": ("Int -> Doc -> Doc", "D.hang"),
    "D.align": ("Doc -> Doc", "D.align"),
    "<+>": ("Doc -> Doc -> Doc", "D.spaceAppend"),
    # Reporting.Render.Code and Reporting.Report
    "Code.toSnippet": ("Source -> Region -> Maybe Region -> (Doc, Doc) -> Doc", snippet),
    "Code.toPair": ("Source -> Region -> Region -> (Doc, Doc) -> (Doc, Doc, Doc) -> Doc", to_pair),
    "Code.whatIsNext": ("Source -> Word16 -> Word16 -> Next", "Code.whatIsNext"),
    "Code.nextLineStartsWithKeyword": ("String -> Source -> Word16 -> Maybe Position", "Code.nextLineStartsWithKeyword"),
    "Code.nextLineStartsWithCloseCurly": ("Source -> Word16 -> Maybe Position", "Code.nextLineStartsWithCloseCurly"),
    "Report.Report": ("String -> Region -> [String] -> Doc -> Report", report),
    "A.Region": ("Position -> Position -> Region", region),
    "A.Position": ("Word16 -> Word16 -> Position", position),
    "Suggest.sort": ("String -> (a -> String) -> [a] -> [a]", "Suggest.sort"),
    # names
    "Name.toChars": ("String -> String", identity),
    "ModuleName.toChars": ("String -> String", identity),
    # the Prelude's
    "map": ("(a -> b) -> [a] -> [b]", lambda g, a: a[1].out if is_identity(a[0].node) else by_string("String.map", "Array.map")(g, a)),
    "length": ("[a] -> Int", by_string("String.count", "Array.length", at=0)),
    "null": ("[a] -> Bool", by_string("String.isEmpty", "Array.isEmpty", at=0)),
    "take": ("Int -> [a] -> [a]", by_string("String.takeFirst", "Array.takeFirst")),
    "fromIntegral": ("Word16 -> Word16", identity),
    "not": ("Bool -> Bool", "not"),
    "show": ("a -> String", show_emit),
    "maybe": ("b -> (a -> b) -> Maybe a -> b", maybe_emit),
    "fst": ("(a, b) -> a", lambda g, a: field_of(a[0], 0)),
    "snd": ("(a, b) -> b", lambda g, a: field_of(a[0], 1)),
    "id": ("a -> a", identity),
    "replicate": ("Int -> Char -> String", "Help.replicate"),
    "showHex": ("Int -> String -> String", "Help.showHex"),
    "Char.toUpper": ("Char -> Char", "Help.toUpper"),
    "Char.toLower": ("Char -> Char", "Help.toLower"),
    "GN.typeName": ("GN.Suffix -> String", "Help.typeName"),
    "otherwise": ("Bool", "True"),
    "elem": ("a -> [a] -> Bool", elem_emit),
    "Index.toMachine": ("Int -> Int", identity),
    "List.intercalate": ("String -> [String] -> String", "String.join"),
    "Set.toList": ("Set a -> [a]", identity),
    "Set.foldr": ("(a -> b -> b) -> b -> Set a -> b", "Array.foldr"),
    "foldr": ("(a -> b -> b) -> b -> [a] -> b", by_string("String.foldr", "Array.foldr", at=2)),
    "Map.foldrWithKey": ("(k -> v -> b -> b) -> b -> Map k v -> b", lambda g, a: apply(flat("Array.foldr"), [
        Out([f"\\e acc -> {a[0].out.arg().lines[0]} e.key e.value acc"], False, True) if a[0].out.one() else fail(a[0].node[1], "foldrWithKey"),
        a[1].out, a[2].out])),
    "Map.lookup": ("k -> Map k v -> Maybe v", "Help.lookup"),
    "List.sort": ("[a] -> [a]", "Array.sort"),
    "words": ("String -> [String]", "Help.words"),
    "all": ("(a -> Bool) -> [a] -> Bool", by_string("String.all", "Array.all")),
    "any": ("(a -> Bool) -> [a] -> Bool", by_string("String.any", "Array.any")),
    "filter": ("(a -> Bool) -> [a] -> [a]", by_string("String.filter", "Array.keepIf")),
    "reverse": ("[a] -> [a]", by_string("String.reverse", "Array.reverse", at=0)),
    "drop": ("Int -> [a] -> [a]", by_string("String.dropFirst", "Array.dropFirst")),
    "init": ("[a] -> [a]", by_string("String.dropRight 1", "Array.dropLast 1", at=0)),
    "last": ("[a] -> a", "Help.last"),
    "min": ("Int -> Int -> Int", "min"),
    "max": ("Int -> Int -> Int", "max"),
    "mempty": ("Doc", "D.empty"),
    "++": ("[a] -> [a] -> [a]", lambda g, a: binop(a[0].out, "++", a[1].out)),
    ":": ("a -> [a] -> [a]", cons_emit),
    "<>": ("a -> a -> a", append_emit),
    ".": ("(b -> c) -> (a -> b) -> a -> c", compose),
}


for _color in ("dullyellow", "cyan", "green", "blue", "red", "yellow", "magenta", "dullred", "dullcyan", "black",
               "underline", "dullwhite"):
    LIBRARY["D." + _color] = ("Doc -> Doc", "D." + _color)


# FAMILIES
#
# Each family: the Haskell module and where its reports start, the
# functions to write, the error types (from the Haskell's `data`, with
# the Geng constructors' field names from the front's module of them), and
# what else it needs.

class Ctor:
    def __init__(self, haskell, geng, type_, fields, names):
        # fields: the Haskell's types, as a function of a variable map;
        # names: the Geng record's field names, or [""] for one unnamed
        # field, or [] for none
        self.haskell, self.geng, self.type, self.fields, self.names = haskell, geng, type_, fields, names


def geng_ctors(path):
    """Each constructor of each custom type a Geng module declares: its
    record's field names in order, [""] for one field not a record, []
    for none."""
    src = path.read_text()
    out = {}
    for m in re.finditer(r"^type (\w+)[^\n=]*\n((?:    [=|][^\n]*\n(?:        [^\n]*\n)*)+)", src, re.M):
        for alt in re.split(r"\n    \| ", "\n" + m.group(2).strip()[1:].strip()):
            alt = alt.strip()
            if not alt:
                continue
            name = re.match(r"\w+", alt).group()
            rest = alt[len(name):].strip()
            if rest.startswith("{"):
                depth, fields, cur = 0, [], ""
                for c in rest[1:]:
                    if c in "{(":
                        depth += 1
                    if c in "})":
                        depth -= 1
                        if depth < 0:
                            break
                    if c == "," and depth == 0:
                        fields.append(cur)
                        cur = ""
                    else:
                        cur += c
                fields.append(cur)
                out[name] = (m.group(1), [f.split(":")[0].strip() for f in fields],
                             [f.split(":", 1)[1].strip() for f in fields])
            elif rest:
                out[name] = (m.group(1), [""], [rest])
            else:
                out[name] = (m.group(1), [], [])
    return out


def geng_records(text):
    """The field names of each record a Geng type writes, in the order
    their braces open."""
    out = []
    for i, c in enumerate(text):
        if c != "{":
            continue
        depth, names, cur = 0, [], ""
        for d in text[i + 1:]:
            if d in "{(":
                depth += 1
            elif d in "})":
                if depth == 0:
                    break
                depth -= 1
            if d == "," and depth == 0:
                names.append(cur)
                cur = ""
            else:
                cur += d
        names.append(cur)
        out.append([n.split(":")[0].strip() for n in names])
    return out


def recify(t, records, where):
    """The Haskell's field type with each of its tuples the record the
    Geng's declaration has for it; a map's entries are a record too."""
    queue = list(records)

    def walk(t):
        t = prune(t)
        if not isinstance(t, T):
            return
        if re.fullmatch(r"\(\d+\)", t.name):
            if not queue:
                fail(where, "a tuple that the Geng has as other than a record")
            names = queue.pop(0)
            if len(names) != len(t.args):
                fail(where, f"a tuple of {len(t.args)} that the Geng has as a record of {names}")
            t.name = "rec:" + ",".join(names)
        elif t.name in RECORD_TYPES:
            # a record the family declares, which the Geng writes out
            if not queue:
                fail(where, f"a {t.name} that the Geng has as other than a record")
            queue.pop(0)
        elif t.name == "Map" and not MAP_AS_DICT[0]:
            if not queue or queue[0] != ["key", "value"]:
                fail(where, "a map that the Geng has as other than its entries")
            queue.pop(0)
        for a in t.args:
            walk(a)

    walk(t)
    if queue:
        fail(where, f"records {queue} in the Geng that the Haskell does not have")
    return t


class Family:
    def __init__(self, name, source, start, roots, module, doc, imports, error_sources, geng_errors, prefix,
                 help_text, root_doc, own_field_names=None, library=None, aliases=None, renames=None,
                 records=None, foreign=None, ctor_renames=None, geng_aliases=None, map_as_dict=False,
                 types=None, segments=None, leave_out=(), own_fields=None, ctors=None, expose_types=False):
        self.name, self.source, self.start, self.roots, self.module = name, source, start, roots, module
        self.doc, self.imports, self.error_sources, self.geng_errors = doc, imports, error_sources, geng_errors
        self.prefix, self.help_text, self.root_doc = prefix, help_text, root_doc
        self.own_field_names = own_field_names or {}
        self.library = library or {}
        self.aliases = aliases or {}
        self.renames = renames or {}
        # Haskell record types among the errors': (name, field types as
        # Haskell, Geng field names)
        self.records = records or []
        # other modules' constructors: (Haskell module, data name, Haskell
        # qualifier, Geng module of the type, Geng qualifier, type name)
        self.foreign = foreign or []
        # the errors' constructors the Geng names otherwise
        self.ctor_renames = ctor_renames or {}
        # type aliases the Geng's constructors' fields name, as written
        self.geng_aliases = geng_aliases or {}
        self.map_as_dict = map_as_dict
        # more Haskell type names, and their Geng
        self.types = types or {}
        # the parts of the module read, each from a marker to another, where
        # not all of it after `start`
        self.segments = segments
        # constructors nothing makes, whose alternatives are left out
        self.leave_out = set(leave_out)
        # the reports' module's own constructors: their fields' names, and
        # their types as Haskell where a tuple's fields are to be named
        self.own_fields = own_fields or {}
        # other modules' constructors whose Geng has another shape: the
        # Geng, the type, the fields' types and their names
        self.extra_ctors = ctors or {}
        # whether the module's own types are its callers' to make
        self.expose_types = expose_types


def haskell_data(path, start=None, end=None, only=None):
    """The `data` declarations of a Haskell module, between two markers:
    each read alone, so that nothing else of the module need be read, or
    the one named `only`."""
    src = path.read_text()
    a = src.index(start) if start else 0
    b = src.index(end) if end else len(src)
    FILE[0] = path.name
    out = []
    for m in re.finditer(r"^data [^\n]*\n(?:(?:[ \t]+[^\n]*|)\n)*", src[a:b], re.M):
        text = m.group().rstrip()
        if only and not re.match(rf"data {only}\b", text):
            continue
        line0 = src[: a + m.start()].count("\n") + 1
        decls = Parser(lex(text, line0)).decls()
        out += [d for d in decls if d[0] == "data"]
    return out


SYNTAX_HELP = '''

-- WHAT THE HASKELL'S PRELUDE GAVE


{-| `showHex`, in lower case, as `Numeric` writes it, then `s`. -}
showHex : Int -> String -> String
showHex n s =
    let
        digit d =
            String.fromChar (String.toArray "0123456789abcdef" |> Array.get d |> Maybe.withDefault '0')

        go m acc =
            if m < 16 then
                digit m ++ acc

            else
                go (m // 16) (digit (modBy 16 m) ++ acc)
    in
    go n "" ++ s


{-| `replicate n c`, a string. -}
replicate : Int -> Char -> String
replicate n c =
    String.repeat n (String.fromChar c)


{-| GHC's `toUpper`: the simple uppercase mapping, which is `String.toUpper`
of the character where that gives one character. -}
toUpper : Char -> Char
toUpper c =
    when String.popFirst (String.toUpper (String.fromChar c)) is
        Just { first, rest } ->
            if String.isEmpty rest then
                first

            else
                c

        Nothing ->
            c


{-| GHC's `toLower`, as `Suggest.toLower` makes it. -}
toLower : Char -> Char
toLower c =
    when String.popFirst (Suggest.toLower (String.fromChar c)) is
        Just { first } ->
            first

        Nothing ->
            c


{-| `Gren.Number.typeName`. -}
typeName : E.Suffix -> String
typeName suffix =
    when suffix is
        E.I64 ->
            "Int64"

        E.U32 ->
            "UInt32"

        E.U64 ->
            "UInt64"

        E.F32 ->
            "Float32"

        E.I8 ->
            "Int8"

        E.U8 ->
            "UInt8"

        E.I16 ->
            "Int16"

        E.U16 ->
            "UInt16"
'''

CANONICALIZE_HELP = '''

-- WHAT THE HASKELL'S LIBRARIES GAVE


{-| `Core.Pretty.typeToBuilder` of the type, `asWritten`: `Task.Internal`'s
types written as `Task`'s, since that is the module a program imports.
`asWritten` rebuilds every record with `Core.TRecord`, which names no alias,
so no record is written with the alias it was written as. -}
coreType : Extern.Type -> D.Doc
coreType tipe =
    D.text (corePretty tipe)


corePretty : Extern.Type -> String
corePretty tipe =
    when tipe is
        Extern.TVar name ->
            name

        Extern.TCon c ->
            if Array.isEmpty c.args then
                coreQual c.home c.name

            else
                coreQual c.home c.name ++ String.join "" (Array.map (\\a -> " " ++ coreAtomic a) c.args)

        Extern.TFun f ->
            "(" ++ String.join ", " (Array.map corePretty f.args) ++ " -> " ++ corePretty f.result ++ ")"

        Extern.TRecord r ->
            "{ "
                ++ Maybe.withDefault "" (Maybe.map (\\row -> row ++ " | ") r.row)
                ++ String.join ", " (Array.map (\\f -> f.name ++ " : " ++ corePretty f.type_) r.fields)
                ++ " }"


coreAtomic : Extern.Type -> String
coreAtomic tipe =
    when tipe is
        Extern.TVar _ ->
            corePretty tipe

        Extern.TCon c ->
            if Array.isEmpty c.args then
                corePretty tipe

            else
                "(" ++ corePretty tipe ++ ")"

        Extern.TRecord _ ->
            corePretty tipe

        Extern.TFun _ ->
            "(" ++ corePretty tipe ++ ")"


coreQual : Can.ModuleName -> String -> String
coreQual home name =
    if home == { package = "core", module_ = "Task.Internal" } then
        "Task." ++ name

    else
        home.module_ ++ "." ++ name


{-| `OneOrMore.destruct`: the first and the rest, in order. -}
destruct : (a -> Array a -> b) -> OneOrMore a -> b
destruct f oneOrMore =
    when oneOrMore is
        One a ->
            f a []

        More m ->
            destruct (\\first rest -> f first (rest ++ toArray m.right)) m.left


toArray : OneOrMore a -> Array a
toArray oneOrMore =
    destruct Array.pushFirst oneOrMore


{-| `Map.lookup`, on a map as its entries in order. -}
lookup : Eq k => k -> Array { key : k, value : v } -> Maybe v
lookup k entries =
    Array.findFirst (\\e -> e.key == k) entries |> Maybe.map (\\found -> found.value.value)


{-| `words`: the runs of what `isSpace` is not. -}
words : String -> Array String
words s =
    String.words s


{-| `last` of an array the report knows is not empty. -}
last : Array String -> String
last items =
    Array.last items |> Maybe.withDefault ""
'''


TYPE_HELP = '''

-- WHAT IS PORTED BY HAND


{-| The classes as a reader writes them. The Haskell's `Super` is a list
of classes, in `Type.Class`'s order, and the solver's is their bits. -}
classNames : S.Classes -> String
classNames super =
    when Array.map (\\c -> "`" ++ (S.toDeclared c).name ++ "`") (S.classList super) is
        [] ->
            "no class"

        [ one ] ->
            one

        names ->
            String.join ", " (Array.dropLast 1 names) ++ " and " ++ (Array.last names |> Maybe.withDefault "")


{-| D146's case, when the variable's own classes are not enough. -}
alsoNeeds : S.Classes -> S.Classes -> String -> Array Doc
alsoNeeds want have var =
    if S.entailedBy have want then
        []

    else
        let
            constraint c =
                (S.toDeclared c).name ++ " " ++ var
        in
        [ RD.toSimpleHint
            ("At a type variable one class does not bring another with it, even where every"
                ++ " type in one is in the other. A definition that needs both writes both: `("
                ++ String.join ", " (Array.map constraint (S.classList (S.union have want)))
                ++ ") =>`."
            )
        ]


badFlexFlexSuper : S.Classes -> S.Classes -> Array Doc
badFlexFlexSuper s1 s2 =
    [ RD.toSimpleHint ("No type is in all of " ++ classNames (S.union s1 s2) ++ ".") ]


{-| Where two types differ only in a nominal alias, the first such place,
walking both at once. -}
nominalMismatch : E.Nominals -> S.ErrorType -> S.ErrorType -> Maybe E.NominalMismatch
nominalMismatch nominals actual expected =
    let
        a =
            nominal nominals actual

        e =
            nominal nominals expected
    in
    if a /= e && sameShape nominals (body actual) (body expected) then
        when e is
            Just alias ->
                Just { alias = alias, other = actual, wanted = True }

            Nothing ->
                when a is
                    Just alias ->
                        Just { alias = alias, other = expected, wanted = False }

                    Nothing ->
                        Nothing

    else
        when { x = plain nominals actual, y = plain nominals expected } is
            { x = S.ELambda l1, y = S.ELambda l2 } ->
                firstJust (Array.map2 (nominalMismatch nominals) ([ l1.arg, l1.result ] ++ l1.more) ([ l2.arg, l2.result ] ++ l2.more))

            { x = S.EType t1, y = S.EType t2 } ->
                if S.sameHome t1.home t2.home && t1.name == t2.name then
                    firstJust (Array.map2 (nominalMismatch nominals) t1.args t2.args)

                else
                    Nothing

            { x = S.ERecord r1, y = S.ERecord r2 } ->
                firstJust (intersectionWith (nominalMismatch nominals) r1.fields r2.fields)

            _ ->
                Nothing


isNominal : E.Nominals -> Can.ModuleName -> String -> Bool
isNominal nominals home name =
    Dict.member { first = home, second = name } nominals.invariants


nominal : E.Nominals -> S.ErrorType -> Maybe { first : Can.ModuleName, second : String }
nominal nominals t =
    when t is
        S.EAlias a ->
            if isNominal nominals a.home a.name then
                Just { first = a.home, second = a.name }

            else
                nominal nominals a.real

        _ ->
            Nothing


plain : E.Nominals -> S.ErrorType -> S.ErrorType
plain nominals t =
    when t is
        S.EAlias a ->
            if not (isNominal nominals a.home a.name) then
                plain nominals a.real

            else
                t

        _ ->
            t


body : S.ErrorType -> S.ErrorType
body t =
    when t is
        S.EAlias a ->
            body a.real

        _ ->
            t


{-| `Map.elems (Map.intersectionWith f m1 m2)`: in the order of the keys. -}
intersectionWith : (a -> b -> c) -> Dict String a -> Dict String b -> Array c
intersectionWith f m1 m2 =
    Dict.foldl
        (\\k x acc ->
            when Dict.get k m2 is
                Just y ->
                    Array.pushLast (f x y) acc

                Nothing ->
                    acc
        )
        []
        m1


firstJust : Array (Maybe a) -> Maybe a
firstJust found =
    Array.mapAndKeepJust identity found |> Array.first


{-| Two types alike field for field, a nominal alias in either only alike
the same alias. -}
sameShape : E.Nominals -> S.ErrorType -> S.ErrorType -> Bool
sameShape nominals a b =
    when { x = a, y = b } is
        { x = S.EAlias a1, y = S.EAlias a2 } ->
            if S.sameHome a1.home a2.home && a1.name == a2.name then
                True

            else if isNominal nominals a1.home a1.name || isNominal nominals a2.home a2.name then
                False

            else
                sameShape nominals a1.real a2.real

        { x = S.EAlias a1 } ->
            not (isNominal nominals a1.home a1.name) && sameShape nominals a1.real b

        { y = S.EAlias a2 } ->
            not (isNominal nominals a2.home a2.name) && sameShape nominals a a2.real

        { x = S.ERecord r1, y = S.ERecord r2 } ->
            Dict.keys r1.fields == Dict.keys r2.fields
                && Array.all identity (intersectionWith (sameShape nominals) r1.fields r2.fields)
                && sameExtension r1.ext r2.ext

        { x = S.EType t1, y = S.EType t2 } ->
            S.sameHome t1.home t2.home
                && t1.name == t2.name
                && Array.length t1.args == Array.length t2.args
                && Array.all identity (Array.map2 (sameShape nominals) t1.args t2.args)

        { x = S.ELambda l1, y = S.ELambda l2 } ->
            Array.length l1.more == Array.length l2.more
                && Array.all identity (Array.map2 (sameShape nominals) ([ l1.arg, l1.result ] ++ l1.more) ([ l2.arg, l2.result ] ++ l2.more))

        { x = S.EFlexVar x, y = S.EFlexVar y } ->
            x == y

        { x = S.ERigidVar x, y = S.ERigidVar y } ->
            x == y

        { x = S.EFlexSuper x, y = S.EFlexSuper y } ->
            x.name == y.name

        { x = S.ERigidSuper x, y = S.ERigidSuper y } ->
            x.name == y.name

        _ ->
            False


sameExtension : S.Extension -> S.Extension -> Bool
sameExtension e1 e2 =
    when { x = e1, y = e2 } is
        { x = S.Closed, y = S.Closed } ->
            True

        { x = S.FlexOpen x, y = S.FlexOpen y } ->
            x == y

        { x = S.RigidOpen x, y = S.RigidOpen y } ->
            x == y

        _ ->
            False


-- WHAT THE HASKELL'S LIBRARIES GAVE


{-| `Map.toList`. -}
toList : Dict k v -> Array { first : k, second : v }
toList d =
    Dict.foldr (\\k v acc -> Array.pushFirst { first = k, second = v } acc) [] d


{-| `Map.lookupMin`. -}
lookupMin : Dict k v -> Maybe { first : k, second : v }
lookupMin d =
    Dict.first d |> Maybe.map (\\e -> { first = e.key, second = e.value })


{-| `Map.findWithDefault`. -}
findWithDefault : Ord k => v -> k -> Dict k v -> v
findWithDefault default k d =
    Dict.get k d |> Maybe.withDefault default


{-| `List.stripPrefix` of strings. -}
stripPrefix : String -> String -> Maybe String
stripPrefix prefix s =
    if String.startsWith prefix s then
        Just (String.dropFirst (String.count prefix) s)

    else
        Nothing


toUpper : Char -> Char
toUpper c =
    when String.popFirst (String.toUpper (String.fromChar c)) is
        Just { first, rest } ->
            if String.isEmpty rest then
                first

            else
                c

        Nothing ->
            c


{-| GHC's `toLower`, as `Suggest.toLower` makes it. -}
toLower : Char -> Char
toLower c =
    when String.popFirst (Suggest.toLower (String.fromChar c)) is
        Just { first } ->
            first

        Nothing ->
            c


{-| `Index.toHuman`: the solver's indexes count from 0. -}
toHuman : Int -> Int
toHuman i =
    i + 1
'''


# The numeric types' names, `Data/Name.hs`'s.
NUMBER_NAMES = {
    "Name.int": ("Name.Name", '"Int"'),
    "Name.float": ("Name.Name", '"Float"'),
    "Name.int64": ("Name.Name", '"Int64"'),
    "Name.uint32": ("Name.Name", '"UInt32"'),
    "Name.uint64": ("Name.Name", '"UInt64"'),
    "Name.bigInt": ("Name.Name", '"BigInt"'),
    "Name.float32": ("Name.Name", '"Float32"'),
    "Name.int8": ("Name.Name", '"Int8"'),
    "Name.uint8": ("Name.Name", '"UInt8"'),
    "Name.int16": ("Name.Name", '"Int16"'),
    "Name.uint16": ("Name.Name", '"UInt16"'),
}

PATTERN_HELP = '''

-- WHAT IS PORTED BY HAND


{-| `Map.toList`. -}
toList : Dict k v -> Array { first : k, second : v }
toList d =
    Dict.foldr (\\k v acc -> Array.pushFirst { first = k, second = v } acc) [] d
'''


FAMILIES = {
    "syntax": Family(
        name="syntax",
        source=HS / "Reporting/Error/Syntax.hs",
        start="-- TO REPORT",
        roots=["toReport", "toSpaceReport"],
        module="Geng.Front.Report.Syntax",
        doc="""The reports of the parser's errors, `Reporting/Error/Syntax.hs`'s
`toReport` and everything under it (geng-lang `m4-self-host.md` §SH59).
Generated from the Haskell by `scripts/front-reports.py syntax`, and not
edited by hand.""",
        imports=["Geng.Front.Canonical exposing (Located)", "Geng.Front.Doc as D exposing (Doc)",
                 "Geng.Front.Parser.Error as E", "Geng.Front.Report exposing (Region, Report)",
                 "Geng.Front.Report.Code as Code", "Geng.Front.Report.Doc as RD",
                 "Geng.Front.Report.Suggest as Suggest"],
        error_sources=[(HS / "Reporting/Error/Syntax.hs", "-- ALL SYNTAX ERRORS", "-- TO REPORT"),
                       (HS / "Parse/Symbol.hs", None, None), (HS / "Gren/Number.hs", None, None)],
        geng_errors=FRONT / "Parser/Error.geng",
        prefix="E.",
        help_text=SYNTAX_HELP,
        root_doc="The report of a syntax error.",
        aliases={"A.Located": None},
        renames={"Array": "EArray", "String": "EString", "Char": "EChar"},
        own_field_names={"Node": "node", "Context": "context", "Row": "row", "Col": "col", "Name.Name": "name"},
    ),
    "canonicalize": Family(
        name="canonicalize",
        source=HS / "Reporting/Error/Canonicalize.hs",
        start="-- KIND",
        roots=["toReport"],
        module="Geng.Front.Report.Canonicalize",
        doc="""The reports of canonicalize's errors, `Reporting/Error/Canonicalize.hs`'s
`toReport` and everything under it (geng-lang `m4-self-host.md` §SH60).
Generated from the Haskell by `scripts/front-reports.py canonicalize`, and
not edited by hand.""",
        imports=["Geng.Front.Canonical as Can", "Geng.Front.Canonicalize.Error as E",
                 "Geng.Front.Canonicalize.Extern as Extern", "Geng.Front.Doc as D exposing (Doc)",
                 "Geng.Front.Report exposing (Region, Report)", "Geng.Front.Report.Code as Code",
                 "Geng.Front.Report.Doc as RD", "Geng.Front.Report.Suggest as Suggest",
                 "Geng.Front.Report.Type as RT", "Geng.Front.Result exposing (OneOrMore(..))",
                 "Geng.Front.Src as Src"],
        error_sources=[(HS / "Reporting/Error/Canonicalize.hs", "-- CANONICALIZATION ERRORS", "-- TO REPORT")],
        geng_errors=FRONT / "Canonicalize/Error.geng",
        prefix="E.",
        help_text=CANONICALIZE_HELP,
        root_doc="The report of a canonicalize error.",
        records=[("PossibleNames", ["Set.Set Name.Name", "Map.Map Name.Name (Set.Set Name.Name)"], ["locals", "quals"])],
        foreign=[(HS / "Core/Extern.hs", "Problem", "Extern.", FRONT / "Canonicalize/Extern.geng", "Extern.",
                  "ExternProblem")],
        library={
            "coreType": ("CoreType -> Doc", "Help.coreType"),
            "OneOrMore.destruct": ("(a -> [a] -> b) -> OneOrMore a -> b", "Help.destruct"),
            "RT.srcToDoc": ("RTContext -> SrcType -> Doc", "RT.srcToDoc"),
            "RT.canToDoc": ("Localizer -> RTContext -> CanType -> Doc", "RT.canToDoc"),
            "L.empty": ("Localizer", "RT.emptyLocalizer"),
            "RT.None": ("RTContext", "RT.None"),
            "RT.App": ("RTContext", "RT.App"),
            "RT.Func": ("RTContext", "RT.Func"),
        },
    ),
    "type": Family(
        name="type",
        source=HS / "Reporting/Error/Type.hs",
        start="-- HELPERS",
        roots=["toReport"],
        module="Geng.Front.Report.Solve",
        doc="""The reports of the solver's errors, `Reporting/Error/Type.hs`'s
`toReport` and everything under it (geng-lang `m4-self-host.md` §SH61).
Generated from the Haskell by `scripts/front-reports.py type`, and not
edited by hand, but for what its end says is ported by hand.""",
        imports=["Dict exposing (Dict)", "Geng.Front.Canonical as Can", "Geng.Front.Doc as D exposing (Doc)",
                 "Geng.Front.Report exposing (Region, Report)", "Geng.Front.Report.Code as Code",
                 "Geng.Front.Report.Doc as RD", "Geng.Front.Report.Suggest as Suggest",
                 "Geng.Front.Report.Type as RT", "Geng.Front.Report.TypeDiff as TD",
                 "Geng.Front.Report.TypeError as E", "Geng.Solve.Type as S"],
        error_sources=[(HS / "Reporting/Error/Type.hs", "-- ERRORS", "-- HELPERS")],
        geng_errors=[(FRONT / "Report/TypeError.geng", "E."), (SOLVE / "Type.geng", "S.")],
        prefix="E.",
        help_text=TYPE_HELP,
        root_doc="The report of a type error.",
        map_as_dict=True,
        ctor_renames={"Array": "CatArray", "Number": "CatNumber", "Float": "CatFloat", "String": "CatString",
                      "Char": "CatChar", "If": "CatIf", "Case": "CatCase", "Lambda": "CatLambda",
                      "Record": "CatRecord", "Annotation": "AnnotationContext"},
        geng_aliases={"Array ErrorArg": "Array { name : String, tipe : ErrorType }"},
        types={"T.Type": ("ErrorType", "S.ErrorType"), "Type": ("ErrorType", "S.ErrorType"),
               "T.Super": ("Super", "S.Classes"), "Super": ("Super", "S.Classes"),
               "T.Extension": ("Extension", "S.Extension"), "Extension": ("Extension", "S.Extension"),
               "T.Problem": ("Problem", "TD.Problem"), "Problem": ("Problem", "TD.Problem"),
               "T.Direction": ("Direction", "TD.Direction"), "Direction": ("Direction", "TD.Direction"),
               "Class.Class": ("Class", "S.Classes"), "Can.Type": ("SolvedType", "S.CanType"),
               "Can.FieldUpdate": ("FieldUpdate", "{ region : Region }"),
               "Nominals": ("Nominals", "E.Nominals"), "NominalMismatch": ("NominalMismatch", "E.NominalMismatch")},
        records=[("Can.FieldUpdate", ["A.Region", "()"], ["region", "expr"]),
                 ("Nominals", ["Map.Map (ModuleName.Canonical, Name.Name) (Maybe String)", "Map.Map Name.Name ()"],
                  ["invariants", "own"]),
                 ("NominalMismatch", ["(ModuleName.Canonical, Name.Name)", "T.Type", "Bool"],
                  ["alias", "other", "wanted"])],
        foreign=[(HS / "Type/Error.hs", "Type", "T.", SOLVE / "Type.geng", "S.", "ErrorType", "E"),
                 (HS / "Type/Error.hs", "Extension", "T.", SOLVE / "Type.geng", "S.", "Extension"),
                 (HS / "Type/Error.hs", "Problem", "T.", FRONT / "Report/TypeDiff.geng", "TD.", "Problem"),
                 (HS / "Type/Error.hs", "Direction", "T.", FRONT / "Report/TypeDiff.geng", "TD.", "Direction"),
                 (None, "Super", "T.", None, None, "Super")],
        library={
            "Report.withHint": ("Report -> Doc -> Report", "Geng.Front.Report.withHint"),
            "RT.canToDoc": ("Localizer -> RTContext -> Can.Type -> Doc", "RT.solvedToDoc"),
            "T.toDoc": ("Localizer -> RTContext -> T.Type -> Doc", "TD.toDoc"),
            "T.toComparison": ("Localizer -> T.Type -> T.Type -> (Doc, Doc, [T.Problem])", "TD.toComparison"),
            "T.iteratedDealias": ("T.Type -> T.Type", "S.iteratedDealiasError"),
            "T.isString": ("ModuleName.Canonical -> Name.Name -> Bool", "TD.isString"),
            "T.isInt": ("ModuleName.Canonical -> Name.Name -> Bool", "TD.isInt"),
            "T.isFloat": ("ModuleName.Canonical -> Name.Name -> Bool", "TD.isFloat"),
            "T.isArray": ("ModuleName.Canonical -> Name.Name -> Bool", "TD.isArray"),
            "classNames": ("T.Super -> String", "Help.classNames"),
            "alsoNeeds": ("T.Super -> T.Super -> Name.Name -> [Doc]", "Help.alsoNeeds"),
            "badFlexFlexSuper": ("T.Super -> T.Super -> [Doc]", "Help.badFlexFlexSuper"),
            "nominalMismatch": ("Nominals -> T.Type -> T.Type -> Maybe NominalMismatch", "Help.nominalMismatch"),
            "_nominalInvariants": ("Nominals -> Map.Map (ModuleName.Canonical, Name.Name) (Maybe String)", ".invariants"),
            "_nominalOwn": ("Nominals -> Map.Map Name.Name ()", ".own"),
            "Map.member": ("k -> Map.Map k v -> Bool", "Dict.member"),
            "Map.keys": ("Map.Map k v -> [k]", "Dict.keys"),
            "Map.elems": ("Map.Map k v -> [v]", "Dict.values"),
            "Map.toList": ("Map.Map k v -> [(k, v)]", "Help.toList"),
            "Map.difference": ("Map.Map k a -> Map.Map k b -> Map.Map k a", "Dict.diff"),
            "Map.lookupMin": ("Map.Map k v -> Maybe (k, v)", "Help.lookupMin"),
            "Map.findWithDefault": ("v -> k -> Map.Map k v -> v", "Help.findWithDefault"),
            "Maybe.mapMaybe": ("(a -> Maybe b) -> [a] -> [b]", "Array.mapAndKeepJust"),
            "List.stripPrefix": ("String -> String -> Maybe String", "Help.stripPrefix"),
            "Index.toHuman": ("Int -> Int", "Help.toHuman"),
            "Index.first": ("Int", "0"),
            "ModuleName.basics": ("ModuleName.Canonical", "S.basics"),
            **NUMBER_NAMES,
            "RT.vrecord": ("[R'name'type_ Doc Doc] -> Maybe Doc -> Doc", "RT.vrecord"),
            "RT.vrecordSnippet": ("R'name'type_ Doc Doc -> [R'name'type_ Doc Doc] -> Doc", "RT.vrecordSnippet"),
            "RT.None": ("RTContext", "RT.None"),
            "RT.App": ("RTContext", "RT.App"),
            "RT.Func": ("RTContext", "RT.Func"),
        },
    ),
}


# The checks after canonicalize: each a short module of its own, whose
# error the front has in the module that finds it.

def solved_types():
    """The Haskell's `Can.Type`, which the front has as the solver's."""
    return {"Can.Type": ("SolvedType", "S.CanType")}


def check_family(name, title, source, imports, **more):
    module = "Geng.Front.Report." + title
    return Family(
        name=name,
        source=HS / "Reporting/Error" / source,
        roots=["toReport"],
        module=module,
        doc=f"""The reports of {more.pop("what")},
`Reporting/Error/{source}`'s `toReport` and everything under it (geng-lang `m4-self-host.md` §SH62).
Generated from the Haskell by `scripts/front-reports.py {name}`, and not
edited by hand.""",
        imports=sorted(imports + ["Geng.Front.Report exposing (Report)", "Geng.Front.Report.Code as Code",
                                  "Geng.Front.Report.Doc as RD"]),
        prefix="E.",
        help_text=more.pop("help_text", ""),
        root_doc=more.pop("root_doc"),
        map_as_dict=True,
        **more)


FAMILIES["instance"] = check_family(
    "instance", "Instance", "Instance.hs",
    ["Geng.Front.Canonical as Can", "Geng.Front.Doc as D exposing (Doc)", "Geng.Front.Report.Type as RT",
     "Geng.Front.Resolve as E", "Geng.Solve.Type as S"],
    what="the constraints no instance discharges",
    root_doc="The report of a constraint without an instance.",
    start="-- TO REPORT",
    error_sources=[(HS / "Reporting/Error/Instance.hs", "-- ERROR", "-- TO REPORT")],
    geng_errors=FRONT / "Resolve.geng",
    geng_aliases={"Can.Class": "{ home : Can.ModuleName, name : String }",
                  "Array Because": "Array { class : { home : Can.ModuleName, name : String }, tipe : CanType }",
                  "Array CanArg": "Array { name : String, tipe : CanType }"},
    # with the names `Can.Type`'s own declaration has
    types={**solved_types(), "Type": ("SolvedType", "S.CanType"), "FieldType": ("SolvedField", "S.CanField"),
           "AliasType": ("SolvedAlias", "S.AliasType"), "Can.Class": ("Class", "Can.Class")},
    records=[("Can.Class", ["ModuleName.Canonical", "Name.Name"], ["home", "name"])],
    foreign=[(HS / "AST/Canonical.hs", "Type", "Can.", SOLVE / "Type.geng", "S.", "SolvedType")],
    library={
        "Type.iteratedDealias": ("Can.Type -> Can.Type", "S.iteratedDealiasCan"),
        "RT.canToDoc": ("Localizer -> RTContext -> Can.Type -> Doc", "RT.solvedToDoc"),
        "RT.None": ("RTContext", "RT.None"),
        "RT.App": ("RTContext", "RT.App"),
    },
)
FAMILIES["pattern"] = check_family(
    "pattern", "Pattern", "Pattern.hs",
    ["Dict exposing (Dict)", "Geng.Front.Doc as D exposing (Doc)", "Geng.Front.Nitpick.PatternMatches as P"],
    what="the patterns that leave a value out or that no value reaches",
    root_doc="The report of a pattern that is redundant or incomplete.",
    start="-- TO REPORT",
    error_sources=[],
    geng_errors=[],
    types={"P.Error": ("PError", "P.Error"), "P.Pattern": ("PPattern", "P.Pattern"), "Pattern": ("PPattern", "P.Pattern"),
           "P.Context": ("PContext", "P.Context"), "Context": ("PContext", "P.Context"),
           "Literal": ("PLiteral", "P.Literal"), "Can.Union": ("Union", "Can.Union")},
    foreign=[(HS / "Nitpick/PatternMatches.hs", d, "P.", FRONT / "Nitpick/PatternMatches.geng", "P.", "P" + d)
             for d in ("Error", "Context", "Pattern", "Literal")],
    library={
        "ES.toChars": ("String -> String", identity),
        "Map.size": ("Map.Map k v -> Int", "Dict.count"),
        "Map.toList": ("Map.Map k v -> [(k, v)]", "Help.toList"),
        "List.intersperse": ("a -> [a] -> [a]", "Array.intersperse"),
    },
    help_text=PATTERN_HELP,
)
FAMILIES["literal"] = check_family(
    "literal", "Literal", "Literal.hs",
    ["Geng.Front.Nitpick as E"],
    what="the numbers that do not fit the type they have",
    root_doc="The report of a number outside its type's range, or of a number pattern at a type it cannot match.",
    start="toReport ::",
    error_sources=[(HS / "Reporting/Error/Literal.hs", "data Error", "regionOf ::")],
    geng_errors=FRONT / "Nitpick.geng",
    library=NUMBER_NAMES,
)
FAMILIES["main"] = check_family(
    "main", "Main", "Main.hs",
    ["Geng.Front.Doc as D exposing (Doc)", "Geng.Front.Nitpick.Main as E", "Geng.Front.Report.Type as RT"],
    what="a `main` its platform cannot run",
    root_doc="The report of a `main` its platform cannot run.",
    start="-- TO REPORT",
    error_sources=[(HS / "Reporting/Error/Main.hs", "-- ERROR", "-- TO REPORT")],
    geng_errors=FRONT / "Nitpick/Main.geng",
    types=solved_types(),
    library={
        "RT.canToDoc": ("Localizer -> RTContext -> Can.Type -> Doc", "RT.solvedToDoc"),
        "RT.None": ("RTContext", "RT.None"),
    },
)
FAMILIES["docs"] = Family(
    name="docs",
    source=HS / "Reporting/Error/Docs.hs",
    start="-- TO REPORTS",
    roots=["toReports"],
    module="Geng.Front.Report.Docs",
    doc="""The reports of a gap in a package's documentation,
`Reporting/Error/Docs.hs`'s `toReports` and everything under it (geng-lang
`m4-self-host.md` §SH70). Generated from the Haskell by
`scripts/front-reports.py docs`, and not edited by hand.""",
    imports=["Geng.Front.Doc as D exposing (Doc)", "Geng.Front.Docs as E", "Geng.Front.Parser.Error as PE",
             "Geng.Front.Report exposing (Region, Report)", "Geng.Front.Report.Code as Code",
             "Geng.Front.Report.Doc as RD", "Geng.Front.Report.Syntax as Syntax"],
    error_sources=[(HS / "Reporting/Error/Docs.hs", "data Error", "-- TO REPORTS")],
    geng_errors=FRONT / "Docs.geng",
    prefix="E.",
    help_text="",
    root_doc="The reports of what refuses a module's documentation.",
    map_as_dict=True,
    types={"E.Space": ("Space_", "PE.Space"), "BadOperator": ("BadOperator", "PE.BadOperator")},
    library={"D.empty": ("Doc", "D.empty"), "NE.singleton": ("a -> [a]", lambda gen, args: list_out([args[0].out])),
             "fmap": ("(a -> b) -> [a] -> [b]", "Array.map"),
             "E.toSpaceReport": ("Code.Source -> E.Space -> Row -> Col -> Report", "Syntax.toSpaceReport")},
)
FAMILIES["capability"] = check_family(
    "capability", "Capability", "Capability.hs",
    ["Geng.Front.Nitpick as E"],
    what="the capabilities a dependency mints",
    root_doc="The report of a capability a dependency mints.",
    start="toReport ::",
    error_sources=[],
    geng_errors=[],
    types={"C.Error": ("CapabilityError", "E.CapabilityError"),
           "C.MintedByDependency": ("CapabilityError", "E.CapabilityError")},
    records=[("C.MintedByDependency", ["A.Region", "ModuleName.Canonical", "Name.Name", "Pkg.Name"],
              ["region", "home", "name", "package"])],
    library={"Pkg.toChars": ("Pkg.Name -> String", identity)},
)


def modules_of(name, i):
    """A call given a list's first and the rest at `i`, whose Geng takes
    the list."""
    def emit(gen, args):
        outs = [a.out for a in args]
        return apply(flat(name), outs[:i] + [apply(flat("Array.pushFirst"), outs[i:i + 2])] + outs[i + 2:])
    return emit


EXIT_HELP = '''

-- WHAT THE REPORTS CALL


{-| The modules that refuse a target, under their packages. Ported by
hand. -}
refusalDocs : Array Target.Refusal -> Array Doc
refusalDocs refusals =
    Array.sortWith
        (\\a b ->
            when compare a.home.package b.home.package is
                EQ ->
                    compare a.home.module_ b.home.module_

                order ->
                    order
        )
        refusals
        |> Array.foldl
            (\\r acc ->
                { package = r.home.package
                , docs =
                    (if acc.package == r.home.package then
                        acc.docs

                     else
                        Array.pushLast (D.text (packageName r.home.package)) acc.docs
                    )
                        |> Array.pushLast (D.indent 4 (refusalDoc r))
                }
            )
            { package = "", docs = [] }
        |> .docs


packageName : String -> String
packageName package =
    if package == "app" then
        "the application"

    else
        package


{-| `List.sort` of what a program's values are named with: no two have
one module and name. -}
byName : Array { r | home : String, name : String } -> Array { r | home : String, name : String }
byName values =
    Array.sortWith
        (\\a b ->
            when compare a.home b.home is
                EQ ->
                    compare a.name b.name

                order ->
                    order
        )
        values


last : Array String -> String
last items =
    Array.last items |> Maybe.withDefault ""


{-| `show` of a name. -}
quoted : String -> String
quoted name =
    "\\"" ++ name ++ "\\""
'''.replace("\\\\", "\\")


FAMILIES["exit"] = Family(
    name="exit",
    source=ROOT / "compiler/builder/src/Reporting/Exit.hs",
    start="",
    segments=[("-- DIFF\n", "-- OVERVIEW OF VERSIONING"), ("-- VALIDATE\n", "toBadReadmeReport ::"),
              ("-- DETAILS\n", "refusalDocs ::"), ("refusalDoc ::", "toGitErrorReport ::"),
              ("-- MAKE\n", "toModuleNameConventionTable ::"), ("-- GENERATE\n", "-- CORRUPT CACHE")],
    roots=["makeToReport", "docsToReport", "diffToReport", "bumpToReport", "validateToReport"],
    module="Geng.Front.Report.Exit",
    doc="""Why a build was refused, other than its modules' own errors, and the
report of it: `Reporting/Exit.hs`'s `Make` and `Docs`, those of the package
commands, and everything under them (geng-lang `m4-self-host.md` §SH63,
§SH71). Generated from the Haskell by
`scripts/front-reports.py exit`, and not edited by hand, but for what its
end says is ported by hand. The constructors nothing makes are left out.""",
    imports=["Geng.Core as Core", "Geng.Front.Doc as D exposing (Doc)", "Geng.Front.Report as Report",
             "Geng.Front.Report.Doc as RD", "Geng.Front.Semver as Semver", "Geng.Front.Target as Target"],
    error_sources=[],
    geng_errors=[],
    prefix="",
    help_text=EXIT_HELP,
    root_doc="The report of a build that was refused.",
    expose_types=True,
    leave_out=["MakeNoOutline", "MakeCannotOutputForPackage", "MakeCannotOutputMainForPackage", "DocsNoOutline",
               "BD_UnsignedBuild", "BP_PathUnknown", "BP_WithBadExtension", "BP_WithAmbiguousSrcDir",
               "BP_MainPathDuplicate", "BP_RootNameDuplicate", "BP_RootNameInvalid", "BP_CannotLoadDependencies",
               "GenerateCannotLoadArtifacts", "GenerateExternUnimplemented",
               "GenerateExternUnsimulated", "GenerateRefinementsUnchecked", "GenerateOwnershipUnchecked",
               "DiffNoOutline", "DiffApplication", "DiffUnpublished", "DiffUnknownPackage", "DiffUnknownVersion", "DiffDocsProblem",
               "BumpNoOutline", "BumpApplication", "BumpCannotFindDocs",
               "ValidateNoOutline", "ValidateNotInitialVersion", "ValidateNoSummary", "ValidateNoReadme", "ValidateShortReadme",
               "ValidateNoLicense", "ValidateCannotGetDocs", "ValidateMissingTag", "ValidateNoGit", "ValidateLocalChanges",
               # only of a binary run without the checkers
               "ValidateBadGenerate"],
    own_fields={
        "MakeNonMainFilesIntoJavaScript": (["first", "rest"], None),
        "MakeBeamManyMains": (["first", "second", "rest"], None),
        "MakeHostManyModules": (["first", "second", "rest"], None),
        "MakeBeamNothingToCall": (["first", "rest"], None),
        "DetailsBadDeps": (["cache", "problems"], None),
        "BD_BadBuild": (["package", "version", "why", "errors"], None),
        "BD_DebugUses": (["package", "version", "modules"], None),
        "TargetDrift": (["package", "declared", "derived", "bound", "refused"],
                        [None, None, None, None, "[R'target'refusals Target.Target [Target.Refusal]]"]),
        "TargetUndeclared": (["package", "runtime", "implied", "derived", "refused"],
                             [None, None, None, None, "[R'target'refusals Target.Target [Target.Refusal]]"]),
        "BuildBadModules": (["root", "first", "rest"], None),
        "BP_Cycle": (["first", "rest"], None),
        "BP_MissingExposed": (["missing"], ["Unexposed"]),
        "GenerateCannotOptimizeDebugValues": (["first", "rest"], None),
        "GenerateTargetRefused": (["target", "refusals"], None),
        "GenerateConstrainedRoots": (["values"], ["[R'home'name'classes ModuleName.Raw N.Name [N.Name]]"]),
        "GenerateExportsDoNotCross": (["values"], ["[R'home'name'why ModuleName.Raw N.Name [ExportProblem]]"]),
        "ExportConstrained": (["name", "classes"], None),
        "BumpUnexpectedVersion": (["stated", "possible"], None),
        "BumpDebugUses": (["first", "rest"], None),
        "BumpPublished": (["stated", "magnitude", "next", "latest"], None),
        "ValidateDebugUses": (["first", "rest"], None),
        "ValidateInvalidBump": (["stated", "latest"], None),
        "ValidateBadBump": (["old", "new", "magnitude", "realNew", "realMagnitude"], None),
        "ExportRefined": (["answer", "name", "predicate"], None),
    },
    types={"Error.Module": ("ErrorModule", "Report.Module"), "Help.Report": ("ExitReport", "Report.Exit"),
           "ExitReport": ("ExitReport", "Report.Exit"), "Target.Target": ("Target", "Target.Target"),
           "Target.Refusal": ("Refusal", "Target.Refusal"),
           "Core.ExternLanguage": ("ExternLanguage", "Core.ExternLanguage"),
           "M.Magnitude": ("Magnitude", "Semver.Magnitude"),
           "Unexposed": ("Unexposed", "{ missing : { name : String, problem : ExposedProblem }, rest : Array { name : String, problem : ExposedProblem } }")},
    records=[("Target.Refusal", ["ModuleName.Canonical", "[R'name'languages N.Name [Core.ExternLanguage]]"], ["home", "externs"])],
    foreign=[(HS / "Core/AST.hs", "ExternLanguage", "Core.", ROOT / "internal/core-wire/src/Geng/Core.geng", "Core.", "ExternLanguage")],
    ctors={
        "NE.List": (None, "Unexposed", ["R'name'problem ModuleName.Raw ExposedProblem", "[R'name'problem ModuleName.Raw ExposedProblem]"],
                    ["missing", "rest"]),
    },
    library={
        "Help.report": ("String -> Maybe String -> String -> [Doc] -> ExitReport", "Report.titled"),
        "Help.docReport": ("String -> Maybe String -> Doc -> [Doc] -> ExitReport", "Report.titledDoc"),
        "Help.compilerReport": ("String -> ErrorModule -> [ErrorModule] -> ExitReport", modules_of("Report.compileErrors", 1)),
        "Help.dependencyReport": ("String -> ErrorModule -> [ErrorModule] -> ExitReport -> ExitReport", modules_of("Report.dependencyErrors", 1)),
        "refusalDocs": ("[Refusal] -> [Doc]", "Help.refusalDocs"),
        "D.makeLink": ("String -> String", "RD.makeLink"),
        "Pkg.toChars": ("String -> String", identity),
        "V.toChars": ("String -> String", identity),
        "D.fromVersion": ("String -> Doc", "D.text"),
        "M.toChars": ("Magnitude -> String", "Semver.magnitudeToString"),
        "N.toChars": ("String -> String", identity),
        "ModuleName._module": ("ModuleName -> String", lambda g, a: flat(a[0].out.arg().lines[0] + ".module_")),
        "Target.toChars": ("Target -> String", "Target.toString"),
        "Target.everything": ("Set Target", "Target.everything"),
        "Target.Js": ("Target", "Core.TargetJs"),
        "Target.Wasm": ("Target", "Core.TargetWasm"),
        "Set.member": ("a -> Set a -> Bool", "Array.member"),
        "Set.null": ("Set a -> Bool", "Array.isEmpty"),
        "Set.toAscList": ("Set a -> [a]", identity),
        "List.sort": ("[a] -> [a]", "Help.byName"),
        "concat": ("[[a]] -> [a]", "Array.flatten"),
        "show": ("String -> String", "Help.quoted"),
        "last": ("[String] -> String", "Help.last"),
    },
)


# GENERATING

class Gen:
    def __init__(self, fam):
        self.fam = fam
        self.types = {}  # id(node) -> type
        self.ctors = {}
        self.sigs = {}
        self.scope = None

    # constructors

    def ctor(self, name, line):
        if name in self.ctors:
            return self.ctors[name]
        fail(line, f"a constructor {name}")

    def instantiate_ctor(self, c):
        env = {}
        args = [f(env) for f in c.fields]
        return args, c.type(env)

    # INFERENCE

    def infer(self, e, env):
        t = self.infer_(e, env)
        self.types[id(e)] = t
        return t

    def infer_(self, e, env):
        k, line = e[0], e[1]
        if k == "str":
            return V("str")
        if k == "chr":
            return CHAR
        if k == "int":
            return V("num")
        if k == "paren":
            return self.infer(e[2], env)
        if k == "unit":
            return T("()")
        if k in ("var", "con"):
            return self.name_type(e[2], line, env)
        if k == "app":
            ft = self.infer(e[2], env)
            for a in e[3]:
                at = self.infer(a, env)
                r = V()
                unify(ft, fun(at, r), a[1])
                ft = r
            return ft
        if k == "op":
            _, _, op, l, r = e
            if op == "$":
                ft = self.infer(l, env)
                at = self.infer(r, env)
                res = V()
                unify(ft, fun(at, res), line)
                return res
            ot = self.name_type(op, line, env)
            self.types[("op", id(e))] = ot
            lt = self.infer(l, env)
            rt = self.infer(r, env)
            res = V()
            unify(ot, fun(lt, rt, res), line)
            return res
        if k == "neg":
            t = self.infer(e[2], env)
            unify(t, V("num"), line)
            return t
        if k == "section":
            _, _, op, l, r = e
            ot = self.name_type(op, line, env)
            self.types[("op", id(e))] = ot
            a, b, res = V(), V(), V()
            unify(ot, fun(a, b, res), line)
            if l is not None:
                unify(self.infer(l, env), a, line)
                return fun(b, res)
            if r is not None:
                unify(self.infer(r, env), b, line)
                return fun(a, res)
            return fun(a, b, res)
        if k == "if":
            unify(self.infer(e[2], env), T("Bool"), line)
            a = self.infer(e[3], env)
            unify(self.infer(e[4], env), a, line)
            return a
        if k == "case":
            st = self.infer(e[2], env)
            res = V()
            for alt in e[3]:
                env2 = dict(env)
                unify(self.infer_pat(alt[2], env2), st, alt[1])
                unify(self.infer_rhs(alt[3], env2), res, alt[1])
            return res
        if k == "guarded":
            res = V()
            for g, b in e[2]:
                unify(self.infer(g, env), T("Bool"), g[1])
                unify(self.infer(b, env), res, b[1])
            return res
        if k == "let":
            env2 = self.infer_binds(e[2], env)
            self.types[("env", id(e))] = env2
            return self.infer_rhs(e[3], env2)
        if k == "lam":
            env2 = dict(env)
            ps = [self.infer_pat(p, env2) for p in e[2]]
            return fun(*ps, self.infer(e[3], env2))
        if k == "list":
            t = V()
            for x in e[2]:
                unify(self.infer(x, env), t, x[1])
            return lst(t)
        if k == "tuple":
            return T(f"({len(e[2])})", [self.infer(x, env) for x in e[2]])
        if k == "comp":
            env2 = dict(env)
            for q in e[3]:
                if q[0] == "gen":
                    xs = self.infer(q[2], env2)
                    unify(xs, lst(self.infer_pat(q[1], env2)), line)
                else:
                    unify(self.infer(q[1], env2), T("Bool"), line)
            self.types[("env", id(e))] = env2
            return lst(self.infer(e[2], env2))
        fail(line, f"an expression {k}")

    def infer_rhs(self, r, env):
        return self.infer(r, env)

    def name_type(self, name, line, env):
        if name in env:
            return env[name]
        if name in ("+", "-", "*", "div", "mod"):
            a = V("num")
            return fun(a, a, a)
        if name in ("==", "/=", "<", "<=", ">", ">="):
            a = V()
            return fun(a, a, T("Bool"))
        if name in ("&&", "||"):
            return fun(T("Bool"), T("Bool"), T("Bool"))
        if name == "fromIntegral":
            return fun(V("num"), V("num"))
        if name == "notElem":
            a = V()
            return fun(a, lst(a), T("Bool"))
        if name in self.sigs:
            return self.sigs[name]()
        lib = self.fam.library.get(name) or LIBRARY.get(name)
        if lib is not None:
            return type_of(lib[0], self.alias_types(), line)
        if name in ("True", "False"):
            return T("Bool")
        if name == "Nothing":
            return T("Maybe", [V()])
        if name == "Just":
            a = V()
            return fun(a, T("Maybe", [a]))
        if name in self.ctors:
            args, res = self.instantiate_ctor(self.ctors[name])
            return fun(*args, res)
        fail(line, f"a name {name}")

    def alias_types(self):
        return {}

    def infer_binds(self, binds, env):
        env2 = dict(env)
        groups = group_binds(binds)
        for name, eqs in groups:
            if name is not None:
                env2[name] = V()
        for name, eqs in groups:
            if name is None:
                b = eqs[0]
                t = self.infer_rhs(b[4], env2)
                unify(self.infer_pat(b[2], env2), t, b[1])
            else:
                for b in eqs:
                    env3 = dict(env2)
                    ps = [self.infer_pat(p, env3) for p in b[3]]
                    t = self.infer_rhs(b[4], env3)
                    unify(env2[name], fun(*ps, t), b[1])
                    self.types[("env", id(b))] = env3
        return env2

    def infer_pat(self, p, env):
        t = self.infer_pat_(p, env)
        self.types[id(p)] = t
        return t

    def infer_pat_(self, p, env):
        k, line = p[0], p[1]
        if k == "pwild":
            return V()
        if k == "pvar":
            t = V()
            env[p[2]] = t
            return t
        if k == "pas":
            t = self.infer_pat(p[3], env)
            env[p[2]] = t
            return t
        if k == "plit":
            return {"str": lst(CHAR), "chr": CHAR, "int": V("num")}[p[2]]
        if k == "punit":
            return T("()")
        if k == "ptuple":
            return T(f"({len(p[2])})", [self.infer_pat(x, env) for x in p[2]])
        if k == "plist":
            t = V()
            for x in p[2]:
                unify(self.infer_pat(x, env), t, line)
            return lst(t)
        if k == "pcons":
            h = self.infer_pat(p[2], env)
            tl = self.infer_pat(p[3], env)
            unify(tl, lst(h), line)
            return tl
        if k == "pcon":
            name, args = p[2], p[3]
            if name in ("True", "False"):
                return T("Bool")
            if name == "Nothing":
                return T("Maybe", [V()])
            if name == "Just":
                return T("Maybe", [self.infer_pat(args[0], env)])
            c = self.ctor(name, line)
            fts, res = self.instantiate_ctor(c)
            if len(fts) != len(args):
                fail(line, f"{name} with {len(args)} of its {len(fts)} fields")
            for a, ft in zip(args, fts):
                unify(self.infer_pat(a, env), ft, line)
            return res
        fail(line, f"a pattern {k}")

    # EMITTING

    def ty(self, node):
        return prune(self.types[id(node)])

    def emit(self, e, sc):
        saved = self.scope
        self.scope = sc
        try:
            return self.emit_(e, sc)
        finally:
            self.scope = saved

    def emit_(self, e, sc):
        k, line = e[0], e[1]
        if k == "str":
            if is_con(self.ty(e), "Doc"):
                return Out([f"D.text {string_literal(e[2])}"], False)
            return flat(string_literal(e[2]))
        if k == "chr":
            return flat(char_literal(e[2]))
        if k == "int":
            return flat(str(e[2]))
        if k == "paren":
            return self.emit(e[2], sc)
        if k in ("var", "con"):
            return self.call(e, [], sc)
        if k == "app":
            f = strip_paren(e[2])
            if f[0] in ("var", "con"):
                return self.call(f, e[3], sc)
            return apply(self.emit(f, sc), [self.emit(a, sc) for a in e[3]])
        if k == "op":
            _, _, op, l, r = e
            if op == "$":
                l2 = strip_paren(l)
                if l2[0] in ("var", "con"):
                    return self.call(l2, [r], sc)
                if l2[0] == "app" and strip_paren(l2[2])[0] in ("var", "con"):
                    return self.call(strip_paren(l2[2]), l2[3] + [r], sc)
                return apply(self.emit(l, sc), [self.emit(r, sc)])
            return self.operator(e, op, [l, r], sc)
        if k == "neg":
            return Out(["-" + self.emit(e[2], sc).arg().lines[0]], False)
        if k == "section":
            return self.section(e, sc)
        if k == "if":
            c = one_line(self.emit(e[2], sc), line)
            return ifthen(c, self.emit(e[3], sc), self.emit(e[4], sc))
        if k == "case":
            s = self.emit(e[2], sc)
            return self.alternatives(s, self.ty(e[2]), e[3], sc, line, snode=e[2])
        if k == "guarded":
            return self.guards(e[2], [], None, None, sc, line)
        if k == "let":
            return self.let(e, sc)
        if k == "lam":
            sc2 = sc
            ps = []
            for p in e[2]:
                q, sc2 = self.pattern(p, sc2)
                ps.append(pat_arg(q))
            body = self.emit(e[3], sc2)
            return Out(["\\" + " ".join(ps) + " ->"] + ["    " + ln for ln in body.lines], False, True) if not body.one() else Out([f"\\{' '.join(ps)} -> {body.lines[0]}"], False, True)
        if k == "list":
            t = self.ty(e)
            if is_string(t):
                if all(x[0] == "chr" for x in e[2]):
                    return flat(string_literal("".join(x[2] for x in e[2])))
                if len(e[2]) == 1:
                    return apply(flat("String.fromChar"), [self.emit(e[2][0], sc)])
                return apply(flat("String.fromArray"), [list_out([self.emit(x, sc) for x in e[2]])])
            return list_out([self.emit(x, sc) for x in e[2]])
        if k == "tuple":
            return record_out([(n, self.emit(x, sc)) for n, x in zip(rec_names(self.ty(e)) or TUPLE_NAMES, e[2])])
        if k == "comp":
            return self.comprehension(e, sc)
        fail(line, f"an expression {k}")

    def call(self, f, args, sc):
        name, line = f[2], f[1]
        if name in sc.names:
            return apply(flat(sc.names[name]), [self.emit(a, sc) for a in args])
        if name in self.sigs:
            return apply(flat(self.sig_names[name]), [self.emit(a, sc) for a in args])
        lib = self.fam.library.get(name) or LIBRARY.get(name)
        if lib is not None:
            return self.library_call(name, lib, f, args, sc)
        if name in ("True", "False", "Nothing"):
            return flat(name)
        if name == "Just":
            return self.saturate(f, args, 1, lambda outs: apply(flat("Just"), outs), sc)
        if name in self.ctors:
            c = self.ctors[name]
            n = len(c.fields)

            def build(outs):
                if c.geng == "":
                    return outs[0]
                if c.geng is None:
                    return record_out(list(zip(c.names, outs)))
                if not c.names:
                    return flat(c.geng)
                if c.names == [""]:
                    return apply(flat(c.geng), outs)
                return apply(flat(c.geng), [record_out(list(zip(c.names, outs)))])
            return self.saturate(f, args, n, build, sc)
        fail(line, f"a name {name}")

    def saturate(self, f, args, n, build, sc, types=None):
        """`build` of n arguments' Geng: the given ones, then a lambda's
        parameters for those not given, then any more applied."""
        outs = [self.emit(a, sc) for a in args[:n]]
        if len(args) >= n:
            r = build(outs)
            return apply(r.arg() if args[n:] else r, [self.emit(a, sc) for a in args[n:]]) if args[n:] else r
        params = []
        sc2 = sc
        for i in range(n - len(args)):
            sc2, g = sc2.bind(f"x{i + 1}_")
            params.append(g)
        body = build(outs + [flat(p) for p in params])
        return Out([f"\\{' '.join(params)} -> " + body.lines[0]] + body.lines[1:], False, True)

    def library_call(self, name, lib, f, args, sc):
        ftype = prune(self.types[id(f)]) if id(f) in self.types else None
        emitter = lib[1]
        arity = type_arity(type_of(lib[0], self.alias_types()))
        if isinstance(emitter, str):
            if not args:
                return flat(emitter)
            return self.saturate(f, args, arity, lambda outs: apply(flat(emitter), outs), sc)
        if emitter is identity and not args:
            return flat("identity")
        # an emitter needs every argument, with its type
        ats = arg_types(ftype, arity) if ftype is not None else [None] * arity
        given = [Arg(self.emit(a, sc), self.ty(a), a) for a in args[:arity]]
        if len(args) < arity:
            sc2 = sc
            params = []
            for i in range(arity - len(args)):
                sc2, g = sc2.bind(f"x{i + 1}_")
                params.append(Arg(flat(g), ats[len(args) + i], ("var", f[1], g)))
            body = emitter(self, given + params)
            return Out([f"\\{' '.join(p.out.lines[0] for p in params)} -> " + body.lines[0]] + body.lines[1:], False, True)
        r = emitter(self, given)
        if args[arity:]:
            return apply(r.arg(), [self.emit(a, sc) for a in args[arity:]])
        return r

    def operator(self, e, op, operands, sc):
        line = e[1]
        if op in ("==", "/=", "<", "<=", ">", ">="):
            a = self.emit(operands[0], sc)
            b = self.emit(operands[1], sc)
            return binop(a.arg() if not a.one() else a, op, b)
        if op in ("&&", "||"):
            return binop(paren_if_op(self.emit(operands[0], sc)), op, paren_if_op(self.emit(operands[1], sc)))
        if op in ("+", "-", "*"):
            a, b = self.emit(operands[0], sc), self.emit(operands[1], sc)
            text = f"{paren_if_op(a).lines[0]} {op} {paren_if_op(b).lines[0]}"
            if is_con(self.ty(e), "Word16"):
                return Out([f"modBy 65536 ({text})"], False)
            return Out([text], False)
        if op == "elem":
            return elem_emit(self, [Arg(self.emit(x, sc), self.ty(x), x) for x in operands])
        if op == "notElem":
            return apply(flat("not"), [apply(flat("Array.member"), [self.emit(operands[0], sc), self.emit(operands[1], sc)])])
        lib = self.fam.library.get(op) or LIBRARY.get(op)
        if lib is None:
            fail(line, f"an operator {op}")
        if isinstance(lib[1], str):
            return apply(flat(lib[1]), [self.emit(x, sc) for x in operands])
        return lib[1](self, [Arg(self.emit(x, sc), self.ty(x), x) for x in operands])

    def section(self, e, sc):
        _, line, op, l, r = e
        sc2, a = sc.bind("x1_")
        sc2, b = sc2.bind("x2_")
        ot = prune(self.types[("op", id(e))]) if ("op", id(e)) in self.types else None
        if l is None and r is None:
            lib = self.fam.library.get(op) or LIBRARY.get(op)
            if lib is not None and isinstance(lib[1], str):
                return flat(lib[1])
            ta, tb = arg_types(ot, 2)
            body = self.op_of(op, Arg(flat(a), ta, ("var", line, a)), Arg(flat(b), tb, ("var", line, b)), line)
            return Out([f"\\{a} {b} -> {body.lines[0]}"] + body.lines[1:], False, True)
        ta, tb = arg_types(ot, 2)
        if l is not None:
            body = self.op_of(op, Arg(self.emit(l, sc), self.ty(l), l), Arg(flat(b), tb, ("var", line, b)), line)
            return Out([f"\\{b} -> {body.lines[0]}"] + body.lines[1:], False, True)
        body = self.op_of(op, Arg(flat(a), ta, ("var", line, a)), Arg(self.emit(r, sc), self.ty(r), r), line)
        return Out([f"\\{a} -> {body.lines[0]}"] + body.lines[1:], False, True)

    def op_of(self, op, x, y, line):
        if op in ("==", "/=", "<", "<=", ">", ">=", "&&", "||", "+", "-", "*"):
            return binop(paren_if_op(x.out), op, paren_if_op(y.out))
        if op == "elem":
            return elem_emit(self, [x, y])
        if op == "notElem":
            return apply(flat("not"), [elem_emit(self, [x, y])])
        lib = self.fam.library.get(op) or LIBRARY.get(op)
        if lib is None:
            fail(line, f"an operator {op}")
        if isinstance(lib[1], str):
            return apply(flat(lib[1]), [x.out, y.out])
        return lib[1](self, [x, y])

    def comprehension(self, e, sc):
        _, line, body, quals = e
        gens = [q for q in quals if q[0] == "gen"]
        guards = [q for q in quals if q[0] == "guard"]
        if not gens:
            # `[x | c]`: the one item, or none
            cond = binop_all([one_line(self.emit(g[1], sc), line) for g in guards])
            return ifthen(cond, list_out([self.emit(body, sc)]), flat("[]"))
        if len(gens) != 1:
            fail(line, "a comprehension of more than one generator")
        _, p, src = gens[0]
        q, sc2 = self.pattern(p, sc)
        xs = self.emit(src, sc)
        out = self.emit(body, sc2)
        if guards:
            cond = binop_all([one_line(self.emit(g[1], sc2), line) for g in guards]).lines[0]
            fn = Out([f"\\{pat_arg(q)} -> if {cond} then Just ({' '.join(out.lines)}) else Nothing"], False, True)
            return apply(flat("Array.mapAndKeepJust"), [fn, xs])
        fn = Out([f"\\{pat_arg(q)} -> {out.lines[0]}"] + out.lines[1:], False, True)
        return apply(flat("Array.map"), [fn, xs])

    # case

    def emit_record(self, node, sc, names):
        """A tuple as the record of these names that a Geng function takes
        for it: a tuple literal's fields, through any `if`, `when` or
        `let` it is the result of, or a tuple's fields by name."""
        node = strip_paren(node)
        k = node[0]
        body = lambda n, s: self.emit_record(n, s, names)
        if k == "tuple":
            return record_out([(n, self.emit(x, sc)) for n, x in zip(names, node[2])])
        if k == "if":
            c = one_line(self.emit(node[2], sc), node[1])
            return ifthen(c, body(node[3], sc), body(node[4], sc))
        if k == "case":
            return self.alternatives(self.emit(node[2], sc), self.ty(node[2]), node[3], sc, node[1], body, snode=node[2])
        if k == "let":
            return self.let(node, sc, body)
        if k == "op" and node[2] == "$":
            pass
        o = self.emit(node, sc)
        v = o.lines[0] if o.one() and re.fullmatch(r"[\w.]+", o.lines[0]) else None
        if v is None:
            fail(node[1], "a tuple for a record, other than a literal, a name or a branch's result")
        return record_out([(n, flat(f"{v}.{t}")) for n, t in zip(names, TUPLE_NAMES)])

    def alternatives(self, s, ts, alts, sc, line, body_emit=None, snode=None):
        body_emit = body_emit or self.emit
        ts = prune(ts)
        if any(has_cons(a[2]) for a in alts):
            return self.list_alternatives(s, ts, alts, sc, line, body_emit)
        cols = sorted({i for a in alts if a[2][0] == "ptuple" for i, x in enumerate(a[2][2]) if has_cons(x)})
        if cols:
            # a tuple of the scrutinee's, a list among them matched by its
            # first element: that column is matched on its `popFirst`
            node = strip_paren(snode) if snode is not None else None
            if node is None or node[0] != "tuple":
                fail(line, "a list pattern in a tuple of other than a tuple literal")
            comps, types, outs = node[2], list(ts.args), []
            for i, c in enumerate(comps):
                o = self.emit(c, sc)
                if i in cols:
                    ct = prune(types[i])
                    o = apply(flat("String.popFirst" if is_string(ct) else "Array.popFirst"), [o])
                    types[i] = T("Maybe", [popped(ct)])
                outs.append((TUPLE_NAMES[i], o))
            new = []
            for a in alts:
                p = a[2]
                if p[0] == "ptuple":
                    p = ("ptuple", p[1], [to_pop(x, p[1]) if i in cols else x for i, x in enumerate(p[2])])
                elif p[0] != "pwild":
                    fail(a[1], "a tuple's alternative that is not a tuple")
                new.append(("alt", a[1], p, a[3]))
            return self.alternatives(record_out(outs), T(ts.name, types), new, sc, line, body_emit)
        branches = []
        covered = set()
        for idx, (_, aline, p, body) in enumerate(alts):
            if p[0] == "pcon" and p[2] in covered:
                # a guarded alternative before it matched all of this
                # constructor, and its guards' `else` has this one
                continue
            if p[0] == "pcon" and body[0] == "guarded" and all(irrefutable(x) for x in p[3]):
                covered.add(p[2])
            pat, sc2 = self.pattern(p, sc, ts)
            if body[0] == "guarded":
                o = self.guards(body[2], alts[idx + 1:], s, ts, sc2, aline, body_emit, p)
            else:
                o = body_emit(body, sc2)
            branches.append((pat, o))
            if p[0] in ("pwild", "pvar") and body[0] == "guarded":
                # what follows a guarded catch-all is in its guards' `else`
                break
            if p[0] in ("pwild", "pvar") and idx + 1 < len(alts):
                fail(aline, "an alternative after a catch-all")
        if len(branches) == 1 and branches[0][0] == "_":
            return branches[0][1]
        lines = ["when " + one_line(s, line).lines[0] + " is"]
        for i, (pat, o) in enumerate(branches):
            if i:
                lines.append("")
            lines.append("    " + pat + " ->")
            lines += ["        " + ln for ln in o.lines]
        return Out(lines, False, True)

    def list_alternatives(self, s, ts, alts, sc, line, body_emit):
        """A case on a list with a `x : xs` among its patterns: on the
        list's first element and the rest, `Nothing` where it is empty."""
        pop = "String.popFirst" if is_string(ts) else "Array.popFirst"
        new = []
        for a in alts:
            new.append(("alt", a[1], to_pop(a[2], a[1]), a[3]))
        return self.alternatives(apply(flat(pop), [s]), T("Maybe", [popped(ts)]), new, sc, line, body_emit)

    def guards(self, guards, rest, s, ts, sc, line, body_emit=None, own=None):
        body_emit = body_emit or self.emit
        g, body = guards[0]
        if g[0] == "var" and g[2] == "otherwise":
            return body_emit(body, sc)
        c = one_line(self.emit(g, sc), line)
        a = body_emit(body, sc)
        if len(guards) > 1:
            b = self.guards(guards[1:], rest, s, ts, sc, line, body_emit, own)
        elif rest and rest[0][2][0] == "pwild" and rest[0][3][0] != "guarded":
            b = body_emit(rest[0][3], sc)
        elif rest and rest[0][3][0] != "guarded" and same_fields(own, rest[0][2]):
            # the next alternative is the same constructor's: its variables
            # are the ones this pattern bound
            names = dict(sc.names)
            names.update({q[2]: sc.names[a[2]] for a, q in zip(own[3], rest[0][2][3]) if q[0] == "pvar"})
            b = body_emit(rest[0][3], Scope(names, sc.taken))
        elif rest:
            b = self.alternatives(s, ts, rest, sc, line, body_emit)
        else:
            fail(line, "guards that may all fail, with nothing after them")
        return ifthen(c, a, b)

    def pattern(self, p, sc, matched=None):
        """The Geng of pattern `p`, given the type of what it matches where
        that is known, and the scope with its variables."""
        k = p[0]
        matched = prune(matched) if matched is not None else None
        if k == "pwild":
            return "_", sc
        if k == "pvar":
            sc2, g = sc.bind(p[2])
            return g, sc2
        if k == "pas":
            q, sc2 = self.pattern(p[3], sc)
            sc2, g = sc2.bind(p[2])
            return f"{pat_arg(q)} as {g}", sc2
        if k == "plit":
            if p[2] == "str":
                return string_literal(p[3]), sc
            if p[2] == "chr":
                return char_literal(p[3]), sc
            return str(p[3]), sc
        if k == "ptuple":
            if matched is None and id(p) in self.types:
                matched = self.ty(p)
            if rec_names(matched) is not None:
                names = rec_names(matched)
                inner = matched.args if matched.args else [None] * len(p[2])
            else:
                names = TUPLE_NAMES[: len(p[2])]
                inner = matched.args if isinstance(matched, T) and re.fullmatch(r"\(\d+\)", matched.name) else [None] * len(p[2])
            return self.record_pattern(list(zip(names, p[2], inner)), sc)
        if k == "plist":
            t = self.types.get(id(p))
            if t is not None and is_string(t):
                if all(x[0] == "plit" and x[2] == "chr" for x in p[2]):
                    return string_literal("".join(x[3] for x in p[2])), sc
                fail(p[1], "a pattern of a string's characters")
            parts = []
            for x in p[2]:
                q, sc = self.pattern(x, sc)
                parts.append(q)
            return ("[ " + ", ".join(parts) + " ]") if parts else "[]", sc
        if k == "pcon":
            name, args = p[2], p[3]
            if name in ("Nothing", "True", "False"):
                return name, sc
            if name == "Just":
                inner = matched.args[0] if isinstance(matched, T) and matched.name == "Maybe" else None
                q, sc2 = self.pattern(args[0], sc, inner)
                return f"Just {pat_arg(q)}", sc2
            c = self.ctor(name, p[1])
            if c.geng == "":
                return self.pattern(args[0], sc)
            if c.geng is None:
                return self.record_pattern(list(zip(c.names, args, [None] * len(args))), sc)
            if not args:
                return c.geng, sc
            if c.names == [""]:
                q, sc2 = self.pattern(args[0], sc)
                return f"{c.geng} {pat_arg(q)}", sc2
            q, sc2 = self.record_pattern(list(zip(c.names, args, [None] * len(args))), sc)
            return f"{c.geng} {q}", sc2
        fail(p[1], f"a pattern {k}")

    def record_pattern(self, fields, sc):
        parts = []
        for n, q, t in fields:
            if q[0] == "pwild":
                continue
            g, sc = self.pattern(q, sc, t)
            parts.append(f"{n} = {g}")
        return ("{ " + ", ".join(parts) + " }") if parts else "_", sc

    # let

    def let(self, e, sc, body_emit=None):
        body_emit = body_emit or self.emit
        _, line, binds, body = e
        lines = ["let"]
        groups = group_binds(binds)
        # names first, so a binding may use one written after it
        for name, eqs in groups:
            if name is not None:
                sc, _ = sc.bind(name)
        for name, eqs in groups:
            if name is None:
                b = eqs[0]
                o = self.emit(b[4], sc)
                q, sc = self.pattern(b[2], sc)
                head = q
            else:
                head, o = self.function(sc.names[name], eqs, sc)
            lines.append(f"    {head} =")
            lines += ["        " + ln for ln in o.lines]
            lines.append("")
        lines.pop()
        o = body_emit(body, sc)
        return Out(lines + ["in"] + o.lines, False, True)

    def function(self, g, eqs, sc):
        """A function's head and body, from its equations: one, its
        parameters its patterns where they cannot fail; or several, which
        are a `when` on the one parameter their patterns differ in."""
        if len(eqs) == 1:
            b = eqs[0]
            sc2 = sc
            params = []
            simple = all(irrefutable(p) for p in b[3])
            if simple:
                for p in b[3]:
                    q, sc2 = self.pattern(p, sc2, self.types.get(id(p)))
                    params.append(pat_arg(q))
                return " ".join([g] + params), self.emit(b[4], sc2)
        n = len(eqs[0][3])
        varying = [i for i in range(n) if any(not irrefutable(b[3][i]) for b in eqs)]
        if len(varying) != 1:
            fail(eqs[0][1], "equations whose patterns differ in more than one parameter")
        i = varying[0]
        sc2 = sc
        params = []
        for j in range(n):
            sc2, x = sc2.bind(f"arg{j + 1}_")
            params.append(x)
        alts = []
        for b in eqs:
            # the other parameters' names are the first equation's
            alts.append(("alt", b[1], b[3][i], b[4]))
        scrut_t = self.types[id(eqs[0][3][i])]
        sc3 = sc2
        for j in range(n):
            if j != i:
                p = eqs[0][3][j]
                if p[0] == "pvar":
                    sc3 = Scope({**sc3.names, p[2]: params[j]}, sc3.taken)
        body = self.alternatives(flat(params[i]), scrut_t, alts, sc3, eqs[0][1])
        return " ".join([g] + params), body


def popped(ts):
    """What `popFirst` answers of a list of this type: its first element,
    a character where the list is a string, and the rest."""
    ts = prune(ts)
    return rec(["first", "rest"], [prune(ts.args[0]), ts])


def has_cons(p):
    if p[0] == "pcons":
        return True
    if p[0] == "plist" and p[2]:
        return False
    return False


def to_pop(p, line):
    """A pattern on a list as one on its `popFirst`."""
    if p[0] == "pcons":
        return ("pcon", line, "Just", [("ptuple", line, [p[2], p[3]])])
    if p[0] == "plist" and not p[2]:
        return ("pcon", line, "Nothing", [])
    if p[0] == "plist":
        return ("pcon", line, "Just", [("ptuple", line, [p[2][0], ("plist", line, p[2][1:])])])
    if p[0] == "pwild":
        return p
    fail(line, "a pattern on a list, other than `[]`, `[x, ...]`, `x : xs` or `_`")


def irrefutable(p):
    return p[0] in ("pvar", "pwild") or (p[0] == "ptuple" and all(irrefutable(x) for x in p[2])) or p[0] == "punit"


def same_fields(p, q):
    """Whether two patterns are of one constructor, with a variable of the
    first for each the second binds, so that where the first matched the
    second does too."""
    return (p is not None and p[0] == q[0] == "pcon" and p[2] == q[2] and len(p[3]) == len(q[3])
            and all(b[0] == "pwild" or (a[0] == b[0] == "pvar") for a, b in zip(p[3], q[3])))


def group_binds(binds):
    """Bindings in order, a function's equations together: (name,
    equations), or (None, [binding]) for a pattern's."""
    out = []
    for b in binds:
        if b[0] == "sig":
            continue
        if b[3] or b[2][0] == "pvar":
            name = b[2][2]
            if out and out[-1][0] == name:
                out[-1][1].append(b)
            else:
                out.append((name, [b]))
        else:
            out.append((None, [b]))
    return out


def pat_arg(q):
    return q if re.fullmatch(r"[\w.]+|\{.*\}|\[.*\]|\".*\"|'.*'|\d+", q) else f"({q})"


def type_arity(t):
    n = 0
    t = prune(t)
    while is_con(t, "->"):
        n += 1
        t = prune(t.args[1])
    return n


def arg_types(t, n):
    out = []
    t = prune(t) if t is not None else None
    for _ in range(n):
        if t is not None and is_con(t, "->"):
            out.append(prune(t.args[0]))
            t = prune(t.args[1])
        else:
            out.append(None)
    return out


class Scope:
    def __init__(self, names, taken):
        self.names, self.taken = names, taken

    def bind(self, name, type_=None):
        g = name.replace("'", "_p")
        if g in GENG_KEYWORDS:
            g += "_"
        base, k = g, 1
        while g in self.taken:
            k += 1
            g = f"{base}{k}"
        names = dict(self.names)
        names[name] = g
        return Scope(names, self.taken | {g}), g


# THE MODULE

def field_type_fn(toks, data_names, fam, line):
    """A constructor field's type, as a function of a variable map."""
    def f(env):
        return parse_type(toks, env, type_aliases(data_names, fam), line)
    return f


def type_aliases(data_names, fam):
    out = {}
    for hs, g in data_names.items():
        out[hs] = (lambda g=g: T(g))
    out["A.Located"] = None
    return {k: v for k, v in out.items() if v is not None}


def build(fam):
    gen = Gen(fam)
    MAP_AS_DICT[0] = fam.map_as_dict
    RECORD_TYPES.clear()
    RECORD_TYPES.update(fam.types[r[0]][0] for r in fam.records if r[0] in fam.types)
    TYPE_NAMES.update({v[0]: v[0] for v in fam.types.values()})
    TYPE_NAMES.update({k: v[0] for k, v in fam.types.items()})
    GENG_TYPE_NAMES.update({v[0]: v[1] for v in fam.types.values()})
    # the errors' types, each from the first of the Geng modules that has
    # its constructors
    sources = fam.geng_errors if isinstance(fam.geng_errors, list) else [(fam.geng_errors, fam.prefix)]
    gengs = [(geng_ctors(path), prefix, path) for path, prefix in sources]
    data = []
    for path, a, b in fam.error_sources:
        data += haskell_data(path, a, b)
    data_names, where = {}, {}
    for d in data:
        first = fam.ctor_renames.get(d[4][0][0], d[4][0][0])
        found = [(g, prefix) for g, prefix, _ in gengs if first in g]
        if not found:
            fail(d[1], f"{first}, which no Geng module of the errors has")
        g, prefix = found[0]
        where[d[2]] = (g, prefix)
        data_names[d[2]] = prefix + g[first][0]
    for d in data:
        _, line, name, params, alts = d
        geng, prefix = where[name]
        for ctor, fields in alts:
            gname = fam.ctor_renames.get(ctor, ctor)
            if gname not in geng:
                fail(line, f"{gname}, which the Geng of {name} does not have")
            _, names, gtypes = geng[gname]
            gtypes = [fam.geng_aliases.get(g, g) for g in gtypes]
            fts = [field_type_fn(toks, data_names, fam, line) for toks in fields]
            if names == [""] or len(gtypes) == len(fts):
                fts = [(lambda f=f, g=g, c=ctor: (lambda env: recify(f(env), geng_records(g), c)))() for f, g in zip(fts, gtypes)]
            if len(names) not in (len(fts), 1 if len(fts) == 1 else -1) and not (not names and not fts):
                fail(line, f"{ctor}: {len(fts)} fields, {len(names)} in Geng")
            gen.ctors[ctor] = Ctor(ctor, prefix + gname, (lambda n=data_names[name], ps=params: (
                lambda env: T(n, [env.setdefault(p, V()) for p in ps])))(), fts, names)
    for rname, ftexts, names in fam.records:
        data_names[rname] = fam.types[rname][0] if rname in fam.types else fam.prefix + rname
    for rname, ftexts, names in fam.records:
        fts = [field_type_fn(lex(t, 0)[:-1], data_names, fam, 0) for t in ftexts]
        gen.ctors[rname] = Ctor(rname, None, (lambda n=data_names[rname]: (lambda env: T(n)))(), fts, names)
    # the names there are before the reports' module declares its own
    foreign_names = dict(data_names)
    for hs_path, dname, hq, geng_path, gq, tname, *more in fam.foreign:
        # a constructor the Geng names with a prefix, and a newtype, which
        # the Geng has as its one field
        cprefix = more[0] if more else ""
        if geng_path is None:
            gen.ctors[hq + dname] = Ctor(hq + dname, "", (lambda n=tname: (lambda env: T(n)))(), [lambda env: V()], [""])
            continue
        fgeng = geng_ctors(geng_path)
        for d in haskell_data(hs_path, only=dname):
            if d[2] != dname:
                continue
            for ctor, fields in d[4]:
                fts = [field_type_fn(toks, foreign_names, fam, d[1]) for toks in fields]
                _, names, gtypes = fgeng[cprefix + ctor]
                gtypes = [fam.geng_aliases.get(g, g) for g in gtypes]
                if len(gtypes) == len(fts):
                    fts = [(lambda f=f, g=g, c=ctor: (lambda env: recify(f(env), geng_records(g), c)))() for f, g in zip(fts, gtypes)]
                gen.ctors[hq + ctor] = Ctor(hq + ctor, gq + cprefix + ctor, (lambda n=tname: (lambda env: T(n)))(), fts, names)
    for hs, (geng, tname, ftexts, names) in fam.extra_ctors.items():
        gen.ctors[hs] = Ctor(hs, geng, (lambda n=tname: (lambda env: T(n)))(),
                             [field_type_fn(lex(t, 0)[:-1], data_names, fam, 0) for t in ftexts], names)
    # the library's constructors: `Code.Next`'s
    code_geng = geng_ctors(FRONT / "Report/Code.geng")
    for d in haskell_data(HS / "Reporting/Render/Code.hs"):
        if d[2] != "Next":
            continue
        for ctor, fields in d[4]:
            fts = [field_type_fn(toks, {"Next": "Next"}, fam, d[1]) for toks in fields]
            gen.ctors["Code." + ctor] = Ctor("Code." + ctor, "Code." + ctor, lambda env: T("Next"), fts, code_geng[ctor][1])
    # a module's canonical name, which Geng has as a record
    gen.ctors["ModuleName.Canonical"] = Ctor("ModuleName.Canonical", None, lambda env: T("ModuleName"),
                                             [lambda env: lst(CHAR), lambda env: lst(CHAR)], ["package", "module_"])
    # A.At: a located value, which Geng has as a record of a region and
    # the value
    def at_type(env):
        env.setdefault("_at", V())
        return T("Located", [env["_at"]])
    gen.ctors["A.At"] = Ctor("A.At", None, at_type, [lambda env: T("Region"), lambda env: (env.setdefault("_at", V()))],
                             ["region", "value"])
    # the reports' module
    src = fam.source.read_text()
    FILE[0] = fam.source.name
    decls = []
    for start, end in fam.segments or [(fam.start, None)]:
        a = src.index(start)
        b = src.index(end, a) if end else len(src)
        decls += Parser(lex(src[a:b], src[:a].count("\n") + 1)).decls()
    if fam.leave_out:
        decls = [leave_out(d, fam.leave_out) for d in decls]
    own_types = []
    error_data = set(data_names) | {r[0] for r in fam.records}
    decls = [d for d in decls if not (d[0] == "data" and d[2] in error_data)]
    for d in decls:
        if d[0] != "data":
            continue
        _, line, name, params, alts = d
        data_names[name] = name
    for d in decls:
        if d[0] != "data":
            continue
        _, line, name, params, alts = d
        out = []
        for ctor, fields in alts:
            own_names, own_types_ = fam.own_fields.get(ctor, (None, None))
            if own_types_:
                fields = [lex(t, 0)[:-1] if t else toks for t, toks in zip(own_types_, fields)]
            fts = [field_type_fn(toks, data_names, fam, line) for toks in fields]
            texts = [" ".join(t.text for t in toks).replace("( ", "(").replace(" )", ")") for toks in fields]
            base = [fam.own_field_names.get(t, t.split(".")[-1].lower()) for t in texts]
            seen = {n: base.count(n) for n in base}
            count, names = {}, []
            for n in base:
                if seen[n] > 1:
                    count[n] = count.get(n, 0) + 1
                    names.append(f"{n}{count[n]}")
                else:
                    names.append(n)
            if own_names:
                if len(own_names) != len(fields):
                    fail(line, f"{ctor}: {len(fields)} fields, {len(own_names)} names")
                names = own_names
            if len(names) == 1:
                names = [""]
            gen.ctors[ctor] = Ctor(ctor, ctor, (lambda n=name: (lambda env: T(n)))(), fts, names)
            if not fields:
                out.append(ctor)
            elif len(fields) == 1:
                out.append(f"{ctor} {paren(geng_type(fts[0]({}), {}))}")
            else:
                out.append(f"{ctor} {{ " + ", ".join(f"{n} : {geng_type(ft({}), {})}" for n, ft in zip(names, fts)) + " }")
        own_types.append(f"type {name}\n    = " + "\n    | ".join(out))
    sig_toks = {d[2]: (d[1], d[3]) for d in decls if d[0] == "sig"}
    defs = {}
    order = []
    for d in decls:
        if d[0] == "def":
            if d[2] not in defs:
                defs[d[2]] = []
                order.append(d[2])
            defs[d[2]].append(d)
    # every function the roots call
    reach, todo = set(), list(fam.roots)
    while todo:
        n = todo.pop()
        if n in reach or n not in defs or n in fam.library:
            continue
        reach.add(n)
        for d in defs[n]:
            todo += [x for x in names_in(d) if x in defs]
    aliases = type_aliases(data_names, fam)
    for n in order:
        if n not in reach:
            continue
        if n not in sig_toks:
            fail(defs[n][0][1], f"{n} without a signature")
        line, toks = sig_toks[n]
        # A signature without type variables is one type, shared by every
        # use, so that a record a call gives a tuple is the definition's
        # too; one with them is instantiated afresh at each.
        env = {}
        once = parse_type(toks, env, aliases, line)
        gen.sigs[n] = (lambda once=once: once) if not env else (lambda toks=toks, line=line: parse_type(toks, {}, aliases, line))
    taken = set(gen.sigs) | {"D", "RD", "Code", "E", "Suggest", "showHex", "replicate", "toUpper", "toLower", "typeName"}
    gen.sig_names = {n: (n + "_" if n in GENG_KEYWORDS else n) for n in gen.sigs}
    # every function's types first, then the Geng of each
    reached = [n for n in order if n in reach]
    principal = {}
    for n in reached:
        eqs = [("bind", d[1], ("pvar", d[1], n), d[3], d[4]) for d in defs[n]]
        t = gen.sigs[n]()
        principal[n] = t
        for b in eqs:
            env3 = {}
            ps = [gen.infer_pat(p, env3) for p in b[3]]
            unify(t, fun(*ps, gen.infer_rhs(b[4], env3)), b[1])
    for k in list(gen.types):
        gen.types[k] = resolve(gen.types[k]) if not isinstance(gen.types[k], dict) else gen.types[k]
    values = []
    for n in reached:
        eqs = [("bind", d[1], ("pvar", d[1], n), d[3], d[4]) for d in defs[n]]
        sc = Scope({}, set(taken))
        head, body = gen.function(gen.sig_names[n], eqs, sc)
        sig = f"{gen.sig_names[n]} : {geng_type(resolve(principal[n]), {})}"
        doc = "{-| " + fam.root_doc + " -}\n" if n in fam.roots else ""
        values.append(doc + sig + "\n" + head + " =\n" + "\n".join("    " + ln if ln else "" for ln in body.lines))
    typed = [t.split()[1] for t in own_types] if fam.expose_types else []
    if fam.expose_types:
        own_types = ["{-| -}\n" + t for t in own_types]
    exposing = ", ".join([t + "(..)" for t in typed] + fam.roots)
    documented = (f"@docs {', '.join(typed)}\n\n" if typed else "") + f"@docs {', '.join(fam.roots)}"
    out = f"module {fam.module} exposing ({exposing})\n\n{{-| {fam.doc}\n\n{documented}\n\n-}}\n\n" + "".join(
        f"import {i}\n" for i in fam.imports) + "\n\n" + "\n\n\n".join(own_types + values) + "\n\n" + fam.help_text
    return out.replace("Help.", ""), len(values), len(own_types)


def leave_out(node, ctors):
    """A declaration without these constructors, and without the
    alternatives that match them."""
    if isinstance(node, list):
        return [leave_out(x, ctors) for x in node if not (
            isinstance(x, tuple) and x and (
                (x[0] == "alt" and x[2][0] == "pcon" and x[2][2] in ctors) or (len(x) == 2 and isinstance(x[0], str) and x[0] in ctors)))]
    if isinstance(node, tuple):
        return tuple(leave_out(x, ctors) for x in node)
    return node


def names_in(node):
    out = []

    def walk(x):
        if isinstance(x, tuple):
            if len(x) >= 3 and x[0] in ("var",) and isinstance(x[2], str):
                out.append(x[2])
            for y in x:
                walk(y)
        elif isinstance(x, list):
            for y in x:
                walk(y)
    walk(node)
    return out


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in FAMILIES:
        sys.exit(f"usage: {sys.argv[0]} {{{','.join(FAMILIES)}}} OUTPUT")
    try:
        out, nv, nt = build(FAMILIES[sys.argv[1]])
    except Fail as f:
        sys.exit(str(f))
    Path(sys.argv[2]).write_text(out)
    print(nv, "functions,", nt, "types")


if __name__ == "__main__":
    main()
