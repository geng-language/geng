# The backend does not decode `\u`, `\b`, `\f` or `\/` escapes in the JSON source text it is sent

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.6.1, `gren-lang/node` 6.2.0, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-12-17-json-escapes-in-sources
**Filed:** [compiler#407](https://github.com/gren-lang/compiler/issues/407), 2026-12-17.

`gren make` refuses a file whose string literal holds a raw control
character, and its message quotes the line with an escape the file does not
have:

| in the file | `gren make` quotes | and says |
|---|---|---|
| `"a`U+0007`b"` (BEL) | `"a\u0007b"` | invalid Unicode escape |
| `"a`U+000C`b"` (form feed) | `"a\fb"` | not a valid escape character |
| `"a\u{0007}b"` | — | builds |

## Why

The front end sends every source file to the backend as a JSON string, and
`JSON.stringify` writes a control character as an escape: `\u0007`, `\b`,
`\f`, `\u001f`. The backend reads a source with
`Json.String.fromSnippetUnescaped` (commit `7971255`, "Evaluate escape
sequences in JSON-wrapped source code"), which turns `\t`, `\r`, `\n`, `\"`
and `\\` back into their characters and keeps every other escape as written:
`\uXXXX`, `\b`, `\f` and `\/`. The parser then reads the escape's characters
where the file has one.

A JSON string may escape any character, so the backend reads a different
program from any valid encoding that escapes more than `JSON.stringify`
does: with every non-ASCII character written `\uXXXX`, the default of
Python's `json.dumps`, a string literal holding `é` is refused the same way.
The same decoder reads the project path and the output path.

## Found

Feeding the backend a recorded build command re-encoded by Python's
`json.dumps` (geng-lang `releasing.md`, the front-end bootstrap): the
command was valid JSON and the backend refused `compiler-common`'s
`Compiler.License` for its en dash. Geng's own front end, like Gren's, writes
non-ASCII raw, so its builds are not affected by that part.
