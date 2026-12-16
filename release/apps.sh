#!/bin/sh
# The applications, built and tested with a binary tarball's toolchain: puritty
# (native, for Linux and for Windows), the Story Point Saloon (a BEAM server and
# a JavaScript page) and Oh No! Type! (JavaScript). Run after release/gate.sh, on
# the tarball a tag will ship.
#
#   release/apps.sh path/to/geng-VERSION-linux-x64.tar.xz [puritty|saloon|ohnotype ...]
#
# Without names it builds all three. Each application is its committed tree
# (`git archive HEAD` of PURITTY, SALOON and OHNOTYPE, by default ~/prj/<name>),
# built by its own scripts, which run a geng-lang checkout's compiler from
# GENG_LANG. Here GENG_LANG is a stand-in whose compiler/app, compiler/geng,
# compiler/help and std are the tarball's front end, backend, help pages and
# standard library, so every build uses the released toolchain and nothing of
# this tree's. What a machine supplies beside a release comes from this tree's
# devbox, as a user's machine would supply it: Node, clang, mingw-w64 for
# Windows (scripts/windows-toolchain.sh, which reads its devbox.json), Erlang and rebar3 (the saloon's
# devbox). The separate packages are this tree's vendor/ checkouts, where the
# applications' [sources] name them, until they can be fetched by version.
#
# Run it outside the devbox. Each application's lines go to OUT/apps-NAME.log
# (OUT is $GENG_APPS_OUT, or a new directory under $TMPDIR, named at the end);
# the exit status is 1 if anything failed.
set -eu
tarball=$(cd "$(dirname "${1:?the binary tarball}")" && pwd)/$(basename "$1")
shift
here=$(cd "$(dirname "$0")" && pwd)
tree=$(dirname "$here")
name=$(basename "$tarball")
version=${name#geng-}
version=${version%%-linux-*}
apps=${*:-puritty saloon ohnotype}
out=${GENG_APPS_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/geng-apps.XXXXXX")}
mkdir -p "$out"
work=$(mktemp -d "${TMPDIR:-/tmp}/geng-apps-work.XXXXXX")
status=0

# The install, and the stand-in checkout over it. The copies of the
# applications sit beside it as geng-lang's siblings, so a [sources] path
# written ../geng-lang/vendor/... reaches vendor/ through it.
mkdir -p "$work/opt"
tar -xJf "$tarball" -C "$work/opt"
L=$work/opt/geng-$version/lib/geng
[ -x "$L/bin/geng-backend" ] || { echo "apps.sh: $name has no lib/geng/bin/geng-backend" >&2; exit 2; }
G=$work/geng-lang
mkdir -p "$G/compiler"
ln -s "$L/bin/geng.js" "$G/compiler/app"
ln -s "$L/bin/geng-backend" "$G/compiler/geng"
ln -s "$L/help" "$G/compiler/help"
ln -s "$L/std" "$G/std"
ln -s "$tree/.devbox" "$G/.devbox"
ln -s "$tree/scripts" "$G/scripts"
ln -s "$tree/devbox.json" "$G/devbox.json"
ln -s "$tree/devbox.lock" "$G/devbox.lock"
ln -s "$tree/vendor" "$G/vendor"

# What the installed wrapper sets, and a cache of its own
GENG_LANG=$G
GENG_HELP=$L/help
GENG_HOME=$work/home
export GENG_LANG GENG_HELP GENG_HOME

checkout() {
    mkdir -p "$work/$2"
    git -C "$1" archive HEAD | tar -x -C "$work/$2"
    echo "== $2 at $(git -C "$1" rev-parse --short HEAD)$(test -z "$(git -C "$1" status --porcelain)" || echo ", which has changes not committed: they are not built")"
}

# step NAME COMMAND...: runs it in the current directory, keeps its output in
# the log, and says ok or FAIL with its last lines
step() {
    what=$1
    shift
    if "$@" >"$work/step.log" 2>&1; then
        echo "ok    $what"
    else
        echo "FAIL  $what"
        tail -n 15 "$work/step.log" | sed 's/^/        /'
        failed=1
    fi
    cat "$work/step.log" >>"$log.full"
}

for app in $apps; do
    log=$out/apps-$app.log
    failed=0
    : >"$log.full"
    {
        case $app in
        puritty)
            src=${PURITTY:-$HOME/prj/puritty}
            checkout "$src" puritty
            cd "$work/puritty"
            # the X and input-method headers its build takes from its devbox
            ln -s "$src/.devbox" .devbox
            step "the Linux program, app/build.sh" devbox run -- app/build.sh
            step "the Windows program, app/build-windows.sh" app/build-windows.sh
            step "the application's tests, app/tests/run.sh" app/tests/run.sh
            ;;
        saloon)
            src=${SALOON:-$HOME/prj/story-point-saloon}
            checkout "$src" story-point-saloon
            cd "$work/story-point-saloon"
            # rebar3's dependencies, fetched once in the checkout
            [ -d "$src/server/_build" ] && cp -R "$src/server/_build" server/_build
            step "the server, bin/build-server" devbox run -- bin/build-server
            step "the page, bin/build-web" devbox run -- bin/build-web
            step "the shared rules' tests, bin/test" devbox run -- bin/test
            ;;
        ohnotype)
            src=${OHNOTYPE:-$HOME/prj/ohnotype}
            checkout "$src" ohnotype
            cd "$work/ohnotype"
            # the game's tests read build/gen/, which make site writes
            step "the game, make site" make site
            step "the tests, make test" make test
            ;;
        *)
            echo "FAIL  no application called $app"
            failed=1
            ;;
        esac
        cd "$work"
    } >"$log" 2>&1
    cat "$log"
    [ "$failed" = 0 ] || status=1
done

rm -rf "$work"
echo "logs in $out"
exit "$status"
