# Geng

The compiler for Geng, a pure functional programming language that builds to
JavaScript, the BEAM, native code and WebAssembly. Geng began as a fork of
[Gren](https://gren-lang.org), which began as a fork of Elm. The language,
its guides and how to install it are at [geng-lang.org](https://geng-lang.org).

## Build from source

The compiler is written in Geng. The command line is in `src`, and the front
end, the passes, the checkers and the backends are packages in
[internal](../internal). The last commit with the compiler that was written in
Haskell is tagged `haskell-last`.

[INSTALL.md](../INSTALL.md), at the top of the repository, says how to build
it, with devbox and without it, and how to run the result.
