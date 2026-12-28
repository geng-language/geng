# Building Geng from source

This explains how to build the compiler from a checkout of this repository.
To build a release instead, use its source tarball,
`geng-VERSION-src.tar.gz`: its `README.md` and `build.sh` build and install
it with no network. [Getting started](https://geng-lang.org/docs/getting-started/)
covers the binary tarball.

The compiler, `compiler/app`, is written in Geng (`compiler/src`) and is a
native program: it is the `geng` command you type. On the `compiler` branch
the compiler in Haskell that it was ported from is still here
(`compiler/compiler`, `builder` and `terminal`, built with cabal as
`compiler/geng`), for the harness to compare with.

A checkout has no `app`. On the `compiler` branch, where the compiler is
being ported to Geng, the first one is built by a released Geng, **stage 0**,
which `compiler/stage0.env` pins by version and hash. Install it once, from
the release's binary tarball, outside the checkout:

```sh
scripts/stage0.sh install geng-0.1.0-linux-x64.tar.xz /opt/geng-0.1.0
```

`build_front_end.sh` looks for it at `/opt/geng-<version>`, or at
`$GENG_STAGE0`, and refuses to build if it is missing or is not the pinned
release. This first build takes about 8 minutes and 9 GB of memory: stage
0 builds stage 1, which runs on node, and stage 1 builds the new `app`, a
native program. Later builds are made by the `app` of the one before,
and take about three and a half minutes. Either way the new `app` builds
itself again, and is kept only when the two agree byte for byte (`docs/m4-self-host.md` §SH89).

`compiler/app-node` is made beside it: the same command line, run by node.

A source tarball needs none of this: it carries the compiler's own C, and a C
compiler builds it (its `README.md`, `docs/m4-self-host.md` §SH90).

## With devbox

[devbox](https://www.jetify.com/devbox) provides the tools at the versions
the project is tested with. There are two `devbox.json` files:
`compiler/devbox.json` for building the compiler (GHC, cabal, Node.js), and
the top-level `devbox.json` for running programs and the gates (Erlang,
clang, gcc, the Boehm collector, Z3, Python).

```sh
cd compiler
devbox run prepare-deps   # cabal update; the first run is slow
devbox run build          # makes compiler/geng, then compiler/app
```

`devbox run build-dev` builds the backend at `-O0`, which compiles faster and
runs five to seven times slower. `devbox run test` runs the backend's own
tests. `devbox shell` gives a shell with the tools on `PATH`.

## Without devbox

You need:

- GHC 9.10 and cabal 3.12, from [ghcup](https://www.haskell.org/ghcup/):
  `ghcup install ghc 9.10.3` and `ghcup install cabal 3.12.1.0`
- the development files of GMP, libffi and ncurses, which GHC links against
- Node.js 22 or later
- a C compiler, clang or gcc

Then:

```sh
cd compiler
cabal update         # cabal fetches the backend's dependencies from Hackage
./build_bin.sh       # the backend, compiler/geng
./build_front_end.sh # the front end, compiler/app
```

`./build_dev_bin.sh` instead of `./build_bin.sh` gives the `-O0` backend.

`compiler/cabal.project` pins the Hackage index the backend's dependencies
are chosen from (`index-state`), so every machine builds the same versions,
the ones `THIRD-PARTY-NOTICES.md` lists. If cabal says the index is older
than that, run `cabal update`.

## Running it

The front end finds the standard library (`std/`) and the `geng help` pages
beside itself, so from a checkout it needs only to be told where the backend
is:

```sh
GENG_BIN=$PWD/compiler/geng compiler/app --version
```

To have a `geng` command, put a script like this on your `PATH`, with the
path to your checkout in it:

```sh
#!/bin/sh
C=$HOME/src/geng/compiler
GENG_BIN=${GENG_BIN:-$C/geng} exec "$C/app" "$@"
```

What you need beside the compiler depends on what you build:

| To build | You need |
|---|---|
| programs for Node.js or the browser | nothing more |
| native programs for Linux | a C compiler: the first of `clang`, `gcc` and `cc` on `PATH`, or the one `GENG_CC` names |
| native programs for Windows | mingw-w64's clang, `x86_64-w64-mingw32-clang`, and its UCRT runtime |
| programs for the BEAM | Erlang/OTP 27.3.4.3 or later |

The top-level `devbox.json` has all of these except the Windows cross compiler.

## Checking a change

`./harness/run.py` runs every corpus program on every target and compares
the output. `./harness/gates.py` runs all of the gates. `harness/README.md`
says what each gate holds, and what it needs beyond the tools above.
