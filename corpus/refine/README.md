# corpus/refine

The refinement checker's conditions, one case a directory (`docs/m4-refine.md`
§RF19). Each `<case>/src/` is an application's sources, `Main` its root, and
`<case>/expected.txt` is the report the checker must write for it: one line a
goal, in the order the walk meets them, written by hand from what each goal
should come to. `harness/refine.py` builds each case with
`GENG_UNCHECKED_REFINEMENTS`, since every target still refuses a refinement
(D819, D825), and compares.
