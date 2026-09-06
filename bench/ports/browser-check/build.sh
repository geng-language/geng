#!/usr/bin/env bash
# Build both bundles for the browser check. Run from this directory.
#
# `Ordering` is a `browser` application: `Platform.worker` from `gren-lang/core`
# and nothing else, so the bundle is an ordinary script and the page needs no
# DOM.
set -euo pipefail
cd "$(dirname "$0")"

REPO=$(cd ../../.. && pwd)
FORK=$REPO/vendor/gren-lang/compiler
DEVBOX=$REPO/.devbox/nix/profile/default/bin

# `gren` and a node new enough for the fork's front end both come from the
# repository's devbox profile.
if [ -d "$DEVBOX" ]; then
  PATH="$DEVBOX:$PATH"
fi

( cd .. && rm -rf .gren && gren make Ordering --output=browser-check/ordering-stock.js )
( cd .. && rm -rf .gren && GREN_BIN=$FORK/gren node $FORK/app make Ordering --output=browser-check/ordering-geng.js )
( cd .. && rm -rf .gren )

echo
echo "built ordering-stock.js and ordering-geng.js"
echo "now: python3 -m http.server 8000   # and open http://localhost:8000/"
