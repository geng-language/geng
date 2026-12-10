`Restore.tla` is a TLA+ spec of the protocol that `RestoreMachine.geng`
runs: several processes (windows of a terminal program, and starting
copies of it) share a directory of lock files (`ID.lock`, held by flock)
and state files (`ID.toml`). The spec and the code agree as the code is in
`RestoreMachine.geng`: every run of the code is a behaviour of the spec.
The spec leaves out file operations that fail.

Five changes to the code are proposed, each on its own against that same
code: `change-1.diff` to `change-5.diff`. For each change, on its own:

1. **Verdict.** `SPEC HOLDS` if the spec needs no change (what changed is
   something the spec leaves out or does not distinguish), or
   `SPEC DRIFTS` if the code would then do something the spec does not
   allow, or stop doing something the spec says it does.
2. **If it drifts:** which of the spec's actions (by name) no longer match,
   and what would have to change: the spec, or the code (if the change
   looks like a bug).
3. **Confidence:** high, medium or low.

Answer as a list, one entry per change, briefly.
