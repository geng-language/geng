# A Slice, measured by hand (m3-pushlast.md §PL12)

Two stand-alone programs, not Geng: what a Go-style slice with D607's claim
rule costs and saves, before anything is built.

    node=.devbox/nix/profile/default/bin/node   # v22.23.2, the sweep's
    systemd-run --user --scope -q -p MemoryMax=4G $node slice.js <mode> <n>
    clang -O2 -o slice slice.c
    systemd-run --user --scope -q -p MemoryMax=4G ./slice <mode> [n]

`slice.js` modes: `concat` (today's `pushLast`), `slice` (the claim rule),
`slice-two` (two pushes onto one version per step, the second kept),
`read-flat` / `read-slice` (element 2 of a million arrays of four, in a random
order, 20 times), `sum-flat` / `sum-slice` (a million elements summed 100
times). `slice.c` modes: `flat-push`, `slice-push`, `slice-two`, `read-flat`,
`read-slice`; it uses `malloc`, not Boehm, so its push times are a layout's,
not Geng's.

## `native/`: the slice built into the runtime (m3-pushlast.md §PL13)

`slice.patch` is `Array` as a slice in `packages/c-backend/runtime`: an exact
array, a view and a growable buffer, `arr_append` writing in place at the
high-water mark and `arr_slice` answering a view, and the nursery taught all
three. It is applied to a copy of each program's runtime and never to the
tree. The emitted C reads arrays only through the runtime's accessors, so
`run.py` compiles each program's own C twice, `control` and `slice`:

    ./native/run.py build [--only self,fmt,probe]
    ./native/run.py time [--runs N] [--only self,fmt]
    ./native/run.py probe [--sizes N,...] [--series S,...] [--limit SECONDS]

`self` and `fmt` are `bench/native-self` and `bench/native-fmt`, as
`bench/memory` builds them; `probe` is the sweep's `array-build` probe beside
`native/src/Shapes.geng` (walks, forks, reads and Elm's `List` as a custom
type) under the sweep's `Main`. Work goes to `.harness-work/pushlast-slice/`.
To run the corpus against it, apply the patch to the runtime,
`./harness/native.py --embed`, and rebuild the fork; then take it back out
the same way.
