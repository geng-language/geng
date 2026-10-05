# §IP2's census by caller

`docs/m3-inplace.md` §IP2 and §IP6. Scripts written for the survey, kept so
the numbers can be made again; each writes its output beside itself
(ignored by git). From the repository root, after
`./bench/memory/run.py build --only self,fmt`:

1. `python3 dump.py map_sum word_count cache undo self fmt`: each program
   built again with `GENG_DUMP_PASSED`, the Core after the passes, into `dump/`.
2. `python3 scan.py`, `python3 loops.py dump/<p>/passed '^(?!core\.)'`: the
   tail loops and the `Dict` updates in them; `PAT=<regex> python3 scan2.py`
   for §IP6's static counts.
3. `python3 build_census2.py self fmt`: the census variant compiled with
   `mem2.c`, which charges an array helper's allocation to its caller and a
   `core` `Dict`/`Set` function's to the first frame outside them, debug
   information kept for `addr2line`. Run each binary in a memory scope with
   `GENG_MEM_SITES`, `GENG_MEM_STATS`, `GENG_Q1_RANGES` (every
   `g_core__(Dict|Set)__` symbol from `nm -nS`, as offsets from
   `geng_alloc`), `GENG_Q1_OUTERS`, `GENG_Q1_ARRAYS` and
   `GENG_MEM_EVERY=67108864`.
4. `sites.py`, `outers.py`, `chain.py`, `classify.py`: the reports.
5. The `Set.union` swap: `core-wire`'s `Link.geng` copied into `swap/` with
   lines 503 and 632's arguments exchanged, then `swap_build.py` and
   `swap_census.py self`.

`callers.py <program.c>` lists C call sites with their `#line`.

`arraysites.py <program> <arrays>`, for `docs/m3-array.md` §AR2: the array
bytes of step 3's `GENG_Q1_ARRAYS` by the Geng line that made them, the first
frame outside `core` in `addr2line`'s chain of inlined frames. Step 3 has
`build_census2.py`'s binaries in `census2/`; `../../array/build.py --census`
writes a variant's into `census2-<variant>/`.
