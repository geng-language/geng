# Third-party notices

Geng is built on other people's work. Its compiler and its standard library
began as Gren's, and Gren's as Elm's; much of what Geng is, it has because
Evan Czaplicki and Robin Heggelund Hansen and the many Elm and Gren
contributors made it first. Geng's own changes are Gilbert Ramirez's,
under the BSD 3-Clause License, as theirs are (`LICENSE`).

This file says what comes from elsewhere, and `LICENSES/` holds each
licence as its project gives it. An install carries both in `lib/geng/`, and
every standard package carries its own `LICENSE`. `scripts/notices.py` checks
that nothing is left out (`docs/releasing.md` §RL22.25).

## The language, the compiler and the standard library

| work | by | what of it is in Geng | licence |
|---|---|---|---|
| [Elm](https://elm-lang.org) | Evan Czaplicki | the compiler's Haskell, `core`, `browser`, `url` and the package model, through Gren | BSD 3-Clause (`LICENSE`, `compiler/LICENSE`) |
| [Gren](https://gren-lang.org) | the Gren contributors | the compiler (`compiler/`), its front end (`compiler-node`, `compiler`), and `core`, `node`, `browser`, `url`, `web-streams`, `test-runner-node` | BSD 3-Clause (`LICENSE`, `compiler/LICENSE`, each package's `LICENSE`) |
| [elm-test](https://github.com/elm-explorations/test), through Gren's `test` | the elm-test contributors | `test`'s fuzzers, expectations and runner | BSD 3-Clause (`std/test/LICENSE`) |
| Gren's `compiler-node` `Cli` library, through gren-argparse | the Gren contributors | `argparse` and its runners | BSD 3-Clause (`std/argparse*/LICENSE`) |

## Ported into `core`

| work | by | where | licence (`LICENSES/`) |
|---|---|---|---|
| [Ryu](https://github.com/ulfjack/ryu) | Ulf Adams | `String.Ryu`, transcribed from `d2s.c` and `f2s.c`: the shortest digits of a `Float` | Apache-2.0 or BSL-1.0, the user's choice; Geng takes it under the Boost Software License 1.0 (`Ryu-BSL-1.0.txt`) |
| [fdlibm](https://www.netlib.org/fdlibm/) 5.3 | Sun Microsystems | `Math.Fdlibm` and `Basics`' `pow`, from its C: the transcendental functions | Sun's notice (`fdlibm.txt`) |
| [Unicode Character Database](https://www.unicode.org/ucd/) 18.0.0 | Unicode, Inc. | `Unicode.Tables`, `std/unicode`'s `Unicode.Width.Table`, `Unicode.Category.Table`, `Unicode.Script`, `Unicode.Script.Table`, `Unicode.Normalize.Table` and `Unicode.Case.Table`, and the identifier letters of `Compiler.Parse.Letters` and the backend's `Parse.Letters`, generated from it by `scripts/unicode-tables.py` | Unicode License v3 (`Unicode-3.0.txt`) |

```paths
std/core/src/String/Ryu.geng            Ryu-BSL-1.0.txt
std/core/src/Math/Fdlibm.geng           fdlibm.txt
std/core/src/Basics.geng                fdlibm.txt
std/core/src/Unicode/Tables.geng        Unicode-3.0.txt
std/unicode/src/Unicode/Width/Table.geng  Unicode-3.0.txt
std/unicode/src/Unicode/Category/Table.geng  Unicode-3.0.txt
std/unicode/src/Unicode/Script.geng  Unicode-3.0.txt
std/unicode/src/Unicode/Script/Table.geng  Unicode-3.0.txt
std/unicode/src/Unicode/Normalize/Table.geng  Unicode-3.0.txt
std/unicode/src/Unicode/Case/Table.geng  Unicode-3.0.txt
std/compiler/src/Compiler/Parse/Letters.geng  Unicode-3.0.txt
compiler/compiler/src/Parse/Letters.hs  Unicode-3.0.txt
internal/c-backend/boehm/LICENSE        Boehm-GC.txt
```

## In native programs

| work | by | what of it | licence (`LICENSES/`) |
|---|---|---|---|
| [Boehm-Demers-Weiser garbage collector](https://github.com/ivmai/bdwgc) 8.2.12 | Hans-J. Boehm, Alan J. Demers, Xerox, Silicon Graphics, HP and others | the collector, unmodified (`internal/c-backend/boehm/`): the front end carries its source with its licence first, and every native program Geng builds links it | its own (`Boehm-GC.txt`) |

Its licence asks that its notices be kept on every copy. A native program you
give to others carries the collector, so give its notice with the program.

## In the backend, `geng-backend`

The backend is written in Haskell and built with
[GHC](https://www.haskell.org/ghc/). It links GHC's runtime and libraries and
the Hackage packages below, each listed at the version linked; their licences
are in `LICENSES/haskell/`. The table is written by `scripts/notices.py
--update` from the backend's build plan.

<!-- haskell:begin -->
| package | version | licence | `LICENSES/` |
|---|---|---|---|
| ansi-terminal | 1.1.5 | BSD3 | `haskell/ansi-terminal.txt` (Hackage) |
| ansi-terminal-types | 1.1.3 | BSD3 | `haskell/ansi-terminal-types.txt` (Hackage) |
| ansi-wl-pprint | 1.1.1 | BSD3 | `haskell/ansi-wl-pprint.txt` (Hackage) |
| array | 0.5.8.0 | BSD3 | `haskell/array.txt` (ships with GHC 9.10.3) |
| base | 4.20.2.0 | BSD-3-Clause | `haskell/base.txt` (ships with GHC 9.10.3) |
| base64-bytestring | 1.2.1.0 | BSD3 | `haskell/base64-bytestring.txt` (Hackage) |
| binary | 0.8.9.3 | BSD-3-Clause | `haskell/binary.txt` (Hackage) |
| bytestring | 0.11.5.4 | BSD3 | `haskell/bytestring.txt` (Hackage) |
| colour | 2.3.7 | MIT | `haskell/colour.txt` (Hackage) |
| containers | 0.6.8 | BSD3 | `haskell/containers.txt` (Hackage) |
| cryptohash-sha256 | 0.11.102.1 | BSD3 | `haskell/cryptohash-sha256.txt` (Hackage) |
| deepseq | 1.5.0.0 | BSD3 | `haskell/deepseq.txt` (ships with GHC 9.10.3) |
| directory | 1.3.11.0 | BSD-3-Clause | `haskell/directory.txt` (Hackage) |
| edit-distance | 0.2.2.1 | BSD3 | `haskell/edit-distance.txt` (Hackage) |
| exceptions | 0.10.9 | BSD3 | `haskell/exceptions.txt` (ships with GHC 9.10.3) |
| file-io | 0.2.0 | BSD-3-Clause | `haskell/file-io.txt` (Hackage) |
| filepath | 1.5.5.0 | BSD-3-Clause | `haskell/filepath.txt` (Hackage) |
| ghc-bignum | 1.3 | BSD3 | `haskell/ghc-bignum.txt` (ships with GHC 9.10.3) |
| ghc-boot-th | 9.10.3 | BSD3 | `haskell/ghc-boot-th.txt` (ships with GHC 9.10.3) |
| ghc-internal | 9.1003.0 | BSD-3-Clause | `haskell/ghc-internal.txt` (ships with GHC 9.10.3) |
| ghc-prim | 0.12.0 | BSD-3-Clause | `haskell/ghc-prim.txt` (ships with GHC 9.10.3) |
| hashable | 1.5.1.0 | BSD-3-Clause | `haskell/hashable.txt` (Hackage) |
| indexed-traversable | 0.1.5 | BSD2 | `haskell/indexed-traversable.txt` (Hackage) |
| integer-logarithms | 1.0.5 | MIT | `haskell/integer-logarithms.txt` (Hackage) |
| mtl | 2.3.1 | BSD-3-Clause | `haskell/mtl.txt` (ships with GHC 9.10.3) |
| os-string | 2.0.11 | BSD-3-Clause | `haskell/os-string.txt` (Hackage) |
| pretty | 1.1.3.6 | BSD3 | `haskell/pretty.txt` (ships with GHC 9.10.3) |
| prettyprinter | 1.7.2 | BSD2 | `haskell/prettyprinter.txt` (Hackage) |
| prettyprinter-ansi-terminal | 1.1.4 | BSD2 | `haskell/prettyprinter-ansi-terminal.txt` (Hackage) |
| prettyprinter-compat-ansi-wl-pprint | 1.1.1 | BSD2 | `haskell/prettyprinter-compat-ansi-wl-pprint.txt` (Hackage) |
| primitive | 0.9.1.0 | BSD3 | `haskell/primitive.txt` (Hackage) |
| process | 1.6.30.0 | BSD-3-Clause | `haskell/process.txt` (Hackage) |
| random | 1.3.1 | BSD3 | `haskell/random.txt` (Hackage) |
| raw-strings-qq | 1.1 | BSD3 | `haskell/raw-strings-qq.txt` (Hackage) |
| rts | 1.0.2 | BSD-3-Clause | `haskell/rts.txt` (GHC 9.10.3's) |
| scientific | 0.3.8.1 | BSD3 | `haskell/scientific.txt` (Hackage) |
| splitmix | 0.1.3.2 | BSD-3-Clause | `haskell/splitmix.txt` (Hackage) |
| stm | 2.5.3.1 | BSD3 | `haskell/stm.txt` (ships with GHC 9.10.3) |
| system-cxx-std-lib | 1.0 | — | no code: how GHC links libstdc++ (below) |
| template-haskell | 2.22.0.0 | BSD3 | `haskell/template-haskell.txt` (ships with GHC 9.10.3) |
| text | 2.1.4 | BSD-2-Clause | `haskell/text.txt` (Hackage) |
| time | 1.12.2 | BSD-2-Clause | `haskell/time.txt` (ships with GHC 9.10.3) |
| transformers | 0.6.1.1 | BSD3 | `haskell/transformers.txt` (ships with GHC 9.10.3) |
| unix | 2.8.8.0 | BSD3 | `haskell/unix.txt` (Hackage) |
| utf8-string | 1.0.2 | BSD3 | `haskell/utf8-string.txt` (Hackage) |
| vector | 0.13.2.0 | BSD-3-Clause | `haskell/vector.txt` (Hackage) |
| vector-stream | 0.1.0.1 | BSD3 | `haskell/vector-stream.txt` (Hackage) |
<!-- haskell:end -->

## Linked from your system, not shipped

The backend loads these from the system it runs on, and no Geng install
carries them:

| library | licence |
|---|---|
| [GMP](https://gmplib.org), GHC's `Integer` | LGPL-3.0-or-later or GPL-2.0-or-later (`LGPL-3.0.txt`, `GPL-3.0.txt`) |
| the GNU C library | LGPL-2.1-or-later |
| libstdc++ and libgcc_s | GPL-3.0 with the GCC Runtime Library Exception |
