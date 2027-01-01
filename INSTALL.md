# Building Geng from source

This explains how to build the compiler from a checkout of this repository.
To build a release instead, use its source tarball,
`geng-VERSION-src.tar.gz`: its `README.md` and `build.sh` build and install
it with no network. [Getting started](https://geng-lang.org/docs/getting-started/)
covers the binary tarball.

The compiler, `compiler/app`, is written in Geng (`compiler/src`) and is a
native program: it is the `geng` command you type.

A checkout has no `app`. The first one is built by a released Geng, **stage
0**, which `compiler/stage0.env` pins by version and hash. Install it once, from
the release's binary tarball, outside the checkout:

```sh
scripts/stage0.sh fetch /opt/geng-0.1.0
```

That downloads the tarball from the release on GitHub and checks its hash. With
a tarball you already have, `scripts/stage0.sh install TARBALL DIR` does the
rest.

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
`compiler/devbox.json` for building the compiler (Node.js), and the top-level
`devbox.json` for running programs and the gates (Erlang, clang, gcc, the
Boehm collector, Z3, Python). The build takes its C compiler from the
top-level one when that is installed (`devbox install` at the top), and
otherwise from your `PATH`.

```sh
cd compiler
devbox run build          # makes compiler/app and compiler/app-node
```

`devbox shell` gives a shell with the tools on `PATH`.

## Without devbox

You need Node.js 22 or later, and a C compiler, clang or gcc. Then:

```sh
cd compiler
./build_front_end.sh
```

## Running it

`compiler/app` finds the standard library (`std/`) and the `geng help` pages
beside itself, so from a checkout it needs nothing set:

```sh
compiler/app --version
```

To have a `geng` command, put a script like this on your `PATH`, with the
path to your checkout in it:

```sh
#!/bin/sh
exec "$HOME/src/geng/compiler/app" "$@"
```

What you need beside the compiler depends on what you build:

| To build | You need |
|---|---|
| programs for Node.js or the browser | nothing more |
| native programs for Linux | a C compiler: the first of `clang`, `gcc` and `cc` on `PATH`, or the one `GENG_CC` names |
| native programs for Windows | mingw-w64's clang, `x86_64-w64-mingw32-clang`, and its UCRT runtime |
| programs for the BEAM | Erlang/OTP 27.3.4.3 or later |

The top-level `devbox.json` has all of these except the Windows cross compiler.

To get the same `.beam` files each time you build the same source, use
Erlang/OTP 28.5.0.8 or later, 27.3.4.19 or a later 27, or 29.1.2 or later.
Older versions of `erlc` can compile one source in two ways. Both behave the
same, but the files differ, and two nodes built separately can then log that
they run different builds of the program.

## On Windows

Geng for Windows needs 64-bit Windows 10 or 11. The compiler needs nothing
else to check, format and document code. Install only what the programs you
build need:

| To build or run | Install | From |
|---|---|---|
| native programs (`.exe`) | llvm-mingw, a C compiler: the file ending in `-ucrt-x86_64.zip` | <https://github.com/mstorsjo/llvm-mingw/releases> |
| programs for Node.js | Node.js 22 or later | <https://nodejs.org/en/download> |
| programs for the BEAM | Erlang/OTP 28.1 or a later 28, the Windows installer | <https://www.erlang.org/downloads> |
| programs for the browser | nothing more | |
| anything that uses packages from GitHub | Git for Windows | <https://git-scm.com/downloads/win> |

- **llvm-mingw** has no installer. Unzip it where you want to keep it, such as
  `C:\llvm-mingw`, and add its `bin` folder to your `PATH`. Geng runs its
  `x86_64-w64-mingw32-clang`. Visual Studio's C compiler does not work.
- **Node.js**'s installer adds itself to your `PATH`.
- **Erlang**: add the `bin` folder of where it was installed to your `PATH`.
  Take 28.5.0.8 or later if you want the same `.beam` files each time you
  build the same source: older versions of `erlc` can compile it in two ways.
- **Git**'s installer adds itself to your `PATH`.

A few packages use a C library they find with `pkg-config`, which Windows does
not have. Such a package's build stops and says so: install a `pkg-config` for
Windows, or name one with the `GENG_PKG_CONFIG` environment variable.

To change your `PATH`, search the Start menu for "environment variables".
Then open a new terminal, and check what you installed:

```
x86_64-w64-mingw32-clang --version
node --version
where erlc
```

## Checking a change

`./harness/run.py` runs every corpus program on every target and compares
the output. `./harness/gates.py` runs all of the gates. `harness/README.md`
says what each gate holds, and what it needs beyond the tools above.
