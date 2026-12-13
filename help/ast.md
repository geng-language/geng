# The syntax tree, for tools

`geng generate ast` writes each module's syntax tree as JSON, for a tool
to read: a linter, an editor's outline, a script that finds every call of
a function, or a program that counts what a codebase uses.

```
geng generate ast
geng generate ast src/Main.geng src/Parser
geng generate ast --output=trees.jsonl
```

With no arguments it reads every module of the project, as `geng fmt`
finds them: the source directories in `geng.toml`, and a package's
`tests/` too. It also takes files, and directories, which it walks all
the way down. The modules do not need to compile. Each one only needs to
parse.

## What it writes

It writes one line of JSON for each module, so the output streams, and
one module or a thousand read the same way:

```
{"version": 1, "path": "src/Double.geng", "module": {...}, "comments": [...]}
```

- `version` is the format's version. It changes whenever what is written
  changes, so a tool should check it.
- `path` is the file, as it was found: relative to the project with no
  arguments, and as given otherwise.
- `module` is the tree.
- `comments` lists the module's comments, except doc comments, which are
  in the tree on what they document.

`--output=FILE` writes the lines to a file instead of standard output.

## The tree

`module` has the module's `name`, `exports`, `docs` and `imports`. Its
declarations are in one list for each kind: `values`, `unions`, `aliases`,
`classes`, `instances`, `externs`, `prims` and `binops`. The kinds are not
interleaved, so a tool that wants the declarations in source order sorts
them by position.

Almost every node has its place in the source, around what it holds:

```
{"start": {"row": 6, "col": 1}, "end": {"row": 6, "col": 7}, "value": "double"}
```

Rows and columns count from 1, and `end` is just past the last character.
Columns count characters as Geng's `String` does, by code point, so `é`
and `👋` are one column each. A tool in JavaScript, whose strings count
UTF-16 units, must convert at any character past U+FFFF.

A node that comes in several kinds says which one in `type`. For this
module:

```geng
module Double exposing (double)


-- Twice the number.
double : Int -> Int
double n =
    n * 2
```

the body of `double`, with the positions left out, is:

```
{"type": "binops",
 "left": {"type": "var", "varType": "lower", "name": "n"},
 "operator": "*",
 "right": {"type": "number", "value": {"type": "int", "text": "2"}}}
```

and `comments` is:

```
[{"type": "line", "value": " Twice the number.",
  "start": {"row": 4, "col": 1}, "end": {"row": 4, "col": 21}}]
```

**Operators are as written, not grouped.** The tree is the one the parser
reads, before the compiler knows each operator's precedence. A chain nests
to the left in the order it is written: `a + b * d - e` is
`((a + b) * d) - e`, though it means `(a + (b * d)) - e`. A tool that needs
the real grouping must regroup the chain by the operators' precedence.

Names are as written too. `Array.map` is a qualified name, not resolved to
a package, and there are no types beyond the ones written in annotations.

## When a file does not parse

A file that does not parse, or cannot be read, is reported the way
`geng fmt` reports it. The other modules' trees are still written, and
the command exits with status 1. `--report=json` writes the reports as
JSON on standard error, for a tool to read.
