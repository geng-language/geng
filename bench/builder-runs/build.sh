#!/bin/sh
# Builds the probe natively with devbox's clang, with the passes geng-c's
# target sets, as visiterm's probes/geng/core-ops does.
set -e
cd "$(dirname "$0")"
R=$(cd ../.. && pwd)
C=$R/vendor/gren-lang/compiler
PATH=$R/.devbox/nix/profile/default/bin:$PATH \
GENG_BIN=$C/geng GENG_CORE=$R/vendor/gren-lang/core GENG_CC=$R/.devbox/nix/profile/default/bin/clang NIX_HARDENING_ENABLE= \
GENG_CORE_PASSES=specialize,foldspec,transient,arraypop,mono,inline,float,floatin,mutual,case,tailcall \
  exec node $C/app make Main --output=probe "$@"
