# `geng generate ast`: a module's syntax tree, for tools

Status: **survey, 2026-12-13, on nene. Gilbert's answers to the first four
questions are Dnene163 (§GA3), and to §GA5's five Dnene164. Built the same
day (§GA7).**

Gilbert wants the Geng toolchain to write a module's abstract syntax tree
for other tools to read. It goes under `generate`, beside `docs` and
`protobuf`, since it writes a file made from the source. Upstream Gren has
since added a `gren ast` command for its self-hosted build (`ca1e3011`,
recorded as not taken in `scripts/upstream-seen.tsv`). This design does
not follow it. This document records what exists, measures it, and lists
the questions still open.

---

## GA1 · What exists

- **`geng fmt`** has one flag, `--check`. It writes no tree.
- **The standalone `gren-format`** (`vendor/gilramir/gren-format`) has
  eight debug flags. Each reads one file and prints JSON to stdout:
  - `--pre-ast FILE`: the parsed module and its comments, as
    `{"module": …, "context": {"comments": […]}}`, indented by 2;
  - `--pre-context FILE`: the comments alone;
  - `--post-ast FILE` and `--post-context FILE`: the same after
    formatting, once the reparse is checked equal;
  - `--lpt`, `--rt` and `--box`: the formatter's own trees;
  - `--show FILE`: the formatted text.

  So "`gren format --ast`" today means `gren-format --pre-ast`: one path,
  one JSON document, on stdout.
- **The encoders** are in `gren-format-lib`:
  - `Compiler.Ast.Source.Json`, 708 lines, encodes the tree;
  - `Compiler.Parse.Context.Json` encodes the comments.

  The `format` package exposes only `Formatter` (§RL14), but the fork
  already compiles `gren-format-lib`'s sources as one of its source
  directories (`compiler/geng.toml`). So `geng` can call the encoders with
  no change to what `format` exposes.
- **The parser** is `compiler-common`'s, the one `geng fmt` uses. It is not
  the Haskell parser that `geng make` runs. D86 holds the two to one
  language, and the `fmt` gate parses every package the fork builds
  (`m1b-test.md` §TS8.4). So any module `geng make` accepts has a tree.

## GA2 · What the output holds, measured

`gren-format --pre-ast` was run over 225 files: every module of
`packages/`, `core` and `compiler-common`, 5.7 MB of source.

- **Every file encoded**, with no failures, in 22 s. That is about 0.1 s a
  file, mostly node starting. The largest file,
  `c-backend/src/Geng/C/Runtime.geng` at 922 KB, took 0.48 s.
- **Size.** Indented by 2, as `--pre-ast` prints it, the output is 46 times
  the source (264 MB). Compact, it is 7.9 times (45 MB).
  `Browser/Media.geng`, 54 lines, is 12.6 KB compact.
- **Positions** are `{"row", "col"}`, counted from 1, with the end
  exclusive. Columns count code points, as Geng's `String` and its error
  reports do. A line `"👋é" ++ b -- 한` puts the string at 5..9 and the
  comment at 15..19. A JavaScript tool that counts UTF-16 units must
  convert, as `Browser.Dom` does (`browser.md` §BR24).
- **Shape.**
  - The module is an object of lists by kind: `values`, `unions`,
    `aliases`, `classes`, `instances`, `externs`, `prims`, `binops`,
    `imports` and `exports`, plus `name` and `docs`. Source order comes
    from the positions.
  - Most nodes are `{"start", "end", "value"}`. A variant is
    `{"type": "lambda", …}`.
  - A doc comment is in the tree, on its declaration. Every other comment
    is in `context.comments`, as `{"type": "line"|"block", "value",
    "start", "end"}`.
  - Operators are left as the parser reads them. Each `{"type": "binops"}`
    node has one `left`, `operator` and `right`, and a chain nests to the
    left in the order it is written, whatever the operators' precedence:
    `a + b * d - e` is `((a + b) * d) - e`. Precedence is resolved only by
    canonicalization, so a tool that wants the chain grouped must regroup
    it by the operators' fixity. (Measured while writing `geng help ast`.
    This section first said "a flat chain", which was wrong.)
  - Some field names carry Haskell's spelling: `module_`, `type_`.
- **What it drops.** Every constructor of the tree is encoded: each
  encoder is a `when` with no catch-all, so a new constructor fails to
  compile until it is encoded. Fields are another matter. Of the 80
  record fields in `Compiler.Ast.Source`, one is never named by the
  encoder: `Refinement.whereAt`, the position of a refinement's `where`.
  The formatter keeps it so that a comment before the keyword stays
  before it. The JSON loses it. Nothing checks for a dropped field, and
  this check, matching field names in the text, is only a rough one.

## GA3 · Decided (Dnene163)

Gilbert, 2026-12-13:

1. **The parsed tree first.** A resolved or typed tree is later work, if a
   tool asks for one.
2. **Comments are included.**
3. **The output carries a version number.** The debug encoders' output is
   kept as the format. When it changes, the version changes.
4. **The command is `geng generate ast`.**

## GA4 · How the version is kept honest

A version number is only right if a change to the output cannot pass
unnoticed. The encoders sit in the formatter's library, and they change
whenever the syntax does: `@measure`, refinements and `affine` each
added fields. Nobody editing the formatter thinks of the AST's version.

So I propose a gate, or a section of the `docs` gate: `corpus/ast/` holds
a few sources with their expected JSON, and the version in each
`expected.json`.
- A change to the output fails the gate. Re-recording it means deciding
  the version too, and the commit says why.
- The gate also runs the encoder over every standard module, as GA2 did,
  so that no source the compiler accepts fails to encode.

## GA5 · Open questions

1. **What it reads.** I recommend paths, as `geng fmt` takes them: a file,
   or a directory for every `.geng` under it, and with none, the project's
   source directories. That works outside a project too. Module names, as
   `geng doc` takes them, need a project to resolve. They could come
   later.
2. **What it writes.** I recommend JSON Lines on stdout: one compact
   object per module, `{"version": 1, "path", "module", "comments"}`.
   - At 46 times the source, indentation does not pay. A person reading it
     pipes it to `jq`.
   - One line per module streams, and the same format serves one file or
     a thousand.
   - `--output=FILE` would write it to a file, as `generate docs` takes
     `--output`.
   - `context` becomes `comments`, its only field.
3. **A file that does not parse.** I recommend `geng fmt`'s behavior: the
   parse error is reported as the compiler reports it, the other files are
   still written, and the exit status is nonzero. `--report=json` puts the
   error in JSON, as `geng make` does.
4. **`whereAt`.** I recommend encoding it now, as `"whereAt"` beside
   `"predicate"`, before version 1 is fixed. Then the output holds
   everything the tree does.
5. **Spelling.** Should `module_` and `type_` become `module` and `type`
   before version 1? JSON has no reserved words. But `type` is already
   the variant tag, so `type_` would need another name. I lean to leaving
   both, since the version number covers a rename later.

## GA6 · Later, not now

- **A decoder**, and with it a check that a module encoded and decoded
  again compares equal (`Compiler.Ast.Compare`, which the formatter
  already uses). That would catch a dropped field for certain, where
  GA2's check is rough. It would also let a tool edit the JSON and have
  `geng fmt` print it back as source, which is a codemod.
- **The canonical tree**: names resolved, operators grouped, perhaps
  types. It comes from a different stage of the compiler, the Haskell
  backend's.
- **`geng help ast`**: a page on the format, which the `docs` gate's help
  checks would then hold.

## GA7 · Built (Dnene164, 2026-12-13)

Gilbert took all five of §GA5's recommendations (Dnene164): paths as
`geng fmt` takes them, JSON Lines with `--output=FILE`, `geng fmt`'s
handling of a file that does not parse, `whereAt` encoded, and the
spellings left.

- **`geng generate ast [PATHS] [--output=FILE] [--report=json]`**
  (`Terminal.Ast` in the fork).
  - Files are found by `Terminal.Format.gather`, the same as `geng fmt`.
    A skipped link is said on standard error, since standard output
    carries the trees.
  - The files are read, parsed and encoded on `geng fmt`'s worker
    thread, as request `"ast"`.
  - Each module is one line:
    `{"version": 1, "path", "module", "comments"}`. The path is the one
    the files were found by, relative to the project with no arguments.
  - A file that does not parse, or cannot be read, is reported as
    `geng fmt` reports it, after the other modules' trees are written,
    and the command exits 1.
- **`gren-format-lib`**: `Compiler.Ast.Source.Json` writes `"whereAt"`
  beside `"predicate"`, on a named type and on a record field.
  `Compiler.Parse.Context.Json` exposes `encodeComments`, the list alone.
  The standalone `gren-format --pre-ast` gains `whereAt` too.
- **The gate** is part of `docs` (§GA4, `harness/docs.py`):
  - `corpus/ast/syntax` is one module with a union, an `@affine` type, an
    alias with a refined field, a class and an instance, a `when`, a
    `let`, a refined return type, an `if`, a non-ASCII string, an
    `@extern`, a doc comment, a line comment and a block comment. It
    holds 82 KB of indented JSON.
  - `corpus/ast/parse-error` has a module that parses and one that does
    not, under `src/Broken/` with `"parses": false`, so that the `fmt`
    gate passes over it. The answer is exit 1, one tree, and one
    `FAILED TO PARSE` report for `src/Broken/Bad.geng`.
  - `ast/standard` runs the command over the sixteen standard packages'
    `src/`. Every module must give a tree, with none reported, at a
    version the goldens hold.
  - `--record-ast` writes the goldens.
  - Changing one golden's version to 2 fails `ast/syntax`, so the gate
    can fail.

- **`geng help ast`** (`help/ast.md` in the fork) is the page for
  users: what the command reads and writes, the line's four fields,
  positions in code points, an example tree, that operators are as
  written and not grouped, and what happens when a file does not parse.
  It is listed after `profile`, and the command's `--help` names it.

**Measured.** On the build with `geng help ast`:
- The `docs` gate passes 54 of 54: the `ast` cases, `ast/standard`, and
  `help-list` and `help-missing` re-recorded for the new topic.
- `fmt` and `core-golden` pass 265 of 265. `core-golden`'s `deps.sha256`
  had been stale since today's two doc-comment edits to `url.Url`
  (0273b684, edc151a7), since the module comment is part of its Core. It
  was re-recorded first, with only `url.Url`'s 22 lines moving.
- The suites pass: `cli` 78, `compiler-node-cli` 6, `format` 405,
  `format-cli` 91.

**Version 2**, 2026-12-29: a declaration and a variant have `"targets"`, the names
in its `@targets(…)` as written, or `null` (`m6-availability.md` Dnene262).
