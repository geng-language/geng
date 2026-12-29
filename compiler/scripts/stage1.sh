#!/usr/bin/env bash
# The project stage 1 is built from (geng-lang docs/m4-self-host.md §SH79):
# compiler/'s own, with stage1/src in place of browse/ and browse-node/, whose
# packages stage 0's standard library does not have, and with
# std/compression's sources, which it does not have either (§SH84). Its
# manifest and lock are written from compiler/'s, one directory further down,
# so that neither can fall behind.
#
# std/format and the command line read what std/compiler and std/compiler-node
# have gained since stage 0, and stage 0 has only core's modules give way to a
# project's own of the same name (§SH93). So copy/ holds src/, std/format's
# sources and those two packages' Compiler modules, with every Compiler module
# named Stage1 in all of them (m6-jvm.md §JV19). No package of internal/ takes
# or gives their types.
#
#   compiler/scripts/stage1.sh [COMPILER]    writes COMPILER/stage1/geng.toml,
#                                            geng.lock and copy/
set -euo pipefail
compiler=$(cd "${1:-$(dirname "$(realpath "$0")")/..}" && pwd)
grep -q '^source-directories = .*"browse", "browse-node"' "$compiler/geng.toml" || {
    echo "stage1.sh: $compiler/geng.toml names no \"browse\", \"browse-node\" source directory to replace" >&2
    exit 1
}
sed -e 's#"\.\./#"../../#g' \
    -e '/^source-directories = /{s#"src"#"copy/src"#;s#"cli"#"../cli"#;s#"node"#"../node"#;s#"browse", "browse-node"#"src"#;s#]$#, "../../std/compression/src", "copy/syntax"]#;s#"../../std/format/src"#"copy/format"#;}' \
    "$compiler/geng.toml" > "$compiler/stage1/geng.toml"
copy=$compiler/stage1/copy
rm -rf "$copy"
mkdir -p "$copy/syntax"
cp -r "$compiler/src" "$copy/src"
cp -r "$compiler/../std/format/src" "$copy/format"
cp -r "$compiler/../std/compiler/src/Compiler" "$copy/syntax/Stage1"
cp "$compiler/../std/compiler-node/src/Compiler/"*.geng "$copy/syntax/Stage1/"
for tree in src format; do
    mv "$copy/$tree/Compiler" "$copy/$tree/Stage1"
done
grep -rlE '\bCompiler\.[A-Z]' "$copy" --include='*.geng' | xargs sed -i -E 's/\bCompiler\.([A-Z])/Stage1.\1/g'
sed -e 's#"\.\./#"../../#g' "$compiler/geng.lock" > "$compiler/stage1/geng.lock"
