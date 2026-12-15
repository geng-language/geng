# Geng, from source

Geng is a functional programming language that compiles to JavaScript,
the BEAM and native code. This is its toolchain's source: the compiler, its
core library, and the standard library packages.

## What you need

- GHC 9.10 and cabal 3.12 (from [ghcup](https://www.haskell.org/ghcup/):
  `ghcup install ghc 9.10.3`, `ghcup install cabal 3.12.1.0`)
- Node 22 or later
- a C compiler, for native programs: the first of clang, gcc and cc on
  `PATH`, or the one `GENG_CC` names
- Erlang/OTP 27.3.4.3 or later, for BEAM programs only: few distributions
  package one, and kerl, asdf or Erlang Solutions' packages give it
- GMP, libffi and ncurses development files, which GHC links against

Nothing is downloaded while building: the Haskell packages the compiler
uses are in `hackage/`.

## Building

    ./build.sh
    ./build.sh install $HOME/.local
    ./build.sh check $HOME/.local

`check` builds `examples/hello` for Node and natively, and runs it.
`examples/hello` builds as it is, a native program:

    cd examples/hello && geng make Main --output=hello && ./hello

`./build.sh dist OUTDIR` makes an install somewhere else, checks it, and
packs it as `OUTDIR/geng-VERSION-linux-x64.tar.xz`, the binary tarball: it
unpacks anywhere to `geng-VERSION/bin/geng`.

## How the front end is built

Half the compiler is written in Geng and runs on Node. It is built by the
previous build of itself, so this tarball carries one as a seed,
`compiler/app`. `build.sh` builds a new front end with the
seed and then builds it again with the new one, and refuses the result unless
the two agree byte for byte; it then says whether the result is the seed.
