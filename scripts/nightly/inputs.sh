#!/usr/bin/env bash
# What the gates read that a checkout does not hold, brought up to date on the
# machine that runs them (harness/README.md, "The nightly machine").
# geng-nightly's setup.sh and its every run call it; each step does nothing when it is done.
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
# forward only, from its own origin and then from each machine this repository
# is fetched from, since a commit here may need one there that origin has not
# got (beelink1's origin is its Windows checkout). A checkout with work in it is
# left as it is, and said.
puritty=${GENG_PURITTY:-$HOME/prj/puritty}
if [ -d "$puritty/.git" ]; then
    if [ -n "$(git -C "$puritty" status --porcelain --untracked-files=no)" ]; then
        echo "inputs.sh: $puritty has changes, so it is left as it is"
    else
        git -C "$puritty" pull --quiet --ff-only || echo "inputs.sh: $puritty could not be moved forward"
        branch=$(git -C "$puritty" symbolic-ref --quiet --short HEAD || true)
        for url in $(git remote | xargs -r -n1 git remote get-url | grep ':prj/geng-lang$' || true); do
            [ -n "$branch" ] || break
            from=${url%geng-lang}puritty
            git -C "$puritty" fetch --quiet "$from" "$branch" 2>/dev/null || continue
            if git -C "$puritty" merge-base --is-ancestor HEAD FETCH_HEAD; then
                git -C "$puritty" merge --quiet --ff-only FETCH_HEAD
            elif ! git -C "$puritty" merge-base --is-ancestor FETCH_HEAD HEAD; then
                echo "inputs.sh: $puritty and $from have diverged on $branch"
            fi
        done
    fi
    git -C "$puritty" log -1 --format="puritty: %h %s"
fi

command -v gcc >/dev/null || echo "inputs.sh: there is no gcc, which native's check of a build without GENG_CC needs, and geng-c-gcc is skipped: sudo apt install gcc"
