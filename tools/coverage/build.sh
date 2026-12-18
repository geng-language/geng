#!/usr/bin/env bash
# Build the coverage CLI into ./app (run with `node app <cmd>` or, since it's
# executable, `./app <cmd>`). gren-coverage.js must stay beside it: `join`
# looks for it next to the running program.
#
# Built with this tree's compiler/ (folded in as tools/coverage, releasing.md
# §RL21), as tools/format's build.sh is. It needs `devbox run build` to have
# been run in compiler/.
set -e
cd "$(dirname "$0")"

geng_lang="$(cd ../.. && pwd)"
compiler="$geng_lang/compiler"
if [ ! -f "$compiler/app" ]; then
    echo "build.sh: no Geng front end at $compiler/app; run \`devbox run build\` there" >&2
    exit 1
fi
PATH="$geng_lang/.devbox/nix/profile/default/bin:$PATH" GENG_BIN="$compiler/geng" GENG_STD="${GENG_STD:-$geng_lang/std}" \
    node "$compiler/app" make Main --output=app
chmod +x app
