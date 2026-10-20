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
