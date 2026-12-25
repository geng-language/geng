#!/usr/bin/env python3
"""Generate internal/front's `Geng.Front.Report.Syntax` from the Haskell's
`Reporting/Error/Syntax.hs`: every report of a syntax error, translated
from the Haskell (docs/m4-self-host.md §SH59).

    scripts/front-syntax-reports.py internal/front/src/Geng/Front/Report/Syntax.geng

then format it, as every module of the tree is formatted.

The reports are written in a small part of Haskell: functions of one
equation, `case`, `let`, `if`, guards, application, a dozen operators,
lists, tuples and literals, over `Reporting.Doc`, `Reporting.Render.Code`
and a few functions of the Prelude's. This script reads that part with the
layout rule, gives each expression its type where Geng's differs (a string
literal is a `Doc` where a `Doc` is wanted, as `OverloadedStrings` makes
it), and writes the Geng. Anything outside that part stops it, with the
line, so that every message is the Haskell's own text and no report is
written by hand."""
import re
import sys
from pathlib import Path

ROOT = Path.home() / "prj/geng-lang"
SYNTAX = ROOT / "compiler/compiler/src/Reporting/Error/Syntax.hs"
SYMBOL = ROOT / "compiler/compiler/src/Parse/Symbol.hs"
NUMBER = ROOT / "compiler/compiler/src/Gren/Number.hs"


class Fail(Exception):
    pass


def fail(where, what):
    raise Fail(f"Syntax.hs:{where}: {what}")


# THE ERRORS' TYPES, NAMED AS scripts/front-syntax-errors.py NAMES THEM

RENAME = {"Array": "EArray", "String": "EString", "Char": "EChar"}
FIELD = {
    "Row": ("Word16", "row"),
    "Col": ("Word16", "col"),
    "Word16": ("Word16", "width"),
    "Int": ("Int", "int"),
    "Integer": ("Integer", "int"),
    "Name.Name": ("String", "name"),
    "ModuleName.Raw": ("String", "name"),
    "(A.Located ModuleName.Raw)": ("Located", "located"),
    "[Char.Char]": ("String", "text"),
    "GN.Suffix": ("E.Suffix", "suffix"),
}


def error_types():
    src = SYNTAX.read_text()
    start, end = src.index("-- ALL SYNTAX ERRORS"), src.index("-- TO REPORT")
    blocks = re.findall(r"^data (\w+)\n(.*?)\n  deriving \(Show\)", src[start:end], re.S | re.M)
    blocks.append(re.search(r"^data (BadOperator)\n(.*?)\n  deriving \(Show\)", SYMBOL.read_text(), re.S | re.M).groups())
    blocks.append(re.search(r"^data (Suffix)\n(.*?)\n  deriving \(Eq, Show\)", NUMBER.read_text(), re.S | re.M).groups())
    names = {n for n, _ in blocks}
    ctors = {}
    for name, body in blocks:
        body = re.sub(r"--[^\n]*", "", body)
        for alt in [a.strip() for a in re.split(r"\n\s*[=|]\s", "\n" + body) if a.strip()]:
            parts = re.findall(r"\([^)]*\)|\[[^\]]*\]|\S+", alt)
            ctor, fs = parts[0], parts[1:]
            fields = []
            for f in fs:
                if f in FIELD:
                    fields.append(FIELD[f])
                elif f in names:
                    fields.append(("E." + RENAME.get(f, f), "problem"))
                else:
                    sys.exit(f"unknown field {f} in {name}.{ctor}")
            c = Ctor("E." + ctor, "E." + RENAME.get(name, name), fields)
            c.haskell, c.haskell_type = fs, name
            if len(fields) == 1:
                c.names = [""]
            ctors[ctor] = c
    return ctors


class Ctor:
    """A constructor: what Geng calls it, its type, and its fields as
    (type, name), the names as the errors' module names them: none, one
    unnamed, or a record whose fields are named for their types."""

    def __init__(self, geng, type_, fields):
        self.geng, self.type, self.types = geng, type_, [t for t, _ in fields]
        seen = {}
        for _, n in fields:
            seen[n] = seen.get(n, 0) + 1
        count, self.names = {}, []
        for _, n in fields:
            if seen[n] > 1:
                count[n] = count.get(n, 0) + 1
                self.names.append(f"{n}{count[n]}")
            else:
                self.names.append(n)


# LEXING

KEYWORDS = {"case", "of", "let", "in", "if", "then", "else", "data", "deriving", "where", "type", "module", "import"}
SYMBOLS = set("!#$%&*+./<=>?@\\^|-~:")


class Tok:
    def __init__(self, kind, text, line, col, first):
        self.kind, self.text, self.line, self.col, self.first = kind, text, line, col, first

    def __repr__(self):
        return f"{self.kind}:{self.text!r}@{self.line}"


ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'", "0": "\0", "a": "\a", "b": "\b", "f": "\f", "v": "\v"}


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
        # at a backslash inside a literal: the character it stands for, or
        # "" for \& and a gap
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
        if c == "\n" or c.isspace():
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
    "++": (5, "r"), ":": (5, "r"), "<>": (6, "r"), "+": (6, "l"), "-": (6, "l"), "*": (7, "l"), ".": (9, "r"),
}
CLOSERS = {")", "]", ",", "in", "then", "else", "of", "|", "->", "="}


class Parser:
    def __init__(self, toks):
        self.t, self.i, self.ctx, self.semi = toks, 0, [0], None

    def raw(self):
        return self.t[self.i]

    def peek(self):
        """The next token, or a virtual ";" or "}" where the layout rule puts
        one: a line's first token at the block's column, or left of it."""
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
        """Items at the column of the next token, until a token left of it
        or one an item cannot go on with."""
        col = self.raw().col
        self.ctx.append(col)
        self.semi = self.i
        items = [item()]
        while self.is_("vsemi"):
            self.take("vsemi")
            items.append(item())
        self.ctx.pop()
        return items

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
        if t.kind == "kw" and t.text == "data":
            self.take()
            name = self.take("con").text
            self.take("op", "=")
            alts = []
            while True:
                ctor = self.take("con").text
                fields = []
                while self.is_("con") or self.is_("special", "("):
                    fields.append(self.take().text)
                alts.append((ctor, fields))
                if self.is_("op", "|"):
                    self.take()
                    continue
                break
            if self.is_("kw", "deriving"):
                self.take()
                self.take("special", "(")
                while not self.is_("special", ")"):
                    self.take()
                self.take()
            return ("data", t.line, name, alts)
        name = self.take("var").text
        if self.is_("op", "::"):
            self.take()
            parts = [[]]
            while not self.is_("vsemi") and not self.is_("vend"):
                x = self.take()
                if x.kind == "op" and x.text == "->":
                    parts.append([])
                else:
                    parts[-1].append(x.text)
            norm = [re.sub(r"([\[(]) | ([\])])", r"\1\2", " ".join(p)) for p in parts]
            return ("sig", t.line, name, norm)
        args = []
        while not self.is_("op", "="):
            args.append(self.apat())
        self.take("op", "=")
        return ("def", t.line, name, args, self.expr())

    # expressions

    def expr(self):
        return self.opexpr(0)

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
            items = [self.expr()]
            while self.is_("special", ","):
                self.take()
                items.append(self.expr())
            self.take("special", ")")
            return items[0] if len(items) == 1 else ("tuple", t.line, items)
        if t.kind == "special" and t.text == "[":
            self.take()
            items = []
            if not self.is_("special", "]"):
                items.append(self.expr())
                while self.is_("special", ","):
                    self.take()
                    items.append(self.expr())
            self.take("special", "]")
            return ("list", t.line, items)
        return None

    def binding(self):
        t = self.peek()
        if t.kind == "var":
            name = self.take().text
            args = []
            while not self.is_("op", "="):
                args.append(self.apat())
            self.take("op", "=")
            return ("bind", t.line, ("pvar", t.line, name), args, self.expr())
        p = self.pat()
        self.take("op", "=")
        return ("bind", t.line, p, [], self.expr())

    def alt(self):
        t = self.peek()
        p = self.pat()
        if self.is_("op", "|"):
            guards = []
            while self.is_("op", "|"):
                self.take()
                g = self.expr()
                self.take("op", "->")
                guards.append((g, self.expr()))
            return ("alt", t.line, p, guards)
        self.take("op", "->")
        return ("alt", t.line, p, self.expr())

    # patterns

    def pat(self):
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
            return ("pwild", t.line) if t.text == "_" else ("pvar", t.line, t.text)
        if t.kind == "con":
            self.take()
            return ("pcon", t.line, t.text, [])
        if t.kind in ("str", "chr", "int"):
            self.take()
            return ("plit", t.line, t.kind, t.text)
        if t.kind == "special" and t.text == "(":
            self.take()
            items = [self.pat()]
            while self.is_("special", ","):
                self.take()
                items.append(self.pat())
            self.take("special", ")")
            return items[0] if len(items) == 1 else ("ptuple", t.line, items)
        if optional:
            return None
        fail(t.line, f"a pattern, saw {t.kind} {t.text!r}")


# TYPES
#
# A type is a string ("Doc", "String", "Int", "Char", "Bool", "Region",
# "Report", "Source", "Next", "Located", "Integer", "E.Expr", "Context", ...)
# or a tuple: ("list", t), ("maybe", t), ("tuple", [t]), ("rec", [names],
# [t]), ("fun", [t], t).

HASKELL_TYPES = {
    "Code.Source": "Source", "[Char.Char]": "String", "Row": "Word16", "Col": "Word16", "Word16": "Word16", "Int": "Int",
    "Bool": "Bool", "D.Doc": "Doc", "Report.Report": "Report", "Name.Name": "String", "A.Region": "Region",
    "Maybe Name.Name": ("maybe", "String"), "Error": "E.Error",
}
GENG_TYPES = {"Word16": "Int", "Source": "Code.Source", "Doc": "Doc", "Report": "Report", "Region": "Region", "Int": "Int", "Bool": "Bool",
              "String": "String", "Char": "Char", "Located": "Located String", "Integer": "String", "Next": "Code.Next"}
POSITION = ("rec", ["row", "col"], ["Int", "Int"])
SNIPPET = ("rec", ["before", "after"], ["Doc", "Doc"])
PAIR_ONE = ("rec", ["oneStart", "oneEnd"], ["Doc", "Doc"])
PAIR_TWO = ("rec", ["twoStart", "twoMiddle", "twoEnd"], ["Doc", "Doc", "Doc"])
TUPLE_NAMES = ["first", "second", "third", "fourth"]


def geng_type(t):
    if isinstance(t, str):
        if t.startswith("E."):
            return t
        if t in GENG_TYPES:
            return GENG_TYPES[t]
        return t
    if t[0] == "maybe":
        return "Maybe " + paren_type(t[1])
    if t[0] == "list":
        return "Array " + paren_type(t[1])
    if t[0] == "fun":
        return " -> ".join([paren_type(a, fun=True) for a in t[1]] + [geng_type(t[2])])
    if t[0] == "rec":
        return "{ " + ", ".join(f"{n} : {geng_type(x)}" for n, x in zip(t[1], t[2])) + " }"
    if t[0] == "tuple":
        return geng_type(("rec", TUPLE_NAMES[: len(t[1])], t[1]))
    raise ValueError(t)


def paren_type(t, fun=False):
    s = geng_type(t)
    if fun:
        return f"({s})" if isinstance(t, tuple) and t[0] == "fun" else s
    return f"({s})" if " " in s and not s.startswith("{") else s


def same(a, b):
    if a == b or {a, b} == {"Int", "Word16"}:
        return True
    if isinstance(a, tuple) and isinstance(b, tuple) and a[0] == b[0] == "tuple":
        return len(a[1]) == len(b[1]) and all(same(x, y) for x, y in zip(a[1], b[1]))
    if isinstance(a, tuple) and isinstance(b, tuple) and a[0] == "rec" and b[0] == "tuple":
        return same(b, a)
    if isinstance(a, tuple) and isinstance(b, tuple) and a[0] == "tuple" and b[0] == "rec":
        return len(a[1]) == len(b[2]) and all(same(x, y) for x, y in zip(a[1], b[2]))
    if isinstance(a, tuple) and isinstance(b, tuple) and a[0] == b[0] and a[0] in ("list", "maybe"):
        return a[1] is None or b[1] is None or same(a[1], b[1])
    return False


# THE LIBRARY: Haskell name -> (Geng, argument types, result type)

DOC1 = (["Doc"], "Doc")
LIBRARY = {
    "D.reflow": ("RD.reflow", ["String"], "Doc"),
    "D.stack": ("RD.stack", [("list", "Doc")], "Doc"),
    "D.fillSep": ("D.fillSep", [("list", "Doc")], "Doc"),
    "D.vcat": ("D.vcat", [("list", "Doc")], "Doc"),
    "D.hsep": ("D.hsep", [("list", "Doc")], "Doc"),
    "D.indent": ("D.indent", ["Int", "Doc"], "Doc"),
    "D.toSimpleNote": ("RD.toSimpleNote", ["String"], "Doc"),
    "D.toSimpleHint": ("RD.toSimpleHint", ["String"], "Doc"),
    "D.toFancyNote": ("RD.toFancyNote", [("list", "Doc")], "Doc"),
    "D.toFancyHint": ("RD.toFancyHint", [("list", "Doc")], "Doc"),
    "D.fromChars": ("RD.fromChars", ["String"], "Doc"),
    "D.fromName": ("RD.fromChars", ["String"], "Doc"),
    "D.reflowLink": ("RD.reflowLink", ["String", "String", "String"], "Doc"),
    "Code.toSnippet": ("Code.toSnippet", ["Source", "Region", ("maybe", "Region"), SNIPPET], "Doc"),
    "Code.toPair": ("Code.toPair", ["Source", "Region", "Region", PAIR_ONE, PAIR_TWO], "Doc"),
    "Code.whatIsNext": ("Code.whatIsNext", ["Source", "Int", "Int"], "Next"),
    "Code.nextLineStartsWithKeyword": ("Code.nextLineStartsWithKeyword", ["String", "Source", "Int"], ("maybe", POSITION)),
    "Code.nextLineStartsWithCloseCurly": ("Code.nextLineStartsWithCloseCurly", ["Source", "Int"], ("maybe", POSITION)),
    "Name.toChars": (None, ["String"], "String"),
    "ModuleName.toChars": (None, ["String"], "String"),
    "fromIntegral": (None, ["Int"], "Int"),
    "length": ("String.count", ["String"], "Int"),
    "not": ("not", ["Bool"], "Bool"),
    "showHex": ("Help.showHex", ["Int", "String"], "String"),
    "replicate": ("Help.replicate", ["Int", "Char"], "String"),
    "Char.toUpper": ("Help.toUpper", ["Char"], "Char"),
    "Char.toLower": ("Help.toLower", ["Char"], "Char"),
    "GN.typeName": ("Help.typeName", ["E.Suffix"], "String"),
    "otherwise": ("True", [], "Bool"),
    "True": ("True", [], "Bool"),
    "False": ("False", [], "Bool"),
}
for color in ("dullyellow", "cyan", "green", "blue", "red", "yellow", "magenta", "dullred", "dullcyan", "black", "underline"):
    LIBRARY["D." + color] = ("D." + color, ["Doc"], "Doc")

NEXT = {
    "Code.Keyword": Ctor("Code.Keyword", "Next", [("String", "")]),
    "Code.Operator": Ctor("Code.Operator", "Next", [("String", "")]),
    "Code.Other": Ctor("Code.Other", "Next", [(("maybe", "Char"), "")]),
}
for c, names, types in (("Close", ["name", "char"], ["String", "Char"]), ("Upper", ["first", "rest"], ["Char", "String"]),
                        ("Lower", ["first", "name"], ["Char", "String"])):
    NEXT["Code." + c] = Ctor("Code." + c, "Next", list(zip(types, names)))
NEXT["Code.Close"].names = ["name", "char"]
NEXT["Code.Upper"].names = ["first", "rest"]
NEXT["Code.Lower"].names = ["first", "name"]

GENG_KEYWORDS = {"when", "is", "meant", "exposing", "as", "alias", "port", "type", "module", "import", "where", "case", "of",
                 "let", "in", "if", "then", "else", "infix", "effect", "command", "subscription"}


# EMITTING

class Out:
    """An expression's Geng as lines; `atom` when it needs no parentheses
    as an argument."""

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
    """`f a b`, on one line if every part fits on one."""
    parts = [a.arg() for a in args]
    if all(p.one() for p in parts) and f.one() and len(f.lines[0]) + sum(len(p.lines[0]) + 1 for p in parts) < 100:
        return Out([" ".join([f.lines[0]] + [p.lines[0] for p in parts])], atom)
    lines = list(f.lines)
    for p in parts:
        lines += ["    " + ln for ln in p.lines]
    return Out(lines, atom)


def binop(left, op, right):
    # an `if`, a `when` or a `let` takes everything after it, so as an
    # operand it is in parentheses
    l = left.arg() if left.block else left
    r = right.arg() if right.block else right
    if l.one() and r.one() and len(l.lines[0]) + len(r.lines[0]) < 100:
        return Out([f"{l.lines[0]} {op} {r.lines[0]}"], False)
    return Out(l.lines[:-1] + [l.lines[-1]] + ["    " + op + " " + r.lines[0]] + ["    " + ln for ln in r.lines[1:]], False)


def needs_paren_left(o):
    return False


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


class Scope:
    def __init__(self, names, taken):
        self.names, self.taken = names, taken

    def bind(self, name, type_):
        g = name.replace("'", "_p")
        if g in GENG_KEYWORDS:
            g += "_"
        base, k = g, 1
        while g in self.taken:
            k += 1
            g = f"{base}{k}"
        names = dict(self.names)
        names[name] = (g, type_)
        return Scope(names, self.taken | {g}), g


class Gen:
    def __init__(self, ctors, sigs, locals_):
        self.ctors, self.sigs, self.locals = ctors, sigs, locals_

    # constructors

    def ctor(self, name, line):
        if name in self.ctors:
            return self.ctors[name]
        if name in NEXT:
            return NEXT[name]
        fail(line, f"a constructor {name}")

    # expressions: (Out, type), given the type wanted where it is known

    def expr(self, e, want, sc):
        o, t = self.expr_(e, want, sc)
        if t is None:
            return o, want
        if want is not None and not same(want, t):
            if want == "Doc" and t == "String" and e[0] == "str":
                return Out([f"D.text {o.lines[0]}"], False), "Doc"
            fail(e[1], f"a {geng_type(t)} where a {geng_type(want)} is wanted")
        return o, t

    def expr_(self, e, want, sc):
        k = e[0]
        if k == "str":
            if want == ("list", "Char"):
                return flat("[ " + ", ".join(char_literal(c) for c in e[2]) + " ]"), want
            return flat(string_literal(e[2])), "String"
        if k == "chr":
            return flat(char_literal(e[2])), "Char"
        if k == "int":
            return flat(str(e[2])), "Int"
        if k == "var" or k == "con":
            return self.call(e, [], want, sc)
        if k == "app":
            f = e[2]
            if f[0] in ("var", "con"):
                return self.call(f, e[3], want, sc)
            fail(e[1], "an application of an expression")
        if k == "op":
            return self.op(e, want, sc)
        if k == "if":
            c = one_line(self.expr(e[2], "Bool", sc)[0], e[1])
            a, ta = self.expr(e[3], want, sc)
            b, tb = self.expr(e[4], want if want is not None else ta, sc)
            return Out(["if " + c.lines[0] + " then"] + ["    " + ln for ln in a.lines] + ["", "else"]
                       + ["    " + ln for ln in b.lines], False, True), ta
        if k == "case":
            return self.case(e, want, sc)
        if k == "let":
            return self.let(e, want, sc)
        if k == "list":
            if want == "String":
                if len(e[2]) == 1:
                    o, _ = self.expr(e[2][0], "Char", sc)
                    return apply(flat("String.fromChar"), [o]), "String"
                fail(e[1], "a list of characters")
            item = want[1] if isinstance(want, tuple) and want[0] == "list" else None
            outs, ti = [], item
            for x in e[2]:
                o, t = self.expr(x, ti, sc)
                ti = ti or t
                outs.append(o)
            return self.list_out(outs), ("list", ti)
        if k == "tuple":
            if isinstance(want, tuple) and want[0] == "rec":
                names, types = want[1], want[2]
            else:
                names, types = TUPLE_NAMES[: len(e[2])], [None] * len(e[2])
                if isinstance(want, tuple) and want[0] == "tuple":
                    types = want[1]
            if len(names) != len(e[2]):
                fail(e[1], "a tuple of the wrong size")
            outs, ts = [], []
            for n, x, t in zip(names, e[2], types):
                o, tx = self.expr(x, t, sc)
                outs.append((n, o))
                ts.append(tx)
            return self.record_out(outs), (want if isinstance(want, tuple) and want[0] == "rec" else ("tuple", ts))
        fail(e[1], f"an expression {k}")

    def list_out(self, outs):
        if not outs:
            return flat("[]")
        if all(o.one() for o in outs) and sum(len(o.lines[0]) + 2 for o in outs) < 90:
            return flat("[ " + ", ".join(o.lines[0] for o in outs) + " ]")
        lines = []
        for i, o in enumerate(outs):
            lines.append(("[ " if i == 0 else ", ") + o.lines[0])
            lines += ["  " + ln for ln in o.lines[1:]]
        return Out(lines + ["]"], True)

    def record_out(self, fields):
        lines = []
        for i, (n, o) in enumerate(fields):
            lead = ("{ " if i == 0 else ", ") + n + " ="
            if o.one():
                lines.append(lead + " " + o.lines[0])
            else:
                lines.append(lead)
                lines += ["    " + ln for ln in o.lines]
        return Out(lines + ["}"], True)

    def call(self, f, args, want, sc):
        name, line = f[2], f[1]
        # special forms
        if name == "Report.Report":
            if len(args) != 4:
                fail(line, "a Report.Report of other than four arguments")
            title, _ = self.expr(args[0], "String", sc)
            region, _ = self.expr(args[1], "Region", sc)
            self.expr(args[2], ("list", "String"), sc)
            message, _ = self.expr(args[3], "Doc", sc)
            return self.record_out([("title", title), ("region", region), ("message", message)]), "Report"
        if name == "A.Region" and len(args) == 2:
            a, _ = self.expr(args[0], POSITION, sc)
            b, _ = self.expr(args[1], POSITION, sc)
            return self.record_out([("start", a), ("end", b)]), "Region"
        if name == "A.Position" and len(args) == 2:
            a, _ = self.expr(args[0], "Int", sc)
            b, _ = self.expr(args[1], "Int", sc)
            return self.record_out([("row", a), ("col", b)]), POSITION
        if name == "map" and len(args) == 2:
            fn, _ = self.expr(args[0], ("fun", ["Char"], "Char"), sc)
            s, _ = self.expr(args[1], "String", sc)
            return apply(flat("String.map"), [fn, s]), "String"
        if name == "elem" and len(args) == 2:
            x, tx = self.expr(args[0], None, sc)
            xs, _ = self.expr(args[1], ("list", tx), sc)
            return apply(flat("Array.member"), [x, xs]), "Bool"
        if name == "show" and len(args) == 1:
            x, tx = self.expr(args[0], None, sc)
            if tx in ("Int", "Word16"):
                return apply(flat("String.fromInt"), [x]), "String"
            if tx == "Integer":
                return x, "String"
            fail(line, f"show of a {tx}")
        if name == "maybe" and len(args) == 3:
            d, td = self.expr(args[0], want, sc)
            m, tm = self.expr(args[2], None, sc)
            if not (isinstance(tm, tuple) and tm[0] == "maybe"):
                fail(line, "maybe of other than a Maybe")
            fn, _ = self.expr(args[1], ("fun", [tm[1]], td), sc)
            return apply(flat("Maybe.withDefault"), [d, apply(flat("Maybe.map"), [fn, m])]), td
        if name in ("Just", "Nothing"):
            if name == "Nothing" and not args:
                return flat("Nothing"), ("maybe", want[1] if isinstance(want, tuple) and want[0] == "maybe" else None)
            if name == "Just" and len(args) == 1:
                x, tx = self.expr(args[0], want[1] if isinstance(want, tuple) and want[0] == "maybe" else None, sc)
                return apply(flat("Just"), [x]), ("maybe", tx)
            fail(line, "Just or Nothing")
        # a local variable
        if name in sc.names:
            g, t = sc.names[name]
            return self.applied(flat(g), t, args, line, sc)
        # a function of this module
        if name in self.sigs:
            g, t = self.sigs[name]
            return self.applied(flat(g), t, args, line, sc)
        if name in LIBRARY:
            g, ats, rt = LIBRARY[name]
            if g is None:
                if len(args) != 1:
                    fail(line, f"{name} of other than one argument")
                return self.expr(args[0], ats[0], sc)
            t = ("fun", ats, rt) if ats else rt
            if g in ("Help.toUpper", "Help.toLower") and not args:
                return flat(g), t
            return self.applied(flat(g), t, args, line, sc)
        if f[0] == "con":
            c = self.ctor(name, line)
            if len(args) != len(c.types):
                fail(line, f"{name} applied to {len(args)} of its {len(c.types)} fields")
            outs = [self.expr(a, t, sc)[0] for a, t in zip(args, c.types)]
            if not c.types:
                return flat(c.geng), c.type
            if len(c.types) == 1 and not c.names[0]:
                return apply(flat(c.geng), outs), c.type
            if len(c.types) == 1 and c.type in self.locals_types():
                return apply(flat(c.geng), outs), c.type
            return apply(flat(c.geng), [self.record_out(list(zip(c.names, outs)))]), c.type
        fail(line, f"a name {name}")

    def locals_types(self):
        return {"Context", "Node", "PContext", "TContext"}

    def applied(self, f, t, args, line, sc):
        if not args:
            return f, t
        if not (isinstance(t, tuple) and t[0] == "fun"):
            fail(line, f"an application of a {t}")
        ats, rt = t[1], t[2]
        if len(args) > len(ats):
            fail(line, "too many arguments")
        outs = [self.expr(a, at, sc)[0] for a, at in zip(args, ats)]
        rest = ats[len(args):]
        return apply(f, outs), (("fun", rest, rt) if rest else rt)

    def op(self, e, want, sc):
        _, line, op, l, r = e
        if op == "$":
            if l[0] in ("var", "con"):
                return self.call(l, [r], want, sc)
            if l[0] == "app" and l[2][0] in ("var", "con"):
                return self.call(l[2], l[3] + [r], want, sc)
            fail(line, "a $ after other than an application")
        if op == "elem":
            return self.call(("var", line, "elem"), [l, r], want, sc)
        if op == "++":
            t = want if want in ("String", None) else want
            a, ta = self.expr(l, "String" if t in (None, "String") else t, sc)
            b, _ = self.expr(r, ta, sc)
            return binop(a, "++", b), ta
        if op == ":":
            a, _ = self.expr(l, "Char", sc)
            b, _ = self.expr(r, "String", sc)
            return binop(apply(flat("String.fromChar"), [a]), "++", b), "String"
        if op == "<>":
            a, _ = self.expr(l, "Doc", sc)
            b, _ = self.expr(r, "Doc", sc)
            return apply(flat("D.append"), [a, b]), "Doc"
        if op in ("==", "/=", "<", "<=", ">", ">="):
            a, ta = self.expr(l, None, sc)
            b, _ = self.expr(r, ta, sc)
            return binop(a.arg() if not a.one() else a, op, b), "Bool"
        if op in ("&&", "||"):
            a, _ = self.expr(l, "Bool", sc)
            b, _ = self.expr(r, "Bool", sc)
            return binop(paren_if_op(a), op, paren_if_op(b)), "Bool"
        if op in ("+", "-", "*"):
            # Row, Col and Word16 are 16 bits, and their arithmetic wraps
            a, ta = self.expr(l, None, sc)
            b, tb = self.expr(r, None, sc)
            for t in (ta, tb):
                if t not in ("Int", "Word16"):
                    fail(line, f"arithmetic on a {t}")
            text = f"{paren_if_op(a).lines[0]} {op} {paren_if_op(b).lines[0]}"
            if "Word16" in (ta, tb):
                return Out([f"modBy 65536 ({text})"], False), "Word16"
            return Out([text], False), "Int"
        fail(line, f"an operator {op}")

    # case

    def case(self, e, want, sc):
        _, line, scrut, alts = e
        s, ts = self.expr(scrut, None, sc)
        return self.alternatives(s, ts, alts, want, sc, line)

    def alternatives(self, s, ts, alts, want, sc, line):
        branches, result = [], want
        for idx, (_, aline, p, body) in enumerate(alts):
            pat, sc2 = self.pattern(p, ts, sc)
            if isinstance(body, list):
                # guards: each tried in turn, and if none holds, the
                # alternatives after this one
                rest = alts[idx + 1:]
                o, result = self.guards(body, rest, s, ts, result, sc2, aline)
            else:
                o, t = self.expr(body, result, sc2)
                result = result or t
            branches.append((pat, o))
            if p[0] in ("pwild", "pvar") and idx + 1 < len(alts):
                fail(aline, "an alternative after a catch-all")
        lines = ["when " + (s.lines[0] if s.one() else fail(line, "a long scrutinee")) + " is"]
        for i, (pat, o) in enumerate(branches):
            if i:
                lines.append("")
            lines.append("    " + pat + " ->")
            lines += ["        " + ln for ln in o.lines]
        return Out(lines, False, True), result

    def guards(self, guards, rest, s, ts, want, sc, line):
        g, body = guards[0]
        if g == ("var", g[1], "otherwise"):
            return self.expr(body, want, sc)
        c = one_line(self.expr(g, "Bool", sc)[0], line)
        a, ta = self.expr(body, want, sc)
        want = want or ta
        if len(guards) > 1:
            b, _ = self.guards(guards[1:], rest, s, ts, want, sc, line)
        elif rest and rest[0][2][0] == "pwild" and not isinstance(rest[0][3], list):
            b, _ = self.expr(rest[0][3], want, sc)
        elif rest:
            b, _ = self.alternatives(s, ts, rest, want, sc, line)
        else:
            fail(line, "guards that may all fail, with nothing after them")
        return Out(["if " + c.lines[0] + " then"] + ["    " + ln for ln in a.lines] + ["", "else"]
                   + ["    " + ln for ln in b.lines], False, True), want

    def pattern(self, p, t, sc):
        """The Geng pattern for `p` matching a value of type `t`, and the
        scope with its variables."""
        k = p[0]
        if k == "pwild":
            return "_", sc
        if k == "pvar":
            sc2, g = sc.bind(p[2], t)
            return g, sc2
        if k == "plit":
            if p[2] == "str":
                return string_literal(p[3]), sc
            if p[2] == "chr":
                return char_literal(p[3]), sc
            return str(p[3]), sc
        if k == "ptuple":
            if isinstance(t, tuple) and t[0] == "rec":
                names, types = t[1], t[2]
            elif isinstance(t, tuple) and t[0] == "tuple":
                names, types = TUPLE_NAMES[: len(t[1])], t[1]
            else:
                fail(p[1], f"a tuple pattern on a {t}")
            return self.record_pattern(list(zip(names, p[2], types)), sc, p[1])
        if k == "pcon":
            name, args = p[2], p[3]
            if name in ("Just", "Nothing"):
                inner = t[1] if isinstance(t, tuple) and t[0] == "maybe" else None
                if name == "Nothing":
                    return "Nothing", sc
                q, sc2 = self.pattern(args[0], inner, sc)
                return f"Just {self.pat_arg(q)}", sc2
            if name in ("True", "False"):
                return name, sc
            if name == "A.At":
                if t != "Located":
                    fail(p[1], "A.At on other than a located name")
                return self.record_pattern([("region", args[0], "Region"), ("value", args[1], "String")], sc, p[1])
            c = self.ctor(name, p[1])
            if len(args) != len(c.types):
                fail(p[1], f"{name} with {len(args)} of its {len(c.types)} fields")
            if not args:
                return c.geng, sc
            if len(c.types) == 1 and (not c.names[0] or c.type in self.locals_types()):
                q, sc2 = self.pattern(args[0], c.types[0], sc)
                return f"{c.geng} {self.pat_arg(q)}", sc2
            q, sc2 = self.record_pattern(list(zip(c.names, args, c.types)), sc, p[1])
            return f"{c.geng} {q}", sc2
        fail(p[1], f"a pattern {k}")

    def pat_arg(self, q):
        return q if re.fullmatch(r"[\w.]+|\{.*\}|\".*\"|'.*'|\d+", q) else f"({q})"

    def record_pattern(self, fields, sc, line):
        parts = []
        for n, q, t in fields:
            if q[0] == "pwild":
                continue
            g, sc = self.pattern(q, t, sc)
            parts.append(f"{n} = {g}")
        return ("{ " + ", ".join(parts) + " }") if parts else "_", sc

    # let

    def let(self, e, want, sc):
        _, line, binds, body = e
        lines = ["let"]
        for b in binds:
            _, bline, p, args, rhs = b
            if args:
                # a local function: its parameters' types are what its
                # body makes of them
                inner = sc
                params = []
                for a in args:
                    qa, inner = self.pattern(a, None, inner)
                    params.append(self.pat_arg(qa))
                o, rt = self.expr(rhs, None, inner)
                sc, g = sc.bind(p[2], ("fun", [None] * len(args), rt))
                q = " ".join([g] + params)
            else:
                o, t = self.expr(rhs, None, sc)
                q, sc = self.pattern(p, t, sc)
            if o.one():
                lines.append(f"    {q} =")
                lines.append("        " + o.lines[0])
            else:
                lines.append(f"    {q} =")
                lines += ["        " + ln for ln in o.lines]
            lines.append("")
        lines.pop()
        o, t = self.expr(body, want, sc)
        return Out(lines + ["in"] + o.lines, False, True), t


def one_line(o, line):
    """A condition on one line, which `if ... then` needs."""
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
    return o.arg() if re.search(r" (\|\||&&|==|/=|<|>|<=|>=|\+|-|\*|\+\+) ", s) else o


# THE MODULE

def haskell_type(text, locals_, line):
    if text in HASKELL_TYPES:
        return HASKELL_TYPES[text]
    if text in locals_:
        return text
    if text in ERROR_TYPE_NAMES:
        return "E." + RENAME.get(text, text)
    fail(line, f"a type {text}")


ERROR_TYPE_NAMES = set()

HELP = '''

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


def main():
    ctors = error_types()
    for c in ctors.values():
        ERROR_TYPE_NAMES.add(c.type[2:])
    for k, v in RENAME.items():
        if v in ERROR_TYPE_NAMES:
            ERROR_TYPE_NAMES.add(k)
    src = SYNTAX.read_text()
    start = src.index("-- TO REPORT")
    line0 = src[:start].count("\n") + 1
    decls = Parser(lex(src[start:], line0)).decls()

    # this module's own types
    locals_ = {d[2] for d in decls if d[0] == "data"}
    type_out = []
    local_field = {"Node": ("Node", "node"), "Context": ("Context", "context")}
    for d in decls:
        if d[0] != "data":
            continue
        _, line, name, alts = d
        out = []
        for ctor, fs in alts:
            fields = []
            for f in fs:
                if f in local_field:
                    fields.append(local_field[f])
                elif f in FIELD:
                    fields.append(FIELD[f])
                else:
                    fail(line, f"a field {f}")
            c = Ctor(ctor, name, fields)
            ctors[ctor] = c
            if not fields:
                out.append(ctor)
            elif len(fields) == 1:
                out.append(f"{ctor} {geng_type(fields[0][0])}")
                c.names = [""]
            else:
                out.append(f"{ctor} {{ " + ", ".join(f"{n} : {geng_type(t)}" for n, t in zip(c.names, c.types)) + " }")
        type_out.append(f"type {name}\n    = " + "\n    | ".join(out))

    sigs = {}
    for d in decls:
        if d[0] == "sig":
            _, line, name, parts = d
            ts = [haskell_type(p, locals_, line) for p in parts]
            sigs[name] = (name if name not in GENG_KEYWORDS else name + "_", ("fun", ts[:-1], ts[-1]) if len(ts) > 1 else ts[0])
    gen = Gen(ctors, sigs, locals_)
    taken = set(sigs) | {"source"} - {"source"}
    values = []
    for d in decls:
        if d[0] != "def":
            continue
        _, line, name, args, body = d
        if name not in sigs:
            fail(line, f"{name} without a signature")
        g, t = sigs[name]
        sc = Scope({}, set(sigs) | {"D", "RD", "Code", "E", "showHex", "replicate", "toUpper", "toLower", "typeName", "Suggest"})
        ats = t[1] if isinstance(t, tuple) and t[0] == "fun" else []
        if len(args) != len(ats):
            fail(line, f"{name} of {len(args)} arguments where its type has {len(ats)}")
        pats = []
        for a, at in zip(args, ats):
            q, sc = gen.pattern(a, at, sc)
            pats.append(gen.pat_arg(q))
        rt = t[2] if ats else t
        o, _ = gen.expr(body, rt, sc)
        sig = f"{g} : {geng_type(t)}"
        doc = "{-| " + ("The report of a syntax error." if name == "toReport" else "") + " -}\n" if name == "toReport" else ""
        values.append(doc + sig + "\n" + " ".join([g] + pats) + " =\n" + "\n".join("    " + ln if ln else "" for ln in o.lines))

    out = f"""module Geng.Front.Report.Syntax exposing (toReport)

{{-| The reports of the parser's errors, `Reporting/Error/Syntax.hs`'s
`toReport` and everything under it (geng-lang `m4-self-host.md` §SH59).
Generated from the Haskell by `scripts/front-syntax-reports.py`, and not
edited by hand.

@docs toReport

-}}

import Geng.Front.Canonical exposing (Located)
import Geng.Front.Doc as D exposing (Doc)
import Geng.Front.Parser.Error as E
import Geng.Front.Report exposing (Region, Report)
import Geng.Front.Report.Code as Code
import Geng.Front.Report.Doc as RD
import Geng.Front.Report.Suggest as Suggest


""" + "\n\n\n".join(type_out + values) + "\n\n" + HELP.replace("Help.", "")
    out = out.replace("Help.", "")
    Path(sys.argv[1]).write_text(out)
    print(len(values), "functions,", len(type_out), "types")


if __name__ == "__main__":
    try:
        main()
    except Fail as f:
        sys.exit(str(f))
