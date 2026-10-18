# The formatter on many comments

`docs/m3-comments.md`. `shapes.py` writes a module with one comment on each of
N items, one function per shape (§CM1's table); `run.py build` builds
`bench/native-fmt`'s native and node drivers over the vendored checkouts, and
`run.py run` formats each shape at each size, natively under `perf stat`, each
run in a scope capped at 4 GB.

    ./run.py build
    ./run.py run --shapes body,lst --sizes 1000,4000,16000 --targets native,node
