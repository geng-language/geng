#!/usr/bin/env python3
"""Each row's median over the runs `run.sh` wrote, and a check that every run of
a row printed the same check value."""

import collections
import glob
import os
import statistics
import sys

runs = sys.argv[1]
times = collections.defaultdict(list)
checks = collections.defaultdict(set)
for path in sorted(glob.glob(os.path.join(runs, "*.*"))):
    kind = os.path.basename(path).split(".")[0]
    for line in open(path):
        words = line.split()
        if len(words) >= 3 and words[-1] == "ms":
            name = kind + ": " + " ".join(words[:-3])
            checks[name].add(words[-3])
            times[name].append(int(words[-2]))
for name, ms in times.items():
    agree = "" if len(checks[name]) == 1 else "  CHECKS DISAGREE"
    print(f"{name:50} {'/'.join(sorted(checks[name])):>10} median {statistics.median(ms):8.0f}  runs {' '.join(map(str, ms))}{agree}")
