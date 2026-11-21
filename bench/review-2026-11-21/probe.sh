#!/bin/bash
# Usage: probe.sh <case-dir> [home-name]
#   <case-dir> holds src/Main.geng (an application whose root module is Main).
#   Builds it with the fork's `geng make` on node, with the refinement checker's
#   report, errors and solver queries written into <case-dir>:
#     report.txt  one line per goal: proved / inferred / not proved
#     errors.txt  the errors a refused program would get
#     queries.txt the questions put to the solver (if any)
#     out.js      the program; run with: $NODE out.js
#   GENG_UNCHECKED_REFINEMENTS=1 is set so a refused program still builds;
#   pass STRICT=1 in the environment to see the real refusal instead.
#   [home-name] names a private compiler cache; use one name per agent.
set -u
REPO=/home/gram/prj/geng-lang
FORK=$REPO/vendor/gren-lang/compiler
case=$(realpath "$1"); name=${2:-default}
export PATH=$REPO/.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=$FORK/geng GENG_HOME=$(dirname "$(realpath "$0")")/homes/$name GENG_DEP_ERRORS=1 NO_COLOR=1
export GENG_REFINE_REPORT=$case/report.txt GENG_REFINE_ERRORS=$case/errors.txt GENG_REFINE_QUERIES=$case/queries.txt
[ "${STRICT:-}" = 1 ] || export GENG_UNCHECKED_REFINEMENTS=1
mkdir -p "$GENG_HOME"
[ -f "$case/geng.toml" ] || cat > "$case/geng.toml" <<'T'
[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "node"
source-directories = ["src"]

[dependencies]
T
cd "$case" && rm -f report.txt errors.txt queries.txt out.js
systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 -- timeout 600 node $FORK/app make Main --output=out.js
echo "exit=$?"
