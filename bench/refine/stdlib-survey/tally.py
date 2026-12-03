"""Counts of docs/stdlib-refinements.md §SR6: each slice's sites by class."""
import csv, collections, pathlib
here = pathlib.Path(__file__).parent
total = collections.Counter()
for name in ["hangil-collab", "puritty-range", "puritty-more"]:
    rows = list(csv.reader(open(here / f"{name}.tsv"), delimiter="\t"))
    c = collections.Counter(r[rows[0].index("class")] for r in rows[1:])
    total += c
    print(f"{name:15} {len(rows) - 1:4}  " + "  ".join(f"{k} {v}" for k, v in sorted(c.items())))
print(f"{'all':15} {sum(total.values()):4}  " + "  ".join(f"{k} {v}" for k, v in sorted(total.items())))
