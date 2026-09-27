# Floats: parsing, printing, and what the C compiler may do to them

```bash
# a de_DE locale without root: localedef into a directory and point LOCPATH at it
mkdir -p .harness-work/native-survey/locale
localedef -i de_DE -f UTF-8 .harness-work/native-survey/locale/de_DE.UTF-8
W=.harness-work/native-survey/float; mkdir -p $W
gcc -std=c11 -O2 -o $W/locale bench/native-survey/float/locale.c
for m in none env env-l; do LOCPATH=.harness-work/native-survey/locale LC_ALL=de_DE.UTF-8 \
  systemd-run --user --scope -p MemoryMax=8G -q $W/locale $m; done

gcc -std=c11 -O2 -o $W/parse bench/native-survey/float/parse.c
systemd-run --user --scope -p MemoryMax=8G -q python3 bench/native-survey/float/parse_check.py $W/parse 200000

bench/native-survey/float/fma.sh          # a*b+c: gcc/clang x gnu17/c11 x -march x -ffp-contract
bench/fdlibm/fetch.sh && python3 bench/fdlibm/inputs.py bench/fdlibm/work
bench/native-survey/float/fdlibm-fma.sh   # fdlibm 5.3 under those flags vs its reference build
```

| file | what |
|---|---|
| `locale.c` | `strtod`/`snprintf` with no `setlocale`, with `setlocale(LC_ALL, "")`, and with `strtod_l`/`uselocale` on a `"C"` handle |
| `parse.c`, `parse_check.py` | glibc `strtod` against Python's correctly rounded `float()` on hard cases, 200k random decimals and 50k exact midpoints |
| `fma.c`, `fma_kernel.c`, `fma.sh` | whether `a*b+c` is fused, written directly, through static inline `geng_prim_f64_*`, and across two statements; `fma_kernel.c` is the same without stdio for `clang --target=aarch64-linux-gnu -S` |
| `fdlibm-fma.sh` | `bench/fdlibm`'s fdlibm 5.3 and driver, built seven ways, against the `-O0 -ffp-contract=off` build §FD2 held to `StrictMath` |
