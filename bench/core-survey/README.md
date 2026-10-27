# bench/core-survey — where visiterm's core spends its time

`docs/m4-visiterm.md` §VA15: the builder probe (visiterm
`probes/geng/core`, `Hot.geng`) on the runtime that writes builders in place
(D976), its time sorted into the core's parts, and three fixes measured.

- `ops.py DIR [N]` writes inputs of one operation repeated (a `\r`, a line
  feed that scrolls, a one-character print, a cursor move, an SGR, an
  80-column line). `perf stat -e instructions:u` on each, or callgrind on a
  small `N`, divided by `N`, prices the operation; sampled profiles skid on
  this code, and callgrind's counts are what §VA15 quotes.
- `variants/` are patches against visiterm `0d7b6df`'s probe:
  `p1-params.patch` (a CSI's parameters in one `Builder`), `p2-recycle.patch`
  on top of it (a scrolled-away row cleared in place and reused), and
  `p3-width-table.patch` (`Width.width` from a 2-bit table below U+20000).
  Apply in a copy of the probe and build it with its `build-hot.sh`.
- `inplace_records.py PROGRAM_C OUT_C` rewrites a `--debug-info` build's
  `program.c` (in `<output>.native-build/`) so that the `Term` and `Screen`
  records are updated in place, the ceiling of a compiler that trusted the
  ownership checker's proof that an affine record is used once. **Unsound**:
  D933 lets a plain field be read after its record was moved, and three
  inputs' checksums differ. Recompile the directory's C as
  `Terminal.Native.compile` does (`-std=c11 -O2 -ffp-contract=off
  -fno-fast-math -fstack-clash-protection`, the Boehm include directories,
  `program.c geng.c geng_rt.c boehm/gc.o`, `core`'s and `os`'s `src/Ext/*.c`,
  `-lpthread -lm`).

§VA16 adds the following; P1 and P3 are in the probe itself since D979.

- `variants/d14-off.patch`, against the fork's `packages/c-backend`: no
  group of mutually tail-calling functions trampolined (D14), so that a
  sibling tail call is a plain C call. Measurement only.
- `inplace_sites.py PROGRAM_C OUT_C SITES`: `inplace_records.py` at chosen
  sites, how §VA16.4 found the one update whose old record is read after
  it.
- `pauses.py FILE`: a `GENG_GC_PAUSES` file (D899) summed up, as §VA16.2's
  table is.

§VA18 (D989) makes the patch's question moot under clang, where a group's
tail calls are `musttail` calls; `-DGENG_NO_MUSTTAIL` in `GENG_CFLAGS`
builds the trampoline form instead, which is how §VA18 measured it.

§VA19 adds `variants/f1-clear-extent.patch` (a row cleared only to its
extent) and `variants/f2-reuse-row.patch` on top of it (a region scroll on
the alternate screen reuses the row it drops), against visiterm `183a04b`'s
probe.
