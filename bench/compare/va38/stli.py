"""m4-visiterm.md §VA38: a program's store-to-load conflicts by function and
source line, summed over eight prime sample periods, each sample weighted by
its period. One fixed period aliases with an input this regular: the split
by function moved from 64% `ground` at 1499 to 20% at 1009, its total the
same. Zen's `ls_bad_status2.stli_other`; the sample lands a few
instructions past the load.

python3 -I stli.py PROG INPUT LINES"""
import collections, os, subprocess, sys, tempfile

prog, input_, lines = sys.argv[1], sys.argv[2], int(sys.argv[3])
periods = [401, 503, 613, 727, 839, 953, 1061, 1193]
by_fn, by_line, total = collections.Counter(), collections.Counter(), 0
with tempfile.TemporaryDirectory() as d:
    data = os.path.join(d, "perf.data")
    for c in periods:
        subprocess.run(["perf", "record", "-q", "-o", data, "-e", "ls_bad_status2.stli_other:u",
                        "-c", str(c), "--", prog, input_],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out = subprocess.run(["perf", "script", "-i", data, "-F", "period,ip,sym,srcline"],
                             check=True, capture_output=True, text=True).stdout.split("\n")
        i = 0
        while i < len(out):
            f = out[i].split()
            if len(f) >= 2 and f[0].isdigit():
                w, sym = int(f[0]), (f[2].split("+")[0] if len(f) > 2 else "?")
                src = out[i + 1].strip() if i + 1 < len(out) else ""
                if src.split(":")[0].endswith((".geng", ".h", ".c")):
                    i += 1
                else:
                    src = "?"
                by_fn[sym] += w
                by_line[sym, src] += w
                total += w
            i += 1
print(f"{total / len(periods) / lines:.3f} a line")
for k, v in by_fn.most_common(10):
    print(f"{100 * v / total:5.1f}%  {k}")
print()
for (sym, src), v in by_line.most_common(25):
    print(f"{100 * v / total:5.1f}%  {sym}  {src}")
