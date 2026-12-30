#!/usr/bin/env bash
# Set up the machine that runs the nightly gates (harness/README.md, "The
# nightly machine"): run there, once, and again whenever it is safe to. A
# checkout is cloned from the first source, not from GitHub, so that what is
# tested is what was committed on the machines where the work is done, pushed
# or not. Everything else the gates read is brought from that machine too.
#
#   scripts/nightly/setup.sh [SOURCE...]     # default: gmktec7 nene
#
# Each SOURCE is an ssh host with this repository at ~/prj/geng-lang; it
# becomes a remote of the same name. No step needs root, except the system
# libraries Playwright's browsers need, which this prints the command for.
set -euo pipefail

sources=("$@")
[ $# -gt 0 ] || sources=(gmktec7 nene)
first=${sources[0]}
repo=$HOME/prj/geng-lang
export PATH=$HOME/bin:$HOME/.nix-profile/bin:$PATH

step() { printf '\n== %s\n' "$*"; }

step "the checkout"
if [ ! -d "$repo/.git" ]; then
    mkdir -p "$(dirname "$repo")"
    git clone --origin "$first" "$first:prj/geng-lang" "$repo"
fi
cd "$repo"
for s in "${sources[@]}"; do
    git remote get-url "$s" >/dev/null 2>&1 || git remote add "$s" "$s:prj/geng-lang"
    git fetch --quiet "$s" main
done
git checkout --quiet --detach "$first/main"

step "vendor/, from $first (its folded copies left out)"
rsync -a --delete --exclude='*.folded' --exclude='.harness-work' "$first:prj/geng-lang/vendor/" vendor/

step "Go, from $first's /opt/go"
mkdir -p "$HOME/opt" "$HOME/bin"
rsync -a --delete "$first:/opt/go/" "$HOME/opt/go/"
ln -sfn "$HOME/opt/go/bin/go" "$HOME/bin/go"
go version

step "stage 0, the released Geng the compiler is first built by, from GitHub"
# shellcheck source=../../compiler/stage0.env
. compiler/stage0.env
mkdir -p "$HOME/opt"
export GENG_STAGE0=$HOME/opt/geng-$STAGE0_VERSION
scripts/stage0.sh fetch

step "the devbox"
devbox install
(cd compiler && devbox install && devbox run build)

step "what the suites read beside the checkout"
scripts/nightly/inputs.sh

step "the Windows cross toolchain"
devbox run -- scripts/windows-toolchain.sh >/dev/null

step "Playwright's browsers"
# `devbox run` runs in the devbox's own directory, so each command goes there itself.
devbox run -- sh -c 'cd harness/browser-runner && npm ci --silent && npx playwright install chromium firefox webkit'
echo "If the browser gate cannot start a browser, its system libraries are missing; run once, as a user who may:"
echo "  cd $repo && sudo env PATH=\"\$PATH\" \$(devbox run -- which npx) --prefix harness/browser-runner playwright install-deps"

step "done"
echo "now: scripts/nightly/loop.sh (or the scheduled task that starts it)"
