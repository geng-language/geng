# owned-pages: what holding visiterm's pages affinely refuses (m4-owned-pages.md)

`census.sh DIR` copies visiterm's `vt` and `harness/bench` into DIR, applies
`affine-page.diff`, and builds `core-bench` with the ownership checker on
(D963). The diff adds one field to `Page`, `own : Builder UInt8`, set to
`Builder.empty 0` wherever a page is made. The builder makes a page affine
(D921, D922) and changes nothing a page holds, so every refusal is a place
that copies, splits or keeps a page (§OP3).

`refusals.txt` is the build's output against visiterm 60a4d07, geng-lang
83114c9a and the compiler 60bf73b8: 16 refusals, in `Vt.Pages`, `Vt.Recut`
and `Vt.Resize`.
