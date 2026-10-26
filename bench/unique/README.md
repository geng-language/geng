# bench/unique — a builder write taken to be through the only handle

`m4-unique.md` §UQ3's ceiling. `unique.patch` gives the runtime a mode,
`-DGENG_TR_UNIQUE`, in which `tr_push`, `tr_set` and the run writes of D904
write into the buffer the handle owns and answer the same handle: no new
handle, no record, no depth. A pointer buffer the nursery has not got (over
32 KB, or seen by a collection) is copied once a collection, D903's rule
(§UQ5 says what happens without it). **Unsound** wherever an older handle is
used: `geng fmt` parses wrongly under it (§UQ5). Measurement only.

To measure with it:

    git apply bench/unique/unique.patch
    ./harness/native.py --embed
    (cd vendor/gren-lang/compiler && devbox run build)
    # visiterm's probe: GENG_CFLAGS=-DGENG_TR_UNIQUE with its build-hot.sh
    # bench/memory: MEM_VARIANTS=unique ./bench/memory/run.py build
    #               ./bench/memory/run.py time --columns stock,unique

and afterwards `git checkout packages/c-backend/runtime/geng_prim.h`, embed
and build again. The default build is not changed by the patch, only by the
define.

## `inplace.patch` — piece 7's survey (`m4-own.md` §OW34)

`unique.patch` with two more switches, for D916's question:
`-DGENG_TR_NOCOPY` drops the copy once a collection, and
`-DGENG_REMSET_HASH` remembers a slot once between collections by a hash set
at the barrier (`-DGENG_REMSET_DEDUPE`, a sort and merge at each collection,
was slower than either). Applied in place of `unique.patch`, the same way.

- `big/` — a pointer builder of `N` boxes written `K` times with fresh boxes,
  at scattered indices or over a window of `W` (environment variables;
  defaults 262,144, 20,000,000 and `N`). Natively, with the runtime as the
  table in §OW34.2 builds it.
- `jsinplace.py BUILT OUT` — a program built for node with its
  `_ArrayPrim_tr*` functions rewritten to write in place with no record,
  JavaScript's half of the mode. `big/`'s node runs set `N` in the source,
  since node has no `os` package.
- `twice/` — a loop that grows one `Array` version twice, and a pop loop
  that reads both versions it grew: what `Core.Pass.ArrayTransient` gets
  wrong in place (§OW34.4). Built with `GENG_ARRAYTR_CENSUS` it says which
  loops the pass took.
- `order/` — a builder copied, then written, in one `let`, the copy's
  binding read last: `Core.Pass.FloatIn` moves the copy below the write,
  and in place it reads the write (§OW34.4). Built for node; `1 2 3 4` is
  right, `1 7 3 4` is the pass. `GENG_CORE_PASSES` without `floatin` puts
  it right.
