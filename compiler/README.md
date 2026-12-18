# Geng

The compiler for Geng, a pure functional programming language that builds to
JavaScript, the BEAM, native code and WebAssembly. Geng began as a fork of
[Gren](https://gren-lang.org), which began as a fork of Elm. The language,
its guides and how to install it are at [geng-lang.org](https://geng-lang.org).

## Build from source

The compiler is in two parts. The part written in Geng lives in `src`, and
once built it acts as a front end to the part written in Haskell, which lives
in `compiler`, `builder` and `terminal`.

[INSTALL.md](../INSTALL.md), at the top of the repository, says how to build
both, with devbox and without it, and how to run the result.
