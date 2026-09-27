# Native backend survey: measurements

The programs behind the M3 (native C) survey. Each directory measures one
question and has its own README with the commands and what was measured.
The C programs are not Geng's code; each is written to the shape
`Generate.LowC` emits today (`.spike-work/out/*/spike.c`, `docs/m1a-c-spike.md`).

| directory | question |
|---|---|
| `spike-boehm/` | the M1a spike's seven programs with `geng_alloc` as the bump arena and as Boehm |
| `alloc-heavy/` | an allocation-heavy Low-shaped program: bump vs `GC_malloc` vs `GC_malloc_atomic`, serial vs parallel marking |
| `deep-stack/` | D19 prototype: a 1 GiB stack, a guard, a SIGSEGV handler on an alternate stack, with Boehm scanning the deep stack |
| `int-ub/` | C's undefined and implementation-defined integer behaviour against `docs/arithmetic.md` A3, A4, A6, A10 |
| `float/` | `strtod` and `LC_NUMERIC`, correct rounding, SSE vs x87, FMA contraction and fdlibm |
| `compile-time/` | gcc and clang on 100k and 1M lines of Low-shaped C, one unit vs 16 in parallel |
| `census/` | what a native target needs to run each corpus case, the primitive table per backend, and every package's host rows |
| `mono/` | what whole-program monomorphization would make of 175 programs' passed Core, keyed by type and by shape |

## Setup

Boehm is not installed system-wide, and the nix store's `boehm-gc-8.2.12` is
linked against nix's glibc 2.42: a program built with the system gcc and glibc
2.39 cannot load it (`version GLIBC_ABI_GNU2_TLS not found`). So:

```bash
bench/native-survey/build-boehm.sh     # Boehm 8.2.12 from the release tarball into .harness-work/boehm (static)
./harness/spike.py                     # the gate; leaves the spike's C in .spike-work/out/
```

Every build and every run is wrapped in
`systemd-run --user --scope -p MemoryMax=8G -q`, and every binary lands under
`.harness-work/native-survey/`.

Measured on 2026-09-27: AMD Ryzen 7 8845HS (8 cores, 16 threads, FMA/AVX2/AVX-512),
Linux 6.8.0-137-generic, glibc 2.39 (Ubuntu 2.39-0ubuntu8.8), gcc 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1), clang 21.0.0 (swiftlang llvm-project
82cdc19f), Boehm GC 8.2.12 built `--enable-threads=posix` (so `PARALLEL_MARK`
and `THREAD_LOCAL_ALLOC`), compiler fork at 92df3d42.
