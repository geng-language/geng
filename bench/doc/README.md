# The document library against the Haskell's

`docs/m4-self-host.md` §SH57, Dnene216. The binary writes its reports in
`ansi-wl-pprint` 1.1.1's compatibility module over `prettyprinter` 1.7.2.
`Geng.Front.Doc` (`internal/front`) is that library in Geng, and this bench
holds it to the Haskell one on random documents, before any report is
held to the binary. If a report differs later, the report is at fault.

    bench/doc/run.py [--seed N] [--count N] [--native]

`run.py` makes `--count` random documents (2,000 by default). Each is made
of the combinators `Reporting/Doc.hs` uses, with `group`, `nest` and the
line breaks they are built from, at a random width from 1 to 80. It writes
them as a Haskell program and as a Geng program, under
`.harness-work/bench-doc/{hs,geng}/`.

- **The Haskell program** is compiled with GHC from devbox. It uses the
  very units the compiler's build plan names
  (`compiler/dist-newstyle/cache/plan.json`), from the cabal store.
- **The Geng program** is built on node, or natively under clang with
  `--native`.

Each program prints every document four ways:

| rendering | the binary's | what it holds |
|---|---|---|
| `plain` | `toString`: `renderPretty 1 w (plain d)` | the layout, without styles |
| `ansi` | `toAnsi`: `renderPretty 1 w d`, `renderLazy` | the escape codes, from a reset at each push and pop |
| `json` | `encode`: the text of `renderPretty 1 w d` | the layout with its styles, which keep a line break's indentation that `plain` drops |
| `line` | `toLine`: `renderPretty 1 (maxBound / 2)` | one line |

The two outputs are compared document by document. The run lists how
many differ in each rendering, and the first five documents that differ.
The outputs are kept as `haskell.out` and `geng.out`.

**The strings** (§SH58). The same run holds what the reports' suggestions
and paragraphs are made with. There are as many of each as there are
documents:

- `Geng.Front.Report.Suggest.distance` on pairs of names, most of them
  near misses with a few edits, swaps among them. It is held against
  `edit-distance` 0.2.2.1's `restrictedDamerauLevenshteinDistance` at its
  default costs.
- `Geng.Front.Report.Doc.words` on strings with every kind of space, some
  of which GHC's `isSpace` and Unicode's White_Space disagree on. It is
  held against Haskell's `words`.
- `Suggest.toLower` on every codepoint, against GHC's `toLower`. A
  codepoint the front lowers and GHC's Unicode has not assigned is
  counted apart: it is the difference between the two Unicode versions,
  not between the two mappings.
