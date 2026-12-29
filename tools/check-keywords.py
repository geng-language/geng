#!/usr/bin/env python3
"""Fail when a keyword the parser knows is missing from an editor grammar.

The words are the front end's (internal/front's Parser/Variable.geng), those a
name may not be, and every `<word>_` of its Parser/Keyword.geng, less the
retired ones, which the parser reads only to say what to write instead. The grammars are Vim's,
tools/vim/syntax/geng.vim, and the TextMate one, tools/textmate/geng.tmLanguage.json,
which the website copies. The fmt gate runs this as its check 7.

    tools/check-keywords.py
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARSE = HERE.parent / "internal/front/src/Geng/Front/Parser"
RETIRED = {"retiredMoved"}


def parser_words() -> set[str]:
    variable = (PARSE / "Variable.geng").read_text()
    block = re.search(r"^isReservedWord name =\n(.*?)\n        _ ->", variable, re.S | re.M)
    if not block:
        sys.exit("check-keywords.py: no isReservedWord in Parser/Variable.geng")
    words = set(re.findall(r'"([a-z]+)" ->', block.group(1)))
    keyword = (PARSE / "Keyword.geng").read_text()
    names = set(re.findall(r"^([a-z][A-Za-z]*)_ =\n    keyword ", keyword, re.M))
    if not words or not names:
        sys.exit("check-keywords.py: no words in Parser/Variable.geng or Parser/Keyword.geng")
    return words | (names - RETIRED)


def vim_rules() -> str:
    text = (HERE / "vim/syntax/geng.vim").read_text()
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith('"'))


def textmate_rules() -> str:
    found: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key in ("match", "begin", "end") and isinstance(value, str):
                    found.append(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(json.loads((HERE / "textmate/geng.tmLanguage.json").read_text()))
    return "\n".join(found)


def main() -> None:
    words = parser_words()
    failed = False
    for name, rules in [("tools/vim/syntax/geng.vim", vim_rules()),
                        ("tools/textmate/geng.tmLanguage.json", textmate_rules())]:
        # A regular expression's escapes (\zs, \b, \s) hide a word's edge
        rules = re.sub(r"\\[A-Za-z]", " ", rules)
        missing = sorted(w for w in words if not re.search(rf"\b{w}\b", rules))
        if missing:
            print(f"{name} lacks: " + ", ".join(missing), file=sys.stderr)
            failed = True
    if failed:
        sys.exit(1)
    print(f"tools: both editor grammars highlight all {len(words)} of the parser's keywords")


main()
