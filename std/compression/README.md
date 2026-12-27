# compression

gzip, zlib and deflate, from bytes to bytes, on every target.

This is a standard package. It ships with the compiler, so a manifest never
lists it: a module that imports `Compression` reaches it.

It is written in Geng and links nothing. `tests/` holds its own suite, and
`tests/zlib/run.py` holds it to zlib, both ways, on node and natively.
`docs/m4-self-host.md` §SH84 in geng-lang is the design.
