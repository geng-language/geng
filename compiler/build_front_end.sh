#!/usr/bin/env bash
# Build the command line: `app`, the native program (geng-lang
# `m4-self-host.md` §SH86, §SH89), and `app-node`, the same sources for node.
#
#   ./build_front_end.sh            # by the `app` that is here
#   ./build_front_end.sh --stage0   # by the released compiler, stage 0
#
# It is a bootstrap: a compiler is needed to build the compiler. The `app` of
# the last build makes the new one. Where there is none, or with `--stage0`,
# which is for an `app` that is itself at fault, the first build is a released
# compiler's, installed outside the tree and pinned by `stage0.env` (§SH7,
# Dnene185). The `stage0` gate builds that way each time, so the sources stay
# ones the released compiler can start from. A source tarball
# (`GENG_STAGE0=none`) has neither and is built for node alone; see below.
#
# Either way the new program then builds itself, with every check, and has to
# give itself byte for byte before it is kept.
set -e

cd "$(dirname "$(realpath "$0")")"

from_stage0=
case "${1:-}" in
  --stage0) from_stage0=yes ;;
  "") ;;
  *) echo "usage: build_front_end.sh [--stage0]" >&2; exit 2 ;;
esac

if [ ! -x geng ]; then
  echo "build_front_end.sh: no ./geng — run ./build_dev_bin.sh first" >&2
  exit 1
fi

# The pages of `geng help` are read from help/ when asked for (geng-lang
# `geng-doc.md` §DC19, Dgmk57). The script fails when an error message names a
# hint with no page there, so a dead link cannot ship (Dgmk55), and writes the
# standard packages' names and summaries into src/Help/Standard.geng.
node scripts/help-pages.js

# The standard library, `core` among it, is the geng-lang tree's `std`
# (geng-lang releasing.md §RL15).
export GENG_STD="${GENG_STD:-$(realpath ../std)}"

# A source tarball's build (`release/tree/build.sh`), which has no released
# compiler: `app` is node's, made by the previous `app`, or by `bootstrap.js`
# when there is none (geng-lang releasing.md §RL22.26, Dgmk100). Its checkers
# read Core in the format it was built to read, which the new `geng` may have
# grown past (`m4-refine-wrap.md` §WR14, Dnene64), so it builds with
# `GENG_BOOTSTRAP`, which the binary takes as checked and stages nothing for,
# when its value is the directory the binary is in and the build is run from
# there (review R13).
if [ "${GENG_STAGE0:-}" = none ]; then
  if [ -f app ]; then
    GENG_BOOTSTRAP="$PWD" GENG_BIN="$PWD/geng" node app make Main --output=app.new
  else
    echo "build_front_end.sh: no ./app; building the first one with bootstrap.js" >&2
    node bootstrap.js app.new
  fi
  if ! GENG_BIN="$PWD/geng" node app.new make Main --output=app.check >/dev/null 2>&1; then
    echo "build_front_end.sh: the new app.new cannot build Main; app is unchanged" >&2
    exit 1
  fi
  if ! cmp -s app.new app.check; then
    echo "build_front_end.sh: app.new builds a different bundle than itself; app is unchanged" >&2
    exit 1
  fi
  rm app.check
  if [ -f app ]; then cp app app.prev; fi
  mv app.new app
  exit 0
fi

export GENG_BIN="$PWD/geng"
# The program's C in eight parts: 88 s for 160, and a program 2% slower
# (§SH88). A release is one file.
export GENG_C_PARTS="${GENG_C_PARTS-8}"

# The C compiler is the repository's devbox's, where there is one, since
# compiler/'s own has none; otherwise the one `geng` finds on PATH.
if [ -z "${GENG_CC:-}" ] && [ -x ../.devbox/nix/profile/default/bin/clang ]; then
  export GENG_CC="$(realpath ../.devbox/nix/profile/default)/bin/clang"
fi

native() { (cd native && "../$1" make Main --output="../$2"); }
is_native() { [ -x "$1" ] && [ "$(head -c 4 "$1")" = $'\177ELF' ]; }

rm -f app.new app.check app-node.new app.stage1
if [ -z "$from_stage0" ] && is_native app; then
  builder=app
else
  # Stage 1 is the branch's sources compiled by the released compiler, with
  # its own backend and its own standard library, so `GENG_BIN`, `GENG_STD` and
  # `GENG_HELP` are cleared for it. It runs on node, and is slow: the native
  # program it makes takes minutes.
  stage0=$(../scripts/stage0.sh dir)
  ../scripts/stage0.sh check "$stage0"
  # Stage 0 has no terminal packages, so stage 1 is built from stage1/, the
  # same sources without `geng doc --browse` (§SH79).
  scripts/stage1.sh
  (cd stage1 && env -u GENG_BIN -u GENG_STD -u GENG_HELP -u GENG_BOOTSTRAP -u GENG_C_PARTS \
    "$stage0/bin/geng" make Main --output=../app.stage1)
  builder=app.stage1
fi

if ! native "$builder" app.new; then
  rm -f app.new
  echo "build_front_end.sh: ./$builder cannot build the command line; app is unchanged" >&2
  if [ "$builder" = app ]; then
    echo "If the sources are right and app itself is at fault: ./build_front_end.sh --stage0" >&2
  fi
  exit 1
fi

# A bootstrap is one bad program away from having nothing to build with: an
# `app` that cannot find a manifest cannot build its own fix, and it happened
# once (`docs/m1b-classes.md` §G49.2). So the new program builds itself, with
# its own backend and its own checkers, and that has to be the same program. It
# is not when the backend, a pass or the runtime changed since `app` was
# built: then the one it built is this tree's, and is asked in its turn. Node's
# build is made beside it, from the same sources.
echo "build_front_end.sh: the new program builds itself, and node's build" >&2
native app.new app.check >app.check.log 2>&1 & itself=$!
./app.new make Main --output=app-node.new >app-node.log 2>&1 & nodes=$!
bad=
wait $itself || { bad=yes; tail -c 2000 app.check.log >&2; echo "build_front_end.sh: app.new cannot build itself; app is unchanged" >&2; }
wait $nodes || { bad=yes; tail -c 2000 app-node.log >&2; echo "build_front_end.sh: app.new cannot build the command line for node; app is unchanged" >&2; }
[ -z "$bad" ] || exit 1
if ! cmp -s app.new app.check; then
  echo "build_front_end.sh: its backend is not the one that built it; once more" >&2
  mv app.check app.new
  if ! native app.new app.check >app.check.log 2>&1; then
    tail -c 2000 app.check.log >&2
    echo "build_front_end.sh: the program app.new builds cannot build itself; app is unchanged" >&2
    exit 1
  fi
  if ! cmp -s app.new app.check; then
    echo "build_front_end.sh: app.new builds a different program than itself; app is unchanged" >&2
    exit 1
  fi
  ./app.new make Main --output=app-node.new >app-node.log 2>&1 || { tail -c 2000 app-node.log >&2; exit 1; }
fi
rm -f app.check app.check.log app-node.log app.stage1
if [ -f app ]; then
  cp app app.prev
fi
mv app-node.new app-node
mv app.new app
