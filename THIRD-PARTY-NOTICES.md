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
| [Elm](https://elm-lang.org) | Evan Czaplicki | the compiler, `core`, `browser`, `url` and the package model, through Gren | BSD 3-Clause (`LICENSE`, `compiler/LICENSE`) |
| [Gren](https://gren-lang.org) | the Gren contributors | the compiler (`compiler/`), its front end (`compiler-node`, `compiler`), and `core`, `node`, `browser`, `url`, `web-streams`, `test-runner-node` | BSD 3-Clause (`LICENSE`, `compiler/LICENSE`, each package's `LICENSE`) |
| [elm-test](https://github.com/elm-explorations/test), through Gren's `test` | the elm-test contributors | `test`'s fuzzers, expectations and runner | BSD 3-Clause (`std/test/LICENSE`) |
| Gren's `compiler-node` `Cli` library, through gren-argparse | the Gren contributors | `argparse` and its runners | BSD 3-Clause (`std/argparse*/LICENSE`) |

## Ported into `core`

| work | by | where | licence (`LICENSES/`) |
|---|---|---|---|
| [Ryu](https://github.com/ulfjack/ryu) | Ulf Adams | `String.Ryu`, transcribed from `d2s.c` and `f2s.c`: the shortest digits of a `Float` | Apache-2.0 or BSL-1.0, the user's choice; Geng takes it under the Boost Software License 1.0 (`Ryu-BSL-1.0.txt`) |
| [fdlibm](https://www.netlib.org/fdlibm/) 5.3 | Sun Microsystems | `Math.Fdlibm` and `Basics`' `pow`, from its C: the transcendental functions | Sun's notice (`fdlibm.txt`) |
| [Unicode Character Database](https://www.unicode.org/ucd/) 18.0.0 | Unicode, Inc. | `Unicode.Tables`, `std/unicode`'s `Unicode.Width.Table`, `Unicode.Category.Table`, `Unicode.Script`, `Unicode.Script.Table`, `Unicode.Normalize.Table` and `Unicode.Case.Table`, and the identifier letters of `Compiler.Parse.Letters` and `Geng.Front.Parser.Letters`, generated from it by `scripts/unicode-tables.py` | Unicode License v3 (`Unicode-3.0.txt`) |

## Ported into the compiler

The compiler was written in Haskell before it was written in Geng, and these
modules do step for step what a library it used did.

| work | by | where | licence (`LICENSES/`) |
|---|---|---|---|
| [containers](https://hackage.haskell.org/package/containers) 0.6.8 | the University of Glasgow and others | `Data.Graph`'s strongly connected components, in `Geng.Front.Graph` and `Geng.Pass.Mutual` | BSD 3-Clause (`containers.txt`) |
| [prettyprinter](https://hackage.haskell.org/package/prettyprinter) 1.7.2, its `prettyprinter-ansi-terminal` 1.1.4 and `prettyprinter-compat-ansi-wl-pprint` 1.1.1 | Daan Leijen, Max Bolingbroke and David Luposchainsky | the document and its layout, in `Geng.Front.Doc` | BSD 2-Clause (`prettyprinter.txt`, `prettyprinter-ansi-terminal.txt`, `prettyprinter-compat-ansi-wl-pprint.txt`) |
| [edit-distance](https://hackage.haskell.org/package/edit-distance) 0.2.2.1 | Max Bolingbroke | the distance between two names, in `Geng.Front.Report.Suggest` | BSD 3-Clause (`edit-distance.txt`) |
| [GHC](https://www.haskell.org/ghc/)'s `base` 4.20.2.0 | the University of Glasgow and others | `floatToDigits`, in `Geng.Core.Pretty` | BSD 3-Clause (`ghc-base.txt`) |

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
internal/front/src/Geng/Front/Parser/Letters.geng  Unicode-3.0.txt
internal/front/src/Geng/Front/Graph.geng  containers.txt
internal/passes/src/Geng/Pass/Mutual.geng  containers.txt
internal/front/src/Geng/Front/Doc.geng  prettyprinter.txt
internal/front/src/Geng/Front/Report/Suggest.geng  edit-distance.txt
internal/core-wire/src/Geng/Core/Pretty.geng  ghc-base.txt
internal/c-backend/boehm/LICENSE        Boehm-GC.txt
```

## In native programs

| work | by | what of it | licence (`LICENSES/`) |
|---|---|---|---|
| [Boehm-Demers-Weiser garbage collector](https://github.com/ivmai/bdwgc) 8.2.12 | Hans-J. Boehm, Alan J. Demers, Xerox, Silicon Graphics, HP and others | the collector, unmodified (`internal/c-backend/boehm/`): the front end carries its source with its licence first, and every native program Geng builds links it | its own (`Boehm-GC.txt`) |
| [mingw-w64](https://www.mingw-w64.org) | the mingw-w64 project and others | its C runtime's start-up and support code, which a native program built for Windows links, `geng.exe` among them. Geng carries none of its source: it comes with the C compiler | its own (`mingw-w64-runtime.txt`) |

`geng` is a native program, and carries it too. Its licence asks that its
notices be kept on every copy. A native program you
give to others carries the collector, so give its notice with the program. One
built for Windows carries mingw-w64's runtime too, whose licence asks the same.

## Linked from your system, not shipped

`geng`, as any native program, loads the C library from the system it runs on,
and no Geng install carries it: the GNU C library's licence is
LGPL-2.1-or-later. On Windows it is Microsoft's, which
comes with Windows.
