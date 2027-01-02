# Changelog

Each release's notes, with what it adds and what it breaks, are in
`release/notes/` and on the release's page.

## 0.1.2 (not yet released)

- Fixed: the refinement checker accepted some false claims. A sum done in one
  branch of an `if` or a `when`, `if a < 0 then a + 2147483642 else 0`, was
  taken to be in `Int`'s range outside that branch as well, which says there
  that `a <= 5`. A build that relied on such a claim is refused now, with
  values that break it.
- Fixed: the refinement checker accepted some false claims about a `UInt64` or an
  `Int64` past 2^32. With a mask of a value beside its `popCount`, or beside a bit
  operation between two values, `if Bitwise.popCount b <= 9 then
  18446744073709551615 else Bitwise.complement (Bitwise.and 1 b)` was said to be at
  least `b` always, which the largest `UInt64` breaks. A build that relied on
  such a claim is refused now, with values that break it.
- Fixed: the refinement checker accepted false claims, any at all, where a
  refinement's own arithmetic goes past its type: a remainder by a sum, a
  product or a negative number, `modBy (x + x) a == 12`; `c // -k` of an
  `Int64`; a `Bitwise` function of a product; and a `@measure` whose value is
  past `Int`. A build that relied on such a claim is refused now.
- Fixed: a claim that multiplies two `Int64`s in a `Bitwise` question could hold
  a build for minutes before it was refused.
- Fixed: `geng package diff` and `bump` called a change MAJOR where a requirement
  added is true of every value, as `modBy 4 x < 4` is, and showed a value no
  caller has, `r[m/4/0;1:p_a0] = 4`. Such a change is a PATCH now, and the
  values shown are ones that break the requirement, written as code is: `x = 6,
  y = 1, x * y = 6`.
- Fixed: the refinement checker could refuse a correct program for the order of
  its `let`s. A sum that can wrap, which no promise relies on, was asked for
  when another `let` tested the same value: `if w > 14 then Array.range 0 (h -
  1) else []` written before `if w > 3 then atLeastZero (w - 3) else 0`.
- Fixed: on the BEAM, some programs with `Int64` arithmetic did not build:
  `erlc` stopped with "Internal consistency check failed - please report this
  bug" on `clamp 7 15 b - 9223372036854775807`. It is a fault of Erlang/OTP
  27.3.4.21, of 28.5.0.7 and later, and of 29.2.1, and the code written for
  them no longer meets it.
- Fixed: natively, a record that extends a variable, `type alias Tables a = {
  a | zed : Int }`, was read wrongly where the alias is used at another name,
  `Tables c`, or at an open record, `Tables { b | code : Int }`, and so was
  one held by a type, `type Box r = Box { r | zed : Int }` used at `Box k`. The
  program gave a wrong answer, with no error, or did not compile.
- Fixed: natively, a function defined in a `let` and used at two types, an `Int`
  and a `Float` say, inside the function handed to `Array.foldl`, `Dict.foldl`
  or another loop crashed the program or gave a wrong answer.
- Fixed: a record or constructor named in a `let` inside a `when`'s subject could
  be read in place of a parameter or pattern of the same name in a branch: with
  `r` in both, `\r -> r.a` answered with the first `r`'s field. A wrong answer
  with no error, on every target.
- Fixed: on JavaScript, a name used in two `let`s beside each other could be one
  variable. With `one` in a `let` whose closure is kept, and `one` in the next,
  the closure read the second's value: a wrong answer, with no error, or a
  `TypeError`.
- Fixed: on JavaScript, a recursive function defined in a `let` inside a loop, a
  callback of `Array.foldl` say, that uses nothing of the loop's ended the
  program with a `TypeError`.
- Fixed: natively, `Array.Builder.appendNarrowed from stop` crashed the program
  where `stop - from` is below `Int`'s least, `appendNarrowed 5 -2147483648`. It
  adds nothing there, as it does on JavaScript and the BEAM.
- Fixed: `Bytes.toStringLossy` of many bytes that are not UTF-8, such as a
  binary file read as text, no longer runs out of stack on node.
- Fixed: a JWK exported by `crypto` is the same text on every engine, its
  members in the order of their names, and `FileSystem.Path.fromWin32String
  "\\\\.\\nul"` reads the device on every Node.js, where Node.js 22.0 and
  older read a share's root.
- A program for Node.js needs 20.12 or later, where 0.1.0 said 20: the
  runtime's message says so. Ed25519 is documented to write an
  `ExperimentalWarning` on Node.js 20.0 to 20.19.2 and 22.0 to 22.12.
- Fixed: a crashed compiler backend is reported as a crash, with its signal,
  and not as a refused program.
- Fixed: BEAM: a field read passed to a function that ignores it no longer
  makes `erlc` warn.
- Fixed: BEAM: a program built twice from one source has the same `.beam`
  files, with Erlang/OTP 27.3.4.19 or a later 27, 28.5.0.8 or later, or 29.1.2
  or later. Older versions of `erlc` can compile one source in two ways, which
  behave the same. 27.3.4.3 is still the oldest Geng needs.
- Fixed: two `geng cache clean`s at once both finish.
- Fixed: two packages documented into one directory at once by `geng
  generate docs --html` are both kept and listed.
- Fixed: `geng package bump` replaces `geng.toml` whole, so a failed write
  leaves the old one.
- Fixed: `geng package diff`, `bump` and `validate` call it MAJOR when a type
  of a module the package does not expose, which an exposed function
  returns, loses an instance such as `Eq`.
- Fixed: a source map credits code inlined or specialized from another
  module to that module's lines, and a module of a project's own with a
  standard module's name is a source of its own.
- Fixed: natively, a large literal of records or `Maybe`s holding arrays, or
  an array three deep, no longer takes the C compiler minutes and gigabytes:
  it is filled by small functions of its own.
- Fixed: a `Task.bracket`'s release is no longer lost when its process is
  killed just after the acquisition answers, or while a release handler
  waits, on JavaScript, the BEAM and natively.

## 0.1.1

- JavaScript: a name with a letter newer than the engine's Unicode no longer
  stops the program loading.
- Native: a large nested array literal compiles quickly.
- Native: a deep walk that holds pinned objects collects quickly.
- BEAM: no warning for a record updated from a function's answer.
- All targets: an accessor of a field that is a function compiles.
- Native: a `let` whose value writes in place, such as a record with a field
  of `Nothing` beside a `Builder.pushLast`, is built once and no longer
  writes twice.
- All targets: a build no longer stops, rarely, with no message, when the
  compiler's backend crashed of a fault in the Haskell runtime.
- Packages: `geng package diff`, `bump` and `validate` compare a type's
  instances and a package's classes, so taking `@derive(Eq)` off a type is
  a MAJOR change, not a PATCH, and a type given another parameter is MAJOR.
- Packages: `docs.json` keeps a class method's own constraint, and stays
  valid JSON when a doc comment has a control character.
- Packages: `geng package validate` refuses a first version with an
  ownership violation, as `geng make` does, also when it has a refinement
  goal.
- Packages: `geng package bump` refuses to move to a version already
  published.
- Packages: two package commands at once no longer stop each other with
  `CANNOT CHECK OWNERSHIP`.
- Packages: messages name `geng package bump` and `geng package diff`.
- All targets: a source map and a JSON report stay valid JSON when the source
  has a control character.
- JavaScript: a source map's `sourcesContent` keeps non-ASCII characters as
  they are, where each was encoded twice.
- Packages: `geng make` and `geng generate docs` refuse a package that
  exposes a dependency's module, which nothing could import from it.
- An executable with no `main` is refused with a message about an
  executable, not an HTML file.
- Packages: a package with no externs whose declared `target` is refused is
  no longer told about JavaScript externs serving wasm.

## 0.1.0

The first release.
