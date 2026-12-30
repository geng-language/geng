#!/usr/bin/env bash
# What the gates read that a checkout does not hold, brought up to date on the
# machine that runs them (harness/README.md, "The nightly machine"). setup.sh
# and every nightly run call it; each step does nothing when it is done.
#
#   scripts/nightly/inputs.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
repo=$PWD

# toml-test's corpus, which toml's and civil-time's suites read.
git submodule --quiet update --init

# The suites with packages from npm, and toml-test's own runner, by Go.
for d in std/compiler-node/integration-tests std/node/integration-tests/websocket; do
    [ -d "$d/node_modules" ] || devbox run -- sh -c "cd '$repo/$d' && npm ci --silent"
done
version=$(sed -n 's/^VERSION=//p' std/toml/toml-test/conformance.sh)
[ -x std/toml/toml-test/.bin/toml-test ] ||
    GOBIN=$repo/std/toml/toml-test/.bin go install "github.com/toml-lang/toml-test/v2/cmd/toml-test@$version"

# puritty, whose vt the terminal suites build: the branch it is on, moved
# forward only. A checkout with work in it is left as it is, and said.
puritty=${GENG_PURITTY:-$HOME/prj/puritty}
if [ -d "$puritty/.git" ]; then
    if [ -n "$(git -C "$puritty" status --porcelain --untracked-files=no)" ]; then
        echo "inputs.sh: $puritty has changes, so it is left as it is"
    else
        git -C "$puritty" pull --quiet --ff-only || echo "inputs.sh: $puritty could not be moved forward"
    fi
    git -C "$puritty" log -1 --format="puritty: %h %s"
fi

command -v gcc >/dev/null || echo "inputs.sh: there is no gcc, which native's check of a build without GENG_CC needs, and geng-c-gcc is skipped: sudo apt install gcc"
