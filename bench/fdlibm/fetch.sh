#!/usr/bin/env bash
# fdlibm 5.3, the C that `core`'s port transcribes (`docs/m2-fdlibm.md`), from
# netlib into ./fdlibm. Not committed: it is Sun's, freely distributable, and
# one command away.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$here/fdlibm"
cd "$here/fdlibm"
for f in readme fdlibm.h e_pow.c e_log.c e_log10.c e_atan2.c s_atan.c e_asin.c e_acos.c \
         s_sin.c s_cos.c s_tan.c k_sin.c k_cos.c k_tan.c e_rem_pio2.c k_rem_pio2.c \
         s_scalbn.c s_copysign.c s_floor.c s_fabs.c; do
    [ -f "$f" ] || curl -sfO "https://www.netlib.org/fdlibm/$f"
done
