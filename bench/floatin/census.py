#!/usr/bin/env python3
"""docs/m3-floatin.md: summarise GENG_FLOATIN_CENSUS files.

    ./census.py FILE...

The prototype (prototype.patch) writes one line per `let` binding it looks at:
module, top-level definition, binding, outcome, and `grows` when the binding's
right-hand side grows an `Array`. A binding the pass moves is looked at again
where it lands, and every program builds `core`, so lines repeat; each is
counted once. Names the compiler makes (`$n4`, `$q12`) and specialization's
copies (`f$s1a2b3c4d`) are folded together.
"""

import collections
import re
import sys

OUTCOMES = [
    # the pass as built (§FI12)
    "moved", "dropped", "refused-log", "refused-logging-global", "refused-function-value", "stays",
    # the prototype (§FI5)
    "dead", "blocked-log", "blocked-logging-global", "blocked-unknown-call",
]


def norm(text: str) -> str:
    return re.sub(r"\$[sqn][0-9a-f]+", "$", text)


def main() -> None:
    final = {}
    for path in sys.argv[1:]:
        for line in open(path):
            parts = line.rstrip("\n").split("\t")
            if len(parts) != 5:
                continue
            m, d, x, outcome, grows = parts
            key = (m, norm(d), norm(x))
            # A binding moved and then looked at again where it landed says
            # "stays" the second time; "moved" is what happened to it.
            if final.get(key, ("", ""))[0] == "moved":
                continue
            final[key] = (outcome, grows)
    by = collections.Counter()
    for (m, d, x), (outcome, grows) in final.items():
        made = "compiler" if x.startswith("$") else "source"
        by[(outcome, made)] += 1
        if grows == "grows":
            by[(outcome, "grows")] += 1
    print(f"{'outcome':26} {'source':>8} {'compiler':>9} {'grows':>6}")
    for o in OUTCOMES:
        print(f"{o:26} {by[(o, 'source')]:8} {by[(o, 'compiler')]:9} {by[(o, 'grows')]:6}")


if __name__ == "__main__":
    main()
