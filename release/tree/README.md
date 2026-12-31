# Geng, from source

Geng is a functional programming language that compiles to JavaScript,
the BEAM and native code. This is its toolchain's source: the compiler, its
core library, and the standard library packages.

## What you need

- a C compiler: the first of clang, gcc and cc on `PATH`, or the one
  `GENG_CC` names. The compiler needs it to be built, and to build native
  programs.
- Node 22 or later, for programs that run on Node only
- Erlang/OTP 27.3.4.3 or a later 27, or 28.1 or later, for BEAM programs
  only (28 is the one tested): few distributions package one, and kerl, asdf
  or Erlang Solutions' packages give it. With 28.5.0.8 or later, or 27.3.4.19
  or a later 27, a program built twice from one source has the same `.beam`
  files; an older `erlc` can compile it in two ways.

Building takes about five minutes with clang and seven with gcc, and about
9 GB of memory. Nothing is downloaded.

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

## How the compiler is built

The compiler is written in Geng, so a compiler is needed to build it.
`compiler/c/` is the C that the compiler wrote for the sources in this
tarball. `build.sh` compiles it, has the program that makes build the compiler
again from the sources, and refuses the result unless the two are the same
byte for byte. No prebuilt program is shipped.
