#!/usr/bin/env python3
"""classify.py: self's Dict/Set update bytes (census2/self/outers.txt) by the
reason each site's loop does or does not qualify under D518's rule. The
mapping from site to reason is by hand, from reading the source and the
post-pass Core; see report.md."""
import re, collections
A = "A qualifies as compiled (tail loop, dict used once per iteration)"
B = "B Array.foldl/Dict.foldl lambda: qualifies only if the fold were specialized on its lambda"
C = "C the update is Set.union/fromArray/diff: a second closure-called fold inside"
D = "D dict inside a record accumulator (and a closure-called fold)"
E = "E old version used after the update, or captured, or no loop"
F = "F collectComponents: call before update, and union folds seen into the fresh set"
byline = {
 "Link.geng:632": F, "Link.geng:503": E, "Link.geng:606": E, "Link.geng:649": A, "Decode.geng:740": A,
 "Print.geng:358": E,
 "Link.geng:167": D, "Link.geng:168": D, "Link.geng:169": D,
 "Link.geng:399": B, "Link.geng:407": B, "Link.geng:416": B, "Link.geng:421": B, "Link.geng:424": B,
 "Link.geng:540": B, "Link.geng:545": B, "Link.geng:549": B, "Link.geng:703": B, "Link.geng:727": B, "Link.geng:733": B,
 "Low.geng:375": B, "Low.geng:388": B, "Low.geng:390": B, "Low.geng:438": B, "Low.geng:439": B,
 "Low.geng:672": B, "Low.geng:2669": B, "Low.geng:2812": B, "Low.geng:2861": B, "Low.geng:2872": B,
 "Low.geng:2012": B, "Low.geng:2013": B, "Low.geng:2152": B, "Print.geng:384": B, "Print.geng:394": B, "Print.geng:399": B,
 "Env.geng:96": B, "Dict.geng:722": B,
 "Link.geng:392": C, "Link.geng:436": C, "Link.geng:462": C, "Link.geng:498": C, "program.c:33039": C,
 "Low.geng:2710": C, "Low.geng:2760": C, "Low.geng:2766": C, "Low.geng:2784": C, "Low.geng:2787": C, "Low.geng:2790": C,
 "Low.geng:1992": C, "Dict.geng:649": C, "Low.geng:?": C, "program.c:?": C,
 "Print.geng:?": D,
}
byfn852 = {"lowerLet": E, "bindAll": D, "lower__": D, "join__": D, "armOf": E, "letRec": D}
tot = collections.defaultdict(int); rows = collections.defaultdict(int); unknown = collections.defaultdict(int)
lines = open("census2/self/outers.txt").read().splitlines()
alloc_total = int(re.search(r"of ([\d,]+)", lines[1]).group(1).replace(",", ""))
dict_total = int(re.search(r"bytes ([\d,]+)", lines[1]).group(1).replace(",", ""))
for l in lines[2:]:
    parts = l.split()
    b = int(parts[2].replace(",", "")); loc = parts[4].split("/")[-1]; fn = parts[-1]
    if "non-update" in l:
        tot["(non-update: keys/values)"] += b; continue
    if loc.startswith("Print.geng:") and loc not in byline and "collect" in fn:
        cat = D
    elif loc == "Low.geng:852":
        cat = next((v for k, v in byfn852.items() if k in fn), None)
    else:
        cat = byline.get(loc)
    if cat is None:
        unknown[(loc, fn)] += b; cat = "? unclassified"
    tot[cat] += b
print(f"self Dict/Set bytes {dict_total:,} ({dict_total / alloc_total:.2%} of {alloc_total:,})")
for k, v in sorted(tot.items()):
    print(f"{v:>12,}  {v / dict_total:6.1%} of Dict bytes  {v / alloc_total:6.2%} of all  {k}")
for k, v in sorted(unknown.items(), key=lambda x: -x[1]):
    print("  unclassified", v, k)
