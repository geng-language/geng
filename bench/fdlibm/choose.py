# §FD14: from each input's edges (branches-trace.c), a small set of inputs per
# function that takes every edge any input takes -- greedy set cover, which is
# not the smallest set but is within a log factor of it -- then gcov -b over
# the chosen inputs alone, against gcov -b over every input. Writes
# work/branches/chosen.<fn> and prints the table §FD14 quotes.
import json, os, struct, subprocess, sys

work, w = sys.argv[1], sys.argv[2]
UNARY = ["sin", "cos", "tan", "atan", "asin", "acos", "log", "log10"]
BINARY = ["pow", "atan2"]


def hexd(x):
    return "%016x" % struct.unpack("<Q", struct.pack("<d", x))[0]


# Edges no random draw is likely to reach: each side of fdlibm's thresholds,
# the three medium-reduction iterations near multiples of pi/2, and pow's
# integer and odd-integer exponents. Added to runtimes.sh's inputs, not instead.
EDGE = [0.0, -0.0, 1.0, -1.0, 0.5, -0.5, 2.0, 0.975, -0.975, 0.4375, 0.6744, 0.78125, 0.3,
        2.0 ** -27, 2.0 ** -28, 2.0 ** -29, 2.0 ** -57, 2.0 ** 66, 2.4375, 1.1875,
        1.5707963267948966, 3.141592653589793, 4.71238898038469, 6.283185307179586,
        1.5707963267948966 * 2 ** 19, 1.5707963267948966 * 2 ** 20, 1e22, 1e300,
        5e-324, 2.2250738585072014e-308, 1.7976931348623157e308,
        float("inf"), float("-inf"), float("nan")]
EDGE += [k * 1.5707963267948966 for k in range(1, 40)]
EDGE += [-e for e in EDGE]


def edges_of(fn, inputs):
    out = subprocess.run([os.path.join(w, "trace", "trace"), fn], input="\n".join(inputs) + "\n",
                         capture_output=True, text=True, check=True).stdout
    arity = 2 if fn in BINARY else 1
    rows = []
    for line in out.splitlines():
        parts = line.split()
        rows.append((" ".join(parts[:arity]), frozenset(parts[arity:])))
    return rows


def choose(rows):
    # dedupe by path first: most inputs share one
    by_path = {}
    for inp, es in rows:
        by_path.setdefault(es, inp)
    left = set().union(*by_path)
    chosen = []
    paths = list(by_path.items())
    while left:
        es, inp = max(paths, key=lambda p: len(p[0] & left))
        chosen.append(inp)
        left -= es
    return chosen, len(by_path)


def gcov(fn, inputs):
    g = os.path.join(w, "gcov")
    for f in os.listdir(g):
        if f.endswith(".gcda"):
            os.remove(os.path.join(g, f))
    subprocess.run([os.path.join(g, "driver"), fn], input="\n".join(inputs) + "\n",
                   capture_output=True, text=True, check=True)
    js = subprocess.run(["gcov", "-b", "-j", "-t"] + [f for f in os.listdir(g) if f.endswith(".gcda")],
                        cwd=g, capture_output=True, text=True).stdout
    taken, total = set(), set()
    for doc in js.splitlines():
        if not doc.startswith("{"):
            continue
        for f in json.loads(doc)["files"]:
            for ln in f["lines"]:
                for k, br in enumerate(ln.get("branches", [])):
                    key = (f["file"], ln["line_number"], k)
                    if ln["count"] > 0:
                        total.add(key)
                    if br["count"] > 0:
                        taken.add(key)
    return taken, total


print("| function | inputs | distinct paths | chosen | branches taken by all inputs | by the chosen |")
print("|---|---|---|---|---|---|")
for fn in UNARY + BINARY:
    if fn in BINARY:
        base = open(os.path.join(work, "binary.txt")).read().split("\n")
        # §FD13's pairs aimed at pow's edges
        if fn == "pow":
            base += open(os.path.join(work, "powedges.txt")).read().split("\n")
        extra = [hexd(x) + " " + hexd(y) for x in EDGE[:30] for y in EDGE[:30]]
    else:
        base = open(os.path.join(work, "unary.txt")).read().split("\n")
        # §FD12's inputs aimed at the argument reduction
        if fn in ("sin", "cos", "tan"):
            base += open(os.path.join(work, "reduction.txt")).read().split("\n")
        extra = [hexd(x) for x in EDGE]
    inputs = [l for l in base if l.strip()] + extra
    rows = edges_of(fn, inputs)
    chosen, paths = choose(rows)
    all_taken, _ = gcov(fn, inputs)
    chosen_taken, _ = gcov(fn, chosen)
    open(os.path.join(w, "chosen." + fn), "w").write("\n".join(chosen) + "\n")
    missing = sorted(all_taken - chosen_taken)
    print(f"| `{fn}` | {len(inputs)} | {paths} | {len(chosen)} | {len(all_taken)} | {len(chosen_taken)}{' MISSING ' + str(missing[:3]) if missing else ''} |")
