# A report with no path is printed with its title run into the dashes

**Repository:** `gren-lang/compiler-node`
**Found against:** `gren` 0.6.6, `gren-lang/compiler-node` 5.0.0, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-17-report-title-dashes`; `./run.sh` prints the line below.
**Filed:** not yet.

## Summary

`Cli.Report.toString` writes a report's header as `-- `, the title, and dashes
out to column 80. When the report has a path, a space comes before the dashes and
another before the path. When it has none, the dashes follow the title with no
space:

| | header |
|---|---|
| printed | `-- INCOMPATIBLE PACKAGE-------------------------------------…` |
| expected | `-- INCOMPATIBLE PACKAGE ------------------------------------…` |

Every report the front end makes without a path has it, among them `INCOMPATIBLE
PACKAGE`, `PROBLEM INSTALLING PACKAGE` and `CANNOT FIND COMPATIBLE VERSION`. The
compiler's own reports, rendered by the Haskell backend, have the space.

## Reproduction

A `node` application that lists `gren-lang/browser` is refused by the
dependency check, whose report has no path:

```
$ gren make Main --output=/dev/null
-- INCOMPATIBLE PACKAGE--------------------------------------------------------

gren-lang/browser targets the browser platform.

However, the current project targets the node, which is not compatible.
```

## The fix

In `src/Cli/Report.gren`, give the path-less branch the space the other has,
counting it:

```gren
Nothing ->
    " " ++ makeDashes (5 + String.unitLength title)
```

The report's second sentence also lacks a word: "targets the node" should be
"targets the node platform".
