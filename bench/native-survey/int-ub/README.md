# C integer behaviour against `docs/arithmetic.md`

```bash
bench/native-survey/int-ub/compare.sh    # wrapping styles: machine code, gcc and clang -O2
bench/native-survey/int-ub/trap.sh       # A3/A6 division rows, raw C vs the guarded form
bench/native-survey/int-ub/opbench.sh    # the guards' cost, ns/op, i32 and i64, gcc and clang
```

and, by hand:

```bash
W=.harness-work/native-survey/int-ub
# loop_bench: the one place wrapping changes code (an i32 induction variable)
for cc in gcc clang; do for st in ub uns; do
  systemd-run --user --scope -p MemoryMax=8G -q $cc -std=c11 -O2 -o $W/loop.$cc.$st \
    bench/native-survey/int-ub/loop_bench.c $W/wrap.$cc.$st.o   # the .o files are compare.sh's
  systemd-run --user --scope -p MemoryMax=8G -q $W/loop.$cc.$st; done; done
# UBSan on raw spellings (ubsan.c) and on the spike's own C
gcc -std=c11 -O1 -fsanitize=undefined,float-cast-overflow -o $W/ubsan bench/native-survey/int-ub/ubsan.c
systemd-run --user --scope -p MemoryMax=8G -q $W/ubsan -1 1
systemd-run --user --scope -p MemoryMax=8G -q $W/ubsan 1 32
for d in .spike-work/out/*/; do gcc -std=c11 -O1 -fsanitize=undefined,float-cast-overflow \
  -fno-sanitize-recover=all -I$d -Iharness/spike/kernel -o $W/s $d/spike.c harness/spike/kernel/geng_kernel.c \
  && systemd-run --user --scope -p MemoryMax=8G -q $W/s; done
```

| file | what |
|---|---|
| `wrap.c` | `+ - * negate` at i32/i64 in plain signed C and through the unsigned type; `succ_gt`, `twice_half`, `loop_sum` where the UB is exploitable |
| `trap.c` | raw `/` and `%` from argv, and the spike kernel's `i32_div`/`i32_rem` (plus i64) behind A3's zero rows |
| `opbench.c`, `opbench_ext.c` | 16M operand pairs per variant: raw / prim-guarded / total division and remainder, masked / clamped shifts, inline / out-of-line `i32_add` |
| `ubsan.c` | the raw spellings UBSan objects to |
