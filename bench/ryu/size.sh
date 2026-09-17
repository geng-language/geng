#!/usr/bin/env bash
# §Y16.5 -- what printing a float costs at the link, and which tables each
# program carries. Build the three programs first (README).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
printf '%-14s %9s %9s  %s\n' program bytes gzipped tables
for m in Hello PrintFloat PrintFloat32; do
    f="$here/$m.js"
    tables=$({ grep -o 'String\$Ryu\$Tables\$[a-zA-Z0-9]*' "$f" || true; } | sort -u | sed 's/.*\$//' | tr '\n' ' ')
    printf '%-14s %9s %9s  %s\n' "$m" "$(stat -c%s "$f")" "$(gzip -c "$f" | wc -c)" "${tables:-none}"
done
python3 - "$here/PrintFloat.js" <<'PY'
import re, sys
src = open(sys.argv[1]).read()
total = 0
for name in ["pow5Lo", "pow5Hi", "pow5InvLo", "pow5InvHi"]:
    m = re.search(r"\$core\$\$String\$Ryu\$Tables\$" + name + r"\s*=\s*", src)
    if not m:
        continue
    i = src.index("[", m.end())
    depth, j = 0, src.index("[", m.end())
    while True:
        if src[j] == "[":
            depth += 1
        elif src[j] == "]":
            depth -= 1
            if depth == 0:
                break
        j += 1
    print(f"  {name:10} {j - i + 1:>7} bytes, {src[i:j].count('n,') + 1:>4} entries")
    total += j - i + 1
print(f"  {'tables':10} {total:>7} bytes")
PY
