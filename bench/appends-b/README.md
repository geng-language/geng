# Option B for the appends pass on an empty left (`m4-memory-proofs.md` §MP19)

`runtime.patch` is the prototype §MP19 measured, against
`packages/c-backend/runtime/` at the commit that adds it: an `_u` append
onto an empty left answers the right, unless the right's buffer is an
accumulator's; a buffer an `_u` or `_uu` append makes is marked as an
accumulator's (form `GENG_ARRAY_BUFFER_OWN` for an array, `pad == 1` for a
string's buffer); and only a marked buffer is given back.

It is not applied. To try it:

    git apply bench/appends-b/runtime.patch
    ./harness/native.py --embed
    (cd vendor/gren-lang/compiler && devbox run -- ./build_front_end.sh)

and `git checkout packages/c-backend` and the same two steps to go back.
