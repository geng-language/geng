# Geng for Windows

Geng is a functional programming language that compiles to JavaScript,
the BEAM and native code. This is its compiler, its standard library and its
help pages.

## Installing

**With the installer**, `geng-VERSION-windows-x64.msi`: open it. It installs
Geng for you alone, in `%LOCALAPPDATA%\Programs\geng` unless you choose another
folder, and adds it to your `PATH`. It needs no administrator's rights. A newer
version's installer replaces the one there, and Settings, Apps removes it.

**With the zip**, `geng-VERSION-windows-x64.zip`: unzip it where you want to keep
it, such as `C:\geng`, and add its `bin` folder to your `PATH`. Keep `bin`, `std`
and `help` together: `geng.exe` finds the other two beside its own folder.

Then, in a new terminal:

```
geng --version
```

## What else to install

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

## A first program

In an empty folder, for a program that runs on Node.js:

```
geng init --platform=node
geng run Main
```

`--platform=os` makes a native program instead, `--platform=beam` one for the
BEAM, and `--platform=browser` a web page. `geng help` lists the help pages.
