# compiler-common

The parts of the Geng compiler that do not depend on a platform, for programs
that read Geng source.

This is a standard package. It ships with the compiler, so a manifest never
lists it.

It has:

- the parser, for whole modules or for single declarations, expressions,
  patterns and types
- the source AST the parser produces
- module and package names
- semantic versions and version ranges
- licenses, runtimes and dependency selection

The parts that need Node, such as reading a project from disk, are in the
`compiler-node` package.
