#!/usr/bin/env bash
# m2-beam-toptier.md §TT16: server_micro (or MOD, call_loops say) against the Geng build with patches
# applied, each a change to the runtime or to the emitted code priced one at a
# time, as §TT10.3 hand-edited perf_fib.erl. The patches are cumulative, in the
# order given, and are applied to copies: the build itself is not touched.
#
#   ./variant.sh [PATCH ...]        (names in variants/, without .diff)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
TOOLS="${TOOLS:-$HOME/prj/beam-experiment/.devbox/nix/profile/default/bin}"
export PATH="$TOOLS:$PATH"
src="$here/../geng/lib.otp/src"
work="$here/variant-work"
rm -rf "$work"; mkdir -p "$work/src" "$work/ebin"
cp -r "$src/." "$work/src/"
for p in "$@"; do
  patch -s -d "$work/src" -p1 < "$here/variants/$p.diff"
done
changed=$(cd "$work/src" && for f in $(find . -name '*.erl'); do cmp -s "$f" "$src/$f" || echo "$f"; done)
for f in $changed; do erlc -o "$work/ebin" "$work/src/$f"; done
echo "variant: ${*:-none} (recompiled: $(echo $changed | tr '\n' ' '))"
mod="${MOD:-server_micro}"
mkdir -p "$here/ebin"; erlc -o "$here/ebin" "$here/$mod.erl" "$here/server_parts.erl"
cd "$here/.."
# -pa reverses its list, so the variant goes in a flag of its own, last.
exec erl -noshell ${ERL_FLAGS_EXTRA:-} -pa driver-ebin micro/ebin erlang/ebin geng/lib.otp/ebin -pa "$work/ebin" \
  -s "$mod" main ${ROWS:-}
