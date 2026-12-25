#!/usr/bin/env python3
"""The version comparison of the front end in Geng held to the binary's, on
pairs of `docs.json` (docs/m4-self-host.md §SH70).

    python3 bench/build/diffs.py [--native] [--pairs N] [--seed N] [--jobs N]

Each documentation `run.py` captured is compared with itself, with the next
one, and with copies of it changed at random: entries dropped, renamed,
copied and put in another order, and a string, a number or a list put where
another of its kind was. The checker's verdicts are made up. The binary
compares them under `GENG_DIFF_DOCS`, the drivers (node's, and with
`--native` the executable too) under `BUILD_MODE=diff`, and the bytes each
writes must be the same: the values the checker is asked
about and the diff, in color, or that the pair is refused.
"""

import argparse
import concurrent.futures
import copy
import json
import os
import random
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CAPTURES = REPO / ".harness-work" / "bench-build" / "captures"
WORK = REPO / ".harness-work" / "bench-build" / "diffs"


def places(value, key="", found=None) -> list:
    """Each place in a documentation: what holds it, where in that, and the
    key it is under, a list's elements with `[]` added."""
    found = [] if found is None else found
    entries = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()
    for at, inner in entries:
        name = at if isinstance(value, dict) else key + "[]"
        found.append((value, at, name))
        places(inner, name, found)
    return found


def changed(rng: random.Random, docs: dict, pool: dict) -> dict:
    """A copy with one to four changes, half of them in one module and some
    of a whole module."""
    new = copy.deepcopy(docs)
    for _ in range(rng.choice((1, 1, 2, 4))):
        if new and rng.random() < 0.08:
            name = rng.choice(sorted(new))
            module = new[name] if rng.random() < 0.5 else new.pop(name)
            if rng.random() < 0.5:
                new[name + "2"] = {**copy.deepcopy(module), "name": name + "2"}
            continue
        found = places([rng.choice(list(new.values()))] if new and rng.random() < 0.5 else list(new.values()))
        if not found:
            break
        # by the kind of place first, so that a rare one is changed as often
        kind = rng.choice(sorted({name for _, _, name in found if name != "comment"}))
        holder, at, name = rng.choice([p for p in found if p[2] == kind])
        what = rng.random()
        if isinstance(holder, list) and what < 0.25:
            del holder[at]
        elif isinstance(holder, list) and what < 0.4 and name != "targets[]":
            twin = copy.deepcopy(holder[at])
            if isinstance(twin, dict) and "name" in twin:
                twin["name"] += "2"
            holder.insert(rng.randrange(len(holder) + 1), twin)
        elif isinstance(holder, list) and what < 0.5:
            rng.shuffle(holder)
        elif isinstance(holder, dict) and what < 0.15 and at not in ("name", "type"):
            del holder[at]
        elif name == "targets[]":
            # a target twice is no documentation the build writes
            holder[at] = rng.choice([t for t in pool[name] if t not in holder] or [holder[at]])
        elif name == "name" and "unions" in holder:
            # no source module's name has an underscore (D171), and the
            # binary's reader of `docs.json` alone does not say so
            holder[at] = rng.choice([n for n in pool[name] if "_" not in n])
        else:
            holder[at] = copy.deepcopy(rng.choice(pool[name]))
    return new


def verdicts(rng: random.Random, docs: dict) -> str:
    """Verdicts for about half the values, some with reasons."""
    lines = []
    for module in docs.values():
        for value in (v for v in module.get("values") or [] if isinstance(v, dict) and isinstance(v.get("name"), str)):
            if rng.random() < 0.5:
                lines.append(f"{module['name']} {value['name']} {rng.choice(('PATCH', 'MINOR', 'MAJOR'))}")
                lines += [f"    A reason of `{value['name']}`, long enough that the text is laid out over more than one line of the terminal." for _ in range(rng.randrange(3))]
    return "".join(line + "\n" for line in lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", action="store_true")
    parser.add_argument("--pairs", type=int, default=3000)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    all_docs = [json.loads(p.read_text()) for p in sorted(CAPTURES.rglob("binary.docs.json"))]
    if not all_docs:
        raise SystemExit("no documentation is captured: run bench/build/run.py first")
    pool: dict = {}
    for docs in all_docs:
        for holder, at, name in places(list(docs.values())):
            pool.setdefault(name, []).append(holder[at])
    # a small documentation more often than a large one, for their speed
    weights = [1 / len(json.dumps(d)) ** 0.5 for d in all_docs]
    pairs = [(d, d) for d in all_docs] + [(d, all_docs[(i + 1) % len(all_docs)]) for i, d in enumerate(all_docs)]
    while len(pairs) < args.pairs:
        docs = rng.choices(all_docs, weights)[0]
        new = changed(rng, docs, pool)
        pairs.append((docs, new) if rng.random() < 0.5 else (new, docs))
    WORK.mkdir(parents=True, exist_ok=True)
    drivers = ["node", "native"] if args.native else ["node"]
    lines = {who: [] for who in ("binary", *drivers)}
    for i, (old, new) in enumerate(pairs):
        for name, text in (("old", json.dumps(old)), ("new", json.dumps(new)), ("verdicts", verdicts(rng, new))):
            (WORK / f"{i}.{name}").write_text(text)
        for who, listed in lines.items():
            listed.append("\t".join(str(WORK / f"{i}.{end}") for end in ("old", "new", "verdicts", who)) + "\n")

    def compare(who: str, part: int) -> None:
        """One process on every `jobs`th pair."""
        listing = WORK / f"{who}.{part}.list"
        listing.write_text("".join(lines[who][part :: args.jobs]))
        program = REPO / "compiler" / "geng" if who == "binary" else WORK.parent / who / "prints"
        env = {"GENG_DIFF_DOCS": str(listing), "BUILD_MODE": "diff", "BUILD_LIST": str(listing)}
        subprocess.run([str(program)], env={**os.environ, **env}, check=True)

    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool_of:
        list(pool_of.map(lambda job: compare(*job), [(who, part) for who in lines for part in range(args.jobs)]))
    kinds: Counter = Counter()
    differ = []
    for i in range(len(pairs)):
        want, *got = ((WORK / f"{i}.{who}").read_bytes() for who in lines)
        said = re.search(rb"^refused|his is a .*?(PATCH|MINOR|MAJOR)", want)
        kinds[(said.group(1) or b"refused").decode() if said else "?"] += 1
        differ += [f"{i}.{who}" for who, theirs in zip(drivers, got) if theirs != want]
    print(f"{len(pairs) * len(drivers) - len(differ)} of {len(pairs) * len(drivers)} comparisons are the binary's: " + ", ".join(f"{n} {k}" for k, n in sorted(kinds.items())))
    for name in differ[:10]:
        print(f"  differs from the binary's: {WORK / name}")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
