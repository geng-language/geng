#!/usr/bin/env bash
# Build the front-end bundle `app` — the Gren half of the compiler, which is
# where `geng fmt` lives and what `harness/fmt.py` drives.
#
# It is built by the fork's OWN backend (D134), with the `app` the checkout
# already has, which makes this step a bootstrap: it needs an `app` to build the
# next `app`. A checkout has none, since `app` is built and not kept, so the
# first one comes from `bootstrap.js` (geng-lang releasing.md §RL22.26,
# Dgmk100): a few hundred lines of node that read the manifests, the standard
# library and the sources and hand the backend the command `app make Main`
# would. `harness/bootstrap.py`, in the resolve gate, holds the two commands
# equal. Either way the new bundle then builds itself, with every check, and has
# to agree byte for byte before it is kept.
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

# The first build is the previous `app`'s, and its checkers read Core in the
# format it was built to read, which the new `geng` may have grown past: a new
# field it refuses, a new primitive it does not know (geng-lang
# `m4-refine-wrap.md` §WR14, Dnene64). So it builds with `GENG_BOOTSTRAP`, which
# the binary takes as checked and stages nothing for, when its value is the
# directory the binary is in and the build is run from there (review R13). The
# second build, below, is the new bundle's own, with every check, and must agree
# byte for byte.
#
# With no `app`, `bootstrap.js` makes that first build, as unchecked as the
# other's.
if [ -f app ]; then
  GENG_BOOTSTRAP="$PWD" GENG_BIN="$PWD/geng" node app make Main --output=app.new
else
  echo "build_front_end.sh: no ./app; building the first one with bootstrap.js" >&2
  node bootstrap.js app.new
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
