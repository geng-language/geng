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
