# `geng generate ast`: a module's syntax tree, for tools

Status: **survey, 2026-12-13, on nene. Gilbert's answers to the first four
questions are Dnene163 (§GA3); §GA5's are open.**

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
  - Operators are left as the parser reads them: `{"type": "binops"}` is
    a flat chain. Precedence is resolved only by canonicalization, so a
    tool that wants `a + b * c` grouped must know the operators' fixity.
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
