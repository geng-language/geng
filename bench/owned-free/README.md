# owned-free: what freeing a resize's dead buffers would buy (m4-free.md)

`core-bench` built with `--debug-info`, so that its C is kept, and the
resize given explicit frees at the point an ownership proof would allow:
after `resizeScreen` calls `rebuild`, when the old screen and the old pages
are read for the last time. `GENG_EXP_FREE` picks what is freed:

- `0`: nothing (the build as it is)
- `1`: the old ring's buffer (`Screen.cells`, a `Builder Int64`, affine)
- `2`: that, and every block of the old pages' `text`, `heads` and `runs`
  that no new page holds (a check at run time, standing in for a proof)

`GENG_EXP_STATS=1` prints what was freed. The check's set is `malloc`ed: in
a static array the nursery scans it as roots, which pins young objects and
changes what is freed (§FR3).

To rebuild (visiterm 2078fc4, geng-lang c3889591):

    cp -r ~/prj/visiterm/harness/bench/{geng.toml,geng.lock,src,build.sh} DIR/
    # in DIR/geng.toml, the visiterm-vt path made absolute
    (cd DIR && ./build.sh --debug-info)
    ./apply.py DIR/core-bench.native-build
    sh DIR/core-bench.native-build/compile.sh DIR/core-bench-exp
    CORE_BENCH_EXP=DIR/core-bench-exp ./matrix.sh long-10000 20

`matrix.sh INPUT N` runs each mode, and each with `GC_DONT_GC=1`, and prints
the median of seven of `core-bench`'s own times, user and system time and
page faults net of the feed (`perf stat` user_time/system_time), and the
full collections. Every mode's dump after `drag 20 80 50` is the same as
mode 0's on all five inputs.

`heap.sh [INPUT]` runs modes 0 and 2, each with and without
`GC_INITIAL_HEAP_SIZE=32M`, eleven runs interleaved (§FR10). It is `bash`
on purpose: `zsh` does not split `$v` into words, so two settings in one
variable become one setting.
