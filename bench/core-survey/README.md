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

§VA21 (D992) adds the following, against visiterm `13dfbf8`'s probe.

- `costs.py CALLGRIND PROBE N`: a callgrind run made with `--dump-instr=yes`
  of a `--debug-info` build, each instruction charged by its inline chain
  (`addr2line -i`) to a kind: the probe's logic, core's bounds checks,
  ownership checks, barrier, allocation, collection, `memcpy` and the like,
  a primitive's own load or store. `--functions` gives the kinds by probe
  function, `--lines FN SRC` one function by source line. It reads
  `PROBE.native-build/`'s headers for which lines are which, so a hand
  compile of a copied directory wants that name linked to it.
- `variants/v1-extent-let.patch` (`clearRowAt` binds the extent, so that
  D982 makes the `fill` it hands `update` a direct call) and
  `variants/v2-flat-page.patch` on top of it (a page of the `cells` packing
  written straight into a builder of cells and one of lengths).
- `same_value.py BUILD_DIR`: a build's C rewritten so that an in-place
  record update's pointer field, and `tr_set` of a pointer, skip the store
  and barrier when the slot holds the value already (§VA21.1's U3 and U4).
  Recompile as above; `-falign-loops=64` too, since the probe's hot loop
  moves by up to 30% with layout alone.

§VA23 adds, against visiterm `deda87b`'s probe:

- `variants/v3-physical-page.patch`: `pageOut` for the `cells` packing reads
  a page's rows by physical slot, one or two runs of the ring, and takes its
  lengths as a slice of the extents for each run.
- `append_run.py BUILD_DIR`: V3's `--debug-info` build with `physCells`
  rewritten to append a row's run onto the page's builder with no `Array`
  made, the prototype of `Builder.appendSlice` (§VA23.3's question 2).
  Recompile as above.

A ring of 40 pages, §VA23.1's (b), is `ringRows` as `lines + 40 * pageRows +
1` and nothing else.

§VA25 (D997) adds, against visiterm `51a1ec3`'s probe:

- `costs.py ... --checks`: core's bounds checks, the ownership checks,
  allocation and the barrier charged to the probe line each is inlined into
  and the function called there.
- `variants/e1-inline-get.patch` (core: `@inline` on `Builder.get`) and
  `variants/e4-case-of-bound.patch` (the fork, against `b2d66103`:
  `Core.Pass.Inline` folds `let x = e in case x of ...` into `case e of
  ...`). Build the probe with `GENG_CORE` pointed at a patched copy of core,
  and the fork rebuilt with `build_bin.sh`.
- `fused.py BUILD_DIR`: the build's `geng.h` and `geng_prim.h` rewritten so
  that a builder's ownership test is one compare of a key and its room (E3).
  Recompile as above.
- `variants/e2-core-get-at.patch` on top of E1 and
  `variants/e2-probe-get-at.patch`: a refined `Builder.getAt` and an
  unclamped `appendSliceAt` at the probe's five sites. The checker proves
  none of them, so the build takes `GENG_UNCHECKED_REFINEMENTS=1`, and it is a
  bound, not a change.
