#!/usr/bin/env bash
# The project stage 1 is built from (geng-lang docs/m4-self-host.md §SH79):
# compiler/'s own, with stage1/src in place of browse/ and browse-node/, whose packages stage
# 0's standard library does not have, and with std/compression's sources, which
# it does not have either (§SH84). Its manifest and lock are written from
# compiler/'s, one directory further down, so that neither can fall behind.
#
#   compiler/scripts/stage1.sh [COMPILER]    writes COMPILER/stage1/geng.toml
#                                            and geng.lock
set -euo pipefail
compiler=$(cd "${1:-$(dirname "$(realpath "$0")")/..}" && pwd)
grep -q '^source-directories = .*"browse", "browse-node"' "$compiler/geng.toml" || {
    echo "stage1.sh: $compiler/geng.toml names no \"browse\", \"browse-node\" source directory to replace" >&2
    exit 1
}
sed -e 's#"\.\./#"../../#g' \
    -e '/^source-directories = /{s#"src"#"../src"#;s#"cli"#"../cli"#;s#"node"#"../node"#;s#"browse", "browse-node"#"src"#;s#]$#, "../../std/compression/src"]#;}' \
    "$compiler/geng.toml" > "$compiler/stage1/geng.toml"
sed -e 's#"\.\./#"../../#g' "$compiler/geng.lock" > "$compiler/stage1/geng.lock"
