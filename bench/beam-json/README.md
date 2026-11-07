# `Json` on the BEAM

`m2-beam-toptier.md` §TT50. A document shaped like a whiteboard's (20,000
objects, most a stroke's 44 floats, some text with Chinese in it, 9.5 MB),
read and written by `core`'s `Json` on the BEAM and by OTP's `json`.

    ./run.sh [ITEMS] [profile]     the times, and with `profile` tprof's call times
    ./check.sh [DIR]               the decode fast path against the Geng parser
    ./floats.sh [COUNT]            the float rows against core before them

`check.sh` and `floats.sh` build `Bench` twice, with the `erlang` rows and
with `core` as it was before them (`CORE_REF`, default `6dee4df`; the beam
backend does not read `GENG_EXTERN_BODIES`), and hold the answers to each
other: over JSONTestSuite's parsing and transform files and `extra/`
(duplicate keys, the forms of `-0`, overflows, lone surrogates, trailing text, deep nesting), and over a
million floats from random bit patterns, 100,000 decimals and the edges.
Like `bench/json/fast`'s differential (D226), they are run by hand when the
rows change, not by a gate.
