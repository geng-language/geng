# Changelog

Each release's notes, with what it adds and what it breaks, are in
`release/notes/` and on the release's page.

## 0.2.0 (not yet released)

- Unicode 18.0.0.
- A new standard package, `unicode`.
- `@targets(native)` marks a function or a constructor that works on fewer
  targets than its package, and a program is refused only for what its `main`
  reaches (`docs/user/targets.md`).
- A package may work on more than one runtime: `runtime = ["browser", "node"]`.
- Programs for Java 21: `runtime = "jdk"`, `target = "jvm"`, and `geng make`
  writes a JAR. The package `os` works there too, but for terminals
  and four functions marked `@targets(native)`.
- A Geng library a Java program calls: `runtime = "host"`, `target = "jvm"` and
  a `java-package`. Records and custom types are Java classes, and a crash is an
  exception (`docs/user/java.md`). So a package whose
  runtime is `host` and whose rows are only C now says `target = ["native"]`.
- `geng make --symbols` writes a symbol file beside a native program: its
  functions' types, and its types' constructors and fields, by address
  (`geng help native`). Ghidra reads it with `ghidra-geng`
  (`docs/user/symbols.md`).
- `geng package diff` compares the targets each function and constructor works
  on, and the package's runtimes. `docs.json` has a value's targets where they
  differ from its module's, and no longer has `limitedBy`.
- New standard packages for terminal programs: `ansi`, `termui-screen`,
  `termui`, and its runners `termui-node`, `termui-os` and `termui-beam`.
- The refinement checker proves more, by induction: a `@measure` may call
  itself, take several arguments and fold an array; a `@lemma` is a function
  whose annotation is a fact it proves, used by calling it; a predicate may
  say what `Bytes` and an `Array` of integers hold; `@proofBudget(n)` gives a
  definition's questions more work. See `geng help refinements`.
- A build refuses a call that relies on the result refinement of a recursion
  the checker cannot show ends.
- `geng report overflow` lists the arithmetic on `Int` and `Int64` that
  overflows with every value between -32768 and 32768, with values that do
  it. It fails no build. See `geng help overflow`.
- `geng doc --browse [NAME]` reads the documentation in the terminal, with
  vi's `j`, `k`, Ctrl-F and Ctrl-B, a popup of a page's entries, and the
  index narrowed by a search or a platform.
- Fixed: the refinement checker accepted some false claims, in 0.1.0 and 0.1.1
  too: a sum done in one branch of an `if` or a `when`, `if a < 0 then a +
  2147483642 else 0`, was taken to be in `Int`'s range outside that branch as
  well, which says there that `a <= 5`. A build that relied on such a claim is
  refused now, with values that break it.
- Fixed: natively, a record that extends a variable, `type alias Tables a = {
  a | zed : Int }`, was read wrongly where the alias is used at another name,
  `Tables c`, or at an open record, `Tables { b | code : Int }`, and so was
  one held by a type, `type Box r = Box { r | zed : Int }` used at `Box k`. The
  program gave a wrong answer, with no error, in 0.1.0 and 0.1.1 too.
- Fixed: natively, a function defined in a `let` and used at two types, an `Int`
  and a `Float` say, inside the function handed to `Array.foldl`, `Dict.foldl`
  or another loop crashed the program or gave a wrong answer, in 0.1.0
  and 0.1.1 too.
- The refinement checker knows that a `@measure` which adds up sizes, such as
  the bytes in a list of `Bytes`, is at least 0.
- `Bytes.slice`, `Bytes.empty` and `Bytes.flatten` promise how long their
  answers are, and `Bytes.totalLength`, new, is how many bytes an `Array Bytes`
  holds. The refinement checker reads a measure that folds an array of one
  written out, `[ header, body ]`. A sum that is an end of a `Bytes.slice` is
  now checked not to wrap where a refinement needs the slice's length.
- Fixed: the errors for numbers out of range, and the warnings about what a
  definition meant, come in the order of their lines past line 32,767 too.
- Fixed: a name with a letter newer than the JavaScript engine's Unicode no
  longer stops the program loading.
- Fixed: natively, a `let` whose value writes in place, such as a record
  with a field of `Nothing` beside a `Builder.pushLast`, is built once and
  no longer writes twice.
- Fixed: an accessor of a field that is a function, such as `.f` with
  `f : Int -> Int`, compiles.
- Fixed: BEAM: a record updated from a function's answer no longer makes
  `erlc` warn.
- Fixed: BEAM: a field read passed to a function that ignores it no longer
  makes `erlc` warn.
- A `let` without arguments whose right side may write in place or call
  `Debug.log` has one type, so it runs once on every target (the effect
  restriction). A program that used such a value at two types is refused.
- Fixed: `Task.bracket` releases what it acquired when its task is cancelled
  just as the acquisition is answered.
- Fixed: a `Task.bracket` release task that has begun runs to its end when its
  task is cancelled, and the cancellation waits for it.
- Fixed: BEAM: a release task that calls a `gen_server` while its program or
  worker is being stopped no longer hangs.
- Fixed: messages that named `geng diff` and `geng bump` name `geng package
  diff` and `geng package bump`.
- A program for Node.js needs 20.12 or later, where 0.1.0 said 20.
- Ed25519 is documented to write an `ExperimentalWarning` on Node.js 20.0 to
  20.19.2 and 22.0 to 22.12.
- Fixed: a JWK exported by `crypto` is the same text on every engine, its
  members in the order of their names.
- Fixed: `FileSystem.Path.fromWin32String "\\\\.\\nul"` reads the device
  on every Node.js, where Node.js 22.0 and older read a share's root.
- Fixed: two `geng cache clean`s at once both finish.
- Fixed: two packages documented into one directory at once by `geng
  generate docs --html` are both kept and listed.
- Fixed: `geng package bump` replaces `geng.toml` whole, so a failed write
  leaves the old one.
- Fixed: `geng package diff`, `bump` and `validate` call it MAJOR when a type
  of a module the package does not expose, which an exposed function
  returns, loses an instance such as `Eq`.
- Fixed: natively, a large array literal of records holding arrays, of
  `Just` arrays, or three deep compiles quickly.
- Fixed: a source map holds each source's text exactly, past ASCII too, and
  credits code inlined or specialized from another module to that module's
  lines; a module of a project's own with a standard module's name is a source
  of its own. A JSON report or source map escapes a control character.
- Fixed: natively, a large nested array literal compiles quickly, and a deep
  walk that holds pinned objects collects quickly.
- Fixed: a build no longer stops, rarely, with no message, when the
  compiler's backend crashed of a fault in the Haskell runtime.
- Fixed: `geng package diff`, `bump` and `validate` compare a type's
  instances and a package's classes, so taking `@derive(Eq)` off a type is a
  MAJOR change, and a type given another parameter is MAJOR.
- Fixed: `docs.json` keeps a class method's own constraint.
- Fixed: `geng package validate` refuses a first version with an ownership
  violation, as `geng make` does; `geng package bump` refuses a version
  already published; two package commands at once no longer stop each other
  with `CANNOT CHECK OWNERSHIP`.
- Fixed: `geng make` and `geng generate docs` refuse a package that exposes a
  dependency's module; an executable with no `main` is refused with a message
  about an executable; a package with no externs whose declared `target` is
  refused is no longer told about JavaScript externs.
- Fixed: `bootstrap.js` gives a standard dependency the front end's range, at
  any version, not only at x.y.0.

## 0.1.0

The first release.
