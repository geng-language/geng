# Reading a byte

`docs/m3-bytes-access.md`'s measurements. `src/Access.geng` reads bytes
through `Bytes.Decode`, as `core` allows today, and through `Bytes.get`,
`Bytes.slice` and `Bytes.indexOf`, which `core` does not have: they are
`prototype.patch`, over the `bytes_get_u8` and `bytes_slice` primitives every
backend already has, applied to a worktree of `core` at
`.harness-work/core-bytes-access`.

`./run.py` makes the worktree if it is not there, builds the program natively
(clang), for node and for the BEAM with `GENG_CORE` naming it, and prints each
workload's best of seven in milliseconds. Every column has to print the same
check values.
