#!/usr/bin/env python3
"""Write src/Suite.geng from JSONTestSuite's test_parsing directory.

docs/m1b-json.md §O5. Every file a Gren String literal can hold becomes one
row. Three kinds cannot, and are listed on stdout instead of written:

  - a file that is not UTF-8, which no String holds (Bytes.toString refuses it);
  - a file nested more than 1,000 deep, which crashes the prototype's recursive
    parser rather than failing it (§O6), and one crash ends the whole run;
  - a file holding a literal U+FFFF, which compiler#384 turns into a surrogate
    pair when it is written as a Gren escape.

    git clone https://github.com/nst/JSONTestSuite.git suite/JSONTestSuite
    git -C suite/JSONTestSuite checkout 1ef36fa01286573e846ac449e8683f8833c5b26a
    python3 suite/gen.py
"""

import os

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "JSONTestSuite", "test_parsing")


def main():
    rows, skipped = [], []
    for name in sorted(os.listdir(SOURCE)):
        data = open(os.path.join(SOURCE, name), "rb").read()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            skipped.append((name, "not UTF-8"))
            continue
        depth = deepest = 0
        for c in text:
            if c in "[{":
                depth += 1
                deepest = max(deepest, depth)
            elif c in "]}":
                depth -= 1
        if deepest > 1000:
            skipped.append((name, f"nested {deepest} deep"))
            continue
        if "￿" in text:
            skipped.append((name, "literal U+FFFF"))
            continue
        literal = "".join(
            c if 32 <= ord(c) < 127 and c not in '"\\' else "\\u{%04X}" % ord(c)
            for c in text
        )
        rows.append(f'{{ name = "{name}", text = "{literal}" }}')

    with open(os.path.join(HERE, "src", "Suite.geng"), "w") as out:
        out.write("module Suite exposing (cases)\n\n\n")
        out.write("cases : Array { name : String, text : String }\n")
        out.write("cases =\n    [ " + "\n    , ".join(rows) + "\n    ]\n")

    print(f"{len(rows)} files written, {len(skipped)} skipped")
    for name, why in skipped:
        print(f"  {name}: {why}")


if __name__ == "__main__":
    main()
