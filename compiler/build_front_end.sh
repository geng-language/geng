#!/usr/bin/env bash
# Build the front-end bundle `app` — the Gren half of the compiler, which is
# where `geng fmt` lives and what `harness/fmt.py` drives.
#
# It is a bootstrap: a compiler is needed to build the compiler. On the
# `compiler` branch the first build is a released one, stage 0, installed
# outside the tree and pinned by `stage0.env` (geng-lang `m4-self-host.md`
# §SH7, Dnene185); see below. A source tarball has no stage 0, and its first
# build is the previous `app`, or `bootstrap.js` (geng-lang releasing.md
# §RL22.26, Dgmk100): a few hundred lines of node that read the manifests, the
# standard library and the sources and hand the backend the command `app make
# Main` would. `harness/bootstrap.py`, in the resolve gate, holds the two
# commands equal. Either way the new bundle then builds itself, with every
# check, and has to agree byte for byte before it is kept.
set -e

cd "$(dirname "$(realpath "$0")")"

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

# The first build is stage 0's: the released compiler that `stage0.env` pins,
# with its own backend and its own standard library, so `GENG_BIN`, `GENG_STD`
# and `GENG_HELP` are cleared for it (geng-lang `m4-self-host.md` §SH7, §SH11,
# Dnene185). What it builds is stage 1, the branch's sources compiled by a
# released compiler, and stage 1 builds stage 2, `app.new`, with this tree's
# backend and standard library and every check. Stage 1's checkers are the
# branch's, so they read the Core this tree's backend writes, and the build
# needs no `GENG_BOOTSTRAP`. Stage 2 then builds stage 3, below, and the two
# must agree byte for byte.
#
# `GENG_STAGE0=none` is the build of a source tarball, which has no stage 0
# (`release/tree/build.sh`): the first build is the previous `app`'s, or
# `bootstrap.js`'s when there is none, and builds `app.new` itself. Its
# checkers read Core in the format it was built to read, which the new `geng`
# may have grown past (geng-lang `m4-refine-wrap.md` §WR14, Dnene64), so it
# builds with `GENG_BOOTSTRAP`, which the binary takes as checked and stages
# nothing for, when its value is the directory the binary is in and the build
# is run from there (review R13).
if [ "${GENG_STAGE0:-}" = none ]; then
  if [ -f app ]; then
    GENG_BOOTSTRAP="$PWD" GENG_BIN="$PWD/geng" node app make Main --output=app.new
  else
    echo "build_front_end.sh: no ./app; building the first one with bootstrap.js" >&2
    node bootstrap.js app.new
  fi
else
  stage0=$(../scripts/stage0.sh dir)
  ../scripts/stage0.sh check "$stage0"
  # Stage 0 has no terminal packages, so stage 1 is built from stage1/, the
  # same sources without `geng doc --browse` (geng-lang `m4-self-host.md`
  # §SH79).
  scripts/stage1.sh
  (cd stage1 && env -u GENG_BIN -u GENG_STD -u GENG_HELP -u GENG_BOOTSTRAP \
    "$stage0/bin/geng" make Main --output=../app.stage1)
  if ! GENG_BIN="$PWD/geng" node app.stage1 make Main --output=app.new; then
    rm -f app.stage1 app.new
    echo "build_front_end.sh: stage 1, built by Geng $(cat "$stage0/lib/geng/VERSION"), cannot build Main; app is unchanged" >&2
    exit 1
  fi
  rm app.stage1
fi

# A bootstrap is one bad bundle away from having nothing to build with: an `app`
# that cannot find `gren.json` cannot build its own fix, and it happened once
# (`docs/m1b-classes.md` §G49.2 in geng-lang). So the new bundle has to build
# `Main` itself -- from the artifacts just cached, so this is quick -- and agree
# byte for byte with what the old one built, before it replaces it. This build
# is the checked one: its ownership and refinement checkers are the new ones. The old one,
# if there was one, is kept as `app.prev` either way.
if ! GENG_BIN="$PWD/geng" node app.new make Main --output=app.check >/dev/null 2>&1; then
  echo "build_front_end.sh: the new app.new cannot build Main; app is unchanged" >&2
  exit 1
fi
if ! cmp -s app.new app.check; then
  echo "build_front_end.sh: app.new builds a different bundle than itself; app is unchanged" >&2
  exit 1
fi
rm app.check
if [ -f app ]; then
  cp app app.prev
fi
mv app.new app
