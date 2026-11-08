#!/usr/bin/env python3
"""The idioms a proof report would classify, counted from the source text of
each tree (docs/m4-proof-report.md PR3): what is stated (refined signatures and
aliases), what rests on a stated fact (`getProven` reads), and the fallbacks a
reviewer would want pointed at (a `Nothing ->` or `Err ->` branch, a
`Maybe.withDefault`, a crash). Text only: it says how much there is to
classify, not how much is proven, which is the checker's to say (PR4).

    bench/proof-report/census.py
"""
import pathlib, re, collections

HOME = pathlib.Path.home() / "prj"
TREES = {
    "core": HOME / "geng-lang/vendor/gren-lang/core/src",
    "packages": HOME / "geng-lang/packages",
    "gilramir libraries": HOME / "geng-lang/vendor/gilramir",
    "puritty vt": HOME / "puritty/vt/src",
    "puritty app": HOME / "puritty/app/src",
    "compiler front end": HOME / "geng-lang/vendor/gren-lang/compiler/src",
    "compiler-common": HOME / "geng-lang/vendor/gren-lang/compiler-common/src",
}
SKIP = {"tests", "test", ".gren", "gren_packages", "node_modules"}

PATTERNS = {
    "top-level definitions": re.compile(r"^[a-z][A-Za-z0-9_]* :", re.M),
    "refined signatures": re.compile(r"^[a-z][A-Za-z0-9_]* :[^\n]*\bwhere\b", re.M),
    "refined aliases/fields": re.compile(r"^type alias [A-Z]\w*[^\n]*\n?\s*\(\w+ :[^\n]*\bwhere\b|^\s*[,{]\s*\w+ : [^\n]*\bwhere\b", re.M),
    "getProven reads": re.compile(r"\bgetProven\b"),
    "Nothing -> branches": re.compile(r"^\s*Nothing ->", re.M),
    "Err branches": re.compile(r"^\s*Err\b[^\n]*->", re.M),
    "Maybe.withDefault": re.compile(r"\b(Maybe\.)?withDefault\b"),
    "crashes": re.compile(r"\bDebug\.todo\b|\bcrash\b"),
    "Maybe-answering reads": re.compile(r"\b(Array\.(get|first|last|popFirst|popLast)|Dict\.get|Bytes\.get|String\.(popFirst|popLast|toInt))\b"),
}


def files(root):
    for p in root.rglob("*.geng"):
        if not SKIP & set(p.relative_to(root).parts):
            yield p


def main():
    names = list(PATTERNS)
    rows = []
    for tree, root in TREES.items():
        c = collections.Counter()
        lines = 0
        for f in files(root):
            text = f.read_text(errors="replace")
            lines += text.count("\n")
            for name, pat in PATTERNS.items():
                c[name] += len(pat.findall(text))
        rows.append((tree, lines, c))
    print("tree\tlines\t" + "\t".join(names))
    total = collections.Counter()
    for tree, lines, c in rows:
        total.update(c)
        print(f"{tree}\t{lines}\t" + "\t".join(str(c[n]) for n in names))
    print(f"all\t{sum(r[1] for r in rows)}\t" + "\t".join(str(total[n]) for n in names))


if __name__ == "__main__":
    main()
