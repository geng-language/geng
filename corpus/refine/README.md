# corpus/refine

The refinement checker's conditions, one case a directory (`docs/m4-refine.md`
§RF19). Each `<case>/src/` is an application's sources, `Main` its root.
`<case>/expected.txt` is the report the checker must write for it: one line a
goal, in the order the walk meets them, written by hand from what each goal
should come to. `<case>/errors.txt` is the errors the goals that are not
proved refuse the program with, as `geng make` prints them without colour
(§RF26, D811): recorded from the CLI and read through, each against the
report line it explains, before it was kept. `harness/refine.py` builds each
case with `GENG_UNCHECKED_REFINEMENTS`, so that a case written to be refused
still writes both (D825), and compares them.
