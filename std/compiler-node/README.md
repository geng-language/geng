# compiler-node

Compiler functionality that is specific to Node.js, for programs that work with
Geng projects.

This is a standard package. It ships with the compiler, so a manifest never
lists it.

It covers:

- `Compiler.Outline`: reading and writing `geng.toml`, and finding a project's
  source files.
- `Compiler.Lock`: reading and writing `geng.lock`.
- `Compiler.Package`: loading a package from disk, and reading and writing
  package bundles.
- `Compiler.Paths`: the paths the compiler uses, such as a project's root and
  the compiler's cache.

The parts that do not depend on Node.js are in the `compiler-common` package.
