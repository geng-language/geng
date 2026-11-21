#!/bin/bash
# bprobe.sh <case-dir> : build src/Main.geng for BEAM, output ./app
set -u
REPO=/home/gram/prj/geng-lang
FORK=$REPO/vendor/gren-lang/compiler
case=$(realpath "$1")
export PATH=$REPO/.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=$FORK/geng GENG_CORE=$REPO/vendor/gren-lang/core GENG_HOME=$(dirname "$(realpath "$0")")/home GENG_DEP_ERRORS=1 NO_COLOR=1
[ "${STRICT:-}" = 1 ] || export GENG_UNCHECKED_REFINEMENTS=1
mkdir -p "$GENG_HOME"
cat > "$case/geng.toml" <<'T'
[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "beam"
target = "beam"

[dependencies]
"github.com/geng-language/beam" = "0.1.0 <= v < 0.2.0"

[sources]
"github.com/geng-language/beam" = { path = "/home/gram/prj/geng-lang/packages/beam" }
T
cd "$case" && rm -rf app app.otp
systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 -- timeout 600 node $FORK/app make Main --output=app ${OPT:-}
echo "exit=$?"
