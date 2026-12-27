# Changelog

Each release's notes, with what it adds and what it breaks, are in
`release/notes/` and on the release's page.

## 0.2.0 (not yet released)

- Unicode 18.0.0.
- A new standard package, `unicode`.
- New standard packages for terminal programs: `ansi`, `termui-screen`,
  `termui`, and its runners `termui-node`, `termui-os` and `termui-beam`.
- `geng doc --browse [NAME]` reads the documentation in the terminal, with
  vi's `j`, `k`, Ctrl-F and Ctrl-B, a popup of a page's entries, and the
  index narrowed by a search or a platform.
- Fixed: a name with a letter newer than the JavaScript engine's Unicode no
  longer stops the program loading.
- Fixed: natively, a `let` whose value writes in place, such as a record
  with a field of `Nothing` beside a `Builder.pushLast`, is built once and
  no longer writes twice.
- Fixed: an accessor of a field that is a function, such as `.f` with
  `f : Int -> Int`, compiles.
- Fixed: BEAM: a record updated from a function's answer no longer makes
  `erlc` warn.
- A `let` without arguments whose right side may write in place or call
  `Debug.log` has one type, so it runs once on every target (the effect
  restriction). A program that used such a value at two types is refused.
- Fixed: a crashed compiler backend is reported as a crash, with its signal,
  and not as a refused program.
- Fixed: messages that named `geng diff` and `geng bump` name `geng package
  diff` and `geng package bump`.
- Fixed: a source map holds each source's text exactly, past ASCII too, and
  credits code inlined or specialized from another module to that module's
  lines; a module of a project's own with a standard module's name is a source
  of its own. A JSON report or source map escapes a control character.

## 0.1.0

The first release.
