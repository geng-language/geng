#!/usr/bin/env bash
# Runs fma.c under each compiler x language mode x -march x -ffp-contract,
# and shows clang's aarch64 code for the same file (not run: no aarch64 host).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
W=$REPO/.harness-work/native-survey/float
MEM="systemd-run --user --scope -p MemoryMax=8G -q"
mkdir -p "$W"
for cc in gcc clang; do
  for std in gnu17 c11; do
    for march in "" "-march=native" "-march=x86-64-v3"; do
      for fpc in "" "-ffp-contract=off"; do
        $MEM $cc -std=$std -O2 $march $fpc -o "$W/fma" "$HERE/fma.c"
        nfma=$(objdump -d "$W/fma" | grep -c vfmadd || true)
        printf "%-5s -std=%-5s %-17s %-18s fma_insns=%s  %s\n" $cc $std "${march:--}" "${fpc:--}" $nfma "$($MEM "$W/fma" | sed 's/FLT_EVAL.*__FP_FAST_FMA=[a-z]* *//')"
      done
    done
  done
done
echo "== clang --target=aarch64-linux-gnu -O2 -S (fmadd/fmla count per mode)"
for std in gnu17 c11; do for fpc in "" "-ffp-contract=off"; do
  n=$(clang --target=aarch64-linux-gnu -std=$std -O2 $fpc -ffreestanding -S -o - -DAARCH64_ASM_ONLY "$HERE/fma_kernel.c" | grep -c -E "fmadd|fmla" || true)
  echo "  clang -std=$std ${fpc:--}: $n"
done; done
