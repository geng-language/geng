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
