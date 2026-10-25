#!/bin/sh
# Builds the probe for node, with the passes geng-hs ships with.
set -e
cd "$(dirname "$0")"
# The probes are the native build's, copied, since a link is not followed.
cp ../src/Probes.geng src/Probes.geng
R=$(cd ../../.. && pwd)
C=$R/vendor/gren-lang/compiler
PATH=$R/.devbox/nix/profile/default/bin:$PATH GENG_BIN=$C/geng GENG_CORE=$R/vendor/gren-lang/core \
  exec node $C/app make Main --output=probe "$@"
