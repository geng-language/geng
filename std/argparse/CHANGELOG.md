# Changelog

## Unreleased

### Added

- `oneArgThenRest`: one argument, then the rest as they were given, for a
  command that runs another program (`mytool run <program> [-- <argument>...]`)
- `argparse-beam`: `Argparse.Program` for the BEAM, the same runner as
  `argparse-node`'s and `argparse-os`'s, colouring and wrapping by the `beam`
  package's `standardOutputTerminal` and `standardErrorTerminal`

### Changed

- The top-level help says "The complete list of other commands:" before
  its list of every command, where it said "There are a bunch of other
  commands as well though. Here is a full list:"
- The help for a program run with no command says "Give one of these
  commands:", and for a prefix run with no command after it, "This prefix
  needs one of these commands after it:", where both said "In order to do
  something useful, you need to give me a command. Here's a full list:"
  (the prefix's with "This is just a prefix." before it)

### Fixed

- A command under a prefix shows the prefix in its help's usage:
  `mytool remote add --help` showed `mytool add ...`
- `oneOfArgs` shows its branches in a usage line, `[<version> | <lower>
  <upper>]`, where it showed `<one-of>`


## [3.0.0] - 2026-11-02

### Changed

- **Breaking:** the package belongs to no platform (`runtime = "any"`) and
  exposes `Argparse.Parser` and `Argparse.PrettyPrinter`. `Argparse.Program`
  moved to `github.com/geng-language/argparse/node` (`node/`), which a node
  program now depends on beside this package
- **Breaking:** `pathParser` takes the platform's function from a string to a
  path: `pathParser Path.fromPosixString` where it was `pathParser`
- A terminal that reports 0 columns, as a pty nobody has sized does, wraps at
  the 80-column fallback instead of at the 20-column minimum

### Added

- `github.com/geng-language/argparse/os` (`os/`): `Argparse.Program` for
  native programs on Geng's `os`, the same runners and `Failure`s, with
  `examples/os-no-subcommand/`


## [2.0.1] - 2026-09-07

### Changed

- Wrap help and error output to the width of the terminal, falling back to 80
  columns when there is no terminal to ask

### Added

- Document how wrapping works, with worked examples, in the
  `Argparse.PrettyPrinter` module documentation and the README

### Fixed

- Wrap a `block` part against the columns its neighbors to the left already
  took, instead of against the full width as if it started at column 0
- Open a wrapped line with the indent it belongs under, which `block` parts
  after the first and split `text` were missing
- Count the space between two words when wrapping, which could leave a `words`
  line one column wider than `maxColumns`

## [2.0.0] - 2026-07-17

### Changed

- **Breaking:** add `FlagParserMissingRequiredFlag` to `FlagParserError`, which
  exhaustive `when` expressions over that type must now handle

### Added

- Add `requiredFlag`, a value flag that must be provided: it fills its
  constructor argument with `value` rather than `Maybe value`, fails the parse
  when absent, and is annotated `(required)` in `--help`

## [1.0.1] - 2026-07-01

### Changed

- Strip ANSI color from help and error output when stdout is not a terminal or
  `NO_COLOR` is set

## [1.0.0] - 2026-06-25

_First release._

[2.0.1]: https://github.com/geng-language/argparse/releases/tag/2.0.1
[2.0.0]: https://github.com/geng-language/argparse/releases/tag/2.0.0
[1.0.1]: https://github.com/geng-language/argparse/releases/tag/1.0.1
[1.0.0]: https://github.com/geng-language/argparse/releases/tag/1.0.0
