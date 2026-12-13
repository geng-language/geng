#!/usr/bin/env bash
# Print the Core the front end lowers bench/refine/lowered/src/Case.geng to,
# before any pass (m4-refine.md §RF2). Compiles in a scratch workspace with a
# GENG_HOME of its own, cold, so the module is lowered rather than read from a
# cache, and writes the dump beside it as Case.core.
#
#   bench/refine/lowered.sh            # rewrite bench/refine/lowered/Case.core
#   bench/refine/lowered.sh --check    # fail if it would change
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
fork="$repo/vendor/gren-lang/compiler"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/project" "$work/dump" "$work/home"
cp -r "$here/lowered/src" "$work/project/src"
cat > "$work/project/geng.toml" <<EOF
[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "node"

[dependencies]
"github.com/geng-language/node" = "6.1.3 <= v < 7.0.0"

[sources]
"github.com/geng-language/node" = { path = "$repo/vendor/gren-lang/node" }
"github.com/geng-language/web-streams" = { path = "$repo/packages/web-streams" }
"github.com/geng-language/url" = { path = "$repo/packages/url" }
EOF

(cd "$work/project" &&
  GENG_BIN="$fork/geng" GENG_DUMP_IR="$work/dump" GENG_HOME="$work/home" \
    node "$fork/app" make Case --output=/dev/null >/dev/null 2>&1)

if [[ "${1:-}" == "--check" ]]; then
  diff -u "$here/lowered/Case.core" "$work/dump/app.Case.core"
else
  cp "$work/dump/app.Case.core" "$here/lowered/Case.core"
fi
