#!/usr/bin/env bash
# The project stage 1 is built from (geng-lang docs/m4-self-host.md §SH79):
# compiler/'s own, with stage1/src in place of browse/ and browse-node/, whose
# packages stage 0's standard library does not have, and with
# std/compression's sources, which it does not have either (§SH84). Its
# manifest and lock are written from compiler/'s, one directory further down,
# so that neither can fall behind.
#
# std/format and the command line read what std/compiler's syntax tree has
# gained since stage 0, and stage 0 has only core's modules give way to a
# project's own of the same name (§SH93). So copy/ holds src/, std/format's
# sources and std/compiler's tree and parser, with Compiler.Ast and
# Compiler.Parse named Stage1.Ast and Stage1.Parse in all of them. No package
# of internal/ takes or gives their types.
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
mkdir -p "$copy/syntax/Compiler"
cp -r "$compiler/src" "$copy/src"
cp -r "$compiler/../std/format/src" "$copy/format"
cp -r "$compiler/../std/compiler/src/Compiler/Ast" "$compiler/../std/compiler/src/Compiler/Parse" "$copy/syntax/Compiler/"
for tree in format syntax; do
    mkdir "$copy/$tree/Stage1"
    mv "$copy/$tree/Compiler/Ast" "$copy/$tree/Compiler/Parse" "$copy/$tree/Stage1/"
done
grep -rlE '\bCompiler\.(Ast|Parse)\b' "$copy" --include='*.geng' | xargs sed -i -E 's/\bCompiler\.(Ast|Parse)\b/Stage1.\1/g'
sed -e 's#"\.\./#"../../#g' "$compiler/geng.lock" > "$compiler/stage1/geng.lock"
