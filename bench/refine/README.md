# bench/refine — the refinement-types survey's probes

`docs/m4-refine.md` is the survey these belong to.

- `lowered/src/Case.geng` writes the shapes a refined read needs, today with
  `Maybe`: a bounds test guarding two reads, and a loop that tests before it
  reads (§RF2).
- `lowered/Case.core` is the Core the front end lowers it to, before any pass,
  as `GENG_DUMP_CORE` writes it.
- `lowered.sh` rebuilds that file from a cold compile in a scratch workspace;
  `lowered.sh --check` fails if it would change. It needs the fork built
  (`devbox run build` in `vendor/gren-lang/compiler`).
- `census/` is §RF7: `BRIEF.md` is what each slice was read against, one TSV
  a slice, and `tally.py` counts them (`python3 bench/refine/census/tally.py`).
- `decode-wrap/` is §RF7.4's crash, `Bytes.Decode.bytes 2147483647` after one
  byte, written as a corpus accept case (`src/Case.geng`, `expected.txt`).
  It is kept out of `corpus/` while it fails on every Geng target; copy it to
  `corpus/accept/bytes-decode-length-wrap/` with a `case.json` when it is
  fixed.
