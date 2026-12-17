#!/bin/sh
# Builds `inflate`: puritty's Vt.Inflate, copied from a puritty checkout
# (PURITTY, ~/prj/puritty by default) with a stub for the one function of
# Vt.Cell it reads, natively with the passes puritty builds with. Extra
# arguments go to `geng make` (--debug-info keeps the C).
set -e
cd "$(dirname "$0")"
R=$(cd ../.. && pwd)
P=${PURITTY:-$HOME/prj/puritty}
cp "$P/vt/src/Vt/Inflate.geng" "$P/vt/src/Vt/Reason.geng" src/Vt/
[ -f frame.z ] || python3 frame.py
C=$R/compiler
PATH=$R/.devbox/nix/profile/default/bin:$PATH \
GENG_BIN=$C/geng GENG_STD=$R/std GENG_CC=$R/.devbox/nix/profile/default/bin/clang NIX_HARDENING_ENABLE= \
GENG_CORE_PASSES=specialize,foldspec,transient,arraypop,mono,inline,float,floatin,mutual,case,tailcall,inplace,drop,appends \
  exec node $C/app make Main --output=inflate "$@"
