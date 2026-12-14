# Splitting a large `.geng` module

What split `internal/refine`'s `Check.geng`, `internal/c-backend`'s
`Low.geng` and `internal/own`'s `Check.geng` on 2026-11-20 (`open-items.md`,
"The largest hand-written sources split"). The split moves whole top-level
definitions and changes none of their text; `verify.py` holds it to that.

A module may not import one that imports it, so a split has to follow the
definitions' dependencies. The pieces, each a module of functions the next
uses:

- `sections.py` reads a module's sections (`-- NAME` lines in capitals) and
  prints which section refers to which, and the cycles among them.
- `defs.py` does the same per definition: each top-level item with its doc
  comment, the names it refers to (record labels, field accesses and names
  bound locally left out), and the cycles. A section's graph is nearly always
  one cycle; the definitions' is not.
- `layers.py` sorts each definition as **core** (in the biggest cycle: the
  walk and what calls back into it), **upper** (uses the core: the entry
  points) or **lower** (the core uses it).
- `order.py` puts the lower definitions' sections in an order, bottom first,
  and places each definition at the lowest of its own section and the
  modules that use it, so every reference points down. `search` tries orders
  by swaps to move the fewest lines.
- `check_groups.py` groups sections into modules and reports any cycle among
  the modules.
- `emit.py` writes the modules: explicit exposing lists (what other modules
  use, and what the caller says outside users need), explicit import lists,
  the original imports each module still uses, and every item's text
  unchanged, in its original order.
- `requalify.py` rewrites an importer's `Alias.name` to the module each name
  now lives in.
- `verify.py ORIGINAL NEW...` checks every item of the original appears
  verbatim in exactly one of the new files.

The analysis is textual, so it can be wrong both ways: a name bound locally
that it does not see is a false reference, which only makes a cycle bigger;
one it takes for local when it is not drops a real reference, and the
compiler says so (`I cannot find a ... variable`). A name that is both a type
and a constructor (`TypeInvariant`, `Lend`) is exposed as both.

A driver is a short script per module: the sections' order, which sections
make which module, each new module's name and doc comment, and the names
outside users need. Then build, run `verify.py`, `geng fmt` the new files
(never over `corpus/`), and fix what imported the old module.
