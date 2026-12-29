#!/usr/bin/env python3
"""Generate internal/front's `Geng.Front.Parser.Error` from the Haskell's
`Reporting/Error/Syntax.hs`: every data type the parser's errors are made
of, and GHC's derived `Show` of each (docs/m4-self-host.md §SH54,
Dnene213).

    scripts/front-syntax-errors.py internal/front/src/Geng/Front/Parser/Error.geng

then format it, as every module of the tree is formatted."""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "compiler/compiler/src/Reporting/Error/Syntax.hs").read_text()
sym = (ROOT / "compiler/compiler/src/Parse/Symbol.hs").read_text()
num = (ROOT / "compiler/compiler/src/Gren/Number.hs").read_text()

start = src.index("-- ALL SYNTAX ERRORS")
end = src.index("-- TO REPORT")
blocks = re.findall(r"^data (\w+)\n(.*?)\n  deriving \(Show\)", src[start:end], re.S | re.M)
blocks.append(re.search(r"^data (BadOperator)\n(.*?)\n  deriving \(Show\)", sym, re.S | re.M).groups())
blocks.append(re.search(r"^data (Suffix)\n(.*?)\n  deriving \(Eq, Show\)", num, re.S | re.M).groups())

# Geng names for types that would collide with core's.
RENAME = {"Array": "EArray", "String": "EString", "Char": "EChar", "Error": "Error"}
TYPES = {name for name, _ in blocks}


def gtype(name):
    return RENAME.get(name, name)


def toks(s):
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c.isspace():
            i += 1
            continue
        if c in "([":
            depth = 0
            j = i
            while True:
                if s[j] in "([":
                    depth += 1
                if s[j] in ")]":
                    depth -= 1
                j += 1
                if depth == 0:
                    break
            out.append(s[i:j])
            i = j
        else:
            j = i
            while j < len(s) and not s[j].isspace():
                j += 1
            out.append(s[i:j])
            i = j
    return out


FIELD = {
    "Row": ("Int", "S.int", "row"),
    "Col": ("Int", "S.int", "col"),
    "Word16": ("Int", "S.int", "width"),
    "Int": ("Int", "S.int", "int"),
    "Integer": ("String", "S.text", "int"),
    "Name.Name": ("String", "S.utf8", "name"),
    "ModuleName.Raw": ("String", "S.utf8", "name"),
    "(A.Located ModuleName.Raw)": ("Located String", "locatedName", "located"),
    "[Char.Char]": ("String", "S.haskellString", "text"),
    "GN.Suffix": ("Suffix", "showSuffix", "suffix"),
}

types_out = []
shows_out = []
curried_out = []
curried_names = []
KEYWORDS = {"if", "then", "else", "when", "is", "meant", "let", "in", "type", "module", "where", "import", "exposing", "as", "alias", "infix", "port", "case", "of"}
for name, body in blocks:
    body = re.sub(r"--[^\n]*", "", body)
    alts = [a.strip() for a in re.split(r"\n\s*[=|]\s", "\n" + body) if a.strip()]
    g = gtype(name)
    ctors = []
    cases = []
    for a in alts:
        t = toks(a)
        ctor, fs = t[0], t[1:]
        fields = []
        for f in fs:
            if f in FIELD:
                fields.append(FIELD[f])
            elif f in TYPES:
                fields.append((gtype(f), "show" + gtype(f), "problem"))
            else:
                sys.exit(f"unknown field {f} in {name}.{ctor}")
        if not fields:
            ctors.append(ctor)
            cases.append(f'        {ctor} ->\n            S.constructor "{ctor}" []')
        elif len(fields) == 1:
            ty = fields[0][0]
            ctors.append(f"{ctor} {'(' + ty + ')' if ' ' in ty else ty}")
            cases.append(f'        {ctor} a ->\n            S.constructor "{ctor}" [ {fields[0][1]} a ]')
        else:
            seen = {}
            names = []
            for ty, sh, fn in fields:
                seen[fn] = seen.get(fn, 0) + 1
            count = {}
            for ty, sh, fn in fields:
                if seen[fn] > 1:
                    count[fn] = count.get(fn, 0) + 1
                    names.append(f"{fn}{count[fn]}")
                else:
                    names.append(fn)
            rec = ", ".join(f"{n} : {ty}" for n, (ty, _, _) in zip(names, fields))
            ctors.append(f"{ctor} {{ {rec} }}")
            args = ", ".join(f"{sh} r.{n}" for n, (_, sh, _) in zip(names, fields))
            cases.append(f'        {ctor} r ->\n            S.constructor "{ctor}" [ {args} ]')
            fn = ctor[0].lower() + ctor[1:]
            if fn in KEYWORDS:
                fn += "_"
            params = " ".join(names)
            sig = " -> ".join(("(" + ty + ")" if " " in ty else ty) for ty, _, _ in fields)
            body = ", ".join(f"{n} = {n}" for n in names)
            curried_names.append(fn)
            curried_out.append(f"{{-| `{ctor}`, curried. -}}\n{fn} : {sig} -> {g}\n{fn} {params} =\n    {ctor} {{ {body} }}")
    types_out.append(f"{{-| `{name}`. -}}\ntype {g}\n    = " + "\n    | ".join(ctors))
    shows_out.append(
        f"{{-| -}}\nshow{g} : {g} -> S.Shows\nshow{g} e =\n    when e is\n" + "\n\n".join(cases)
    )

names = [gtype(n) for n, _ in blocks]
exposing = ",\n    ".join([f"{n}(..)" for n in names] + [f"show{n}" for n in names] + curried_names)
out = f"""module Geng.Front.Parser.Error exposing
    ( {exposing}
    )

{{-| The parser's errors, `Reporting/Error/Syntax.hs`'s data types (and
`Parse.Symbol.BadOperator`, `Gren.Number.Suffix`), with GHC's derived
`Show` of each, as the binary's `GENG_DUMP_SYNTAX` writes them (geng-lang
`m4-self-host.md` §SH54, Dnene213). Generated from the Haskell by
`scripts/front-syntax-errors.py`, and not edited by hand; a
constructor of more than one field takes a record, its fields named for
their types, and has a curried function, its name the constructor's
lowercased (with `_` after a keyword), to pass where the Haskell passes
the constructor. `Array`, `String` and `Char` are `EArray`, `EString` and
`EChar`, which `show` does not say.

@docs {", ".join(names)}
@docs {", ".join("show" + n for n in names)}
@docs {", ".join(curried_names)}

-}}

import Geng.Front.Canonical exposing (Located)
import Geng.Front.Canonical.Show as CShow
import Geng.Front.Show as S


""" + "\n\n\n".join(types_out) + "\n\n\n" + "\n\n\n".join(shows_out) + "\n\n\n" + "\n\n\n".join(curried_out) + """


locatedName : Located String -> S.Shows
locatedName =
    CShow.locatedName
"""
out = out.replace("show{g}", "show")
pass
Path(sys.argv[1]).write_text(out)
print(len(blocks), "types", sum(len(re.split(r"\n\s*[=|]\s", "\n" + b)) - 1 for _, b in blocks), "constructors")
