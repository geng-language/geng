#!/bin/bash
# b.sh <case-dir> [extra make args]; builds Main to ./out (node exe) and runs it
REPO=/home/gram/prj/geng-lang
FORK=$REPO/vendor/gren-lang/compiler
case=$(realpath "$1"); shift
export PATH=$REPO/.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=$FORK/geng GENG_HOME=${GENG_HOME:-$(dirname "$(realpath "$0")")/../homes/builder} GENG_DEP_ERRORS=1 NO_COLOR=1
cd "$case" && rm -f out
systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 -- timeout 600 node $FORK/app make Main --output=out "$@" 2>&1 | tail -${TAILN:-4}
echo "exit=${PIPESTATUS[0]}"
[ -f out ] && node out
