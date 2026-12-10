Write TLA+ for the `fresh` part of `RestoreMachine` (the places whose
names begin with `Fresh`), as one step of `next` each, with the file
system's answer chosen nondeterministically.

- Variables: `pc` (the place, or "done_ok" / "done_err" when the step ends
  with `Made (Ok _)` / `Made (Err _)`), `tries`, and `asked`, the
  operation the step asks for (a string such as "DrawId", "Exists", "Open",
  "TryLock", "Move", "Close", "Remove", or "none").
- Model every answer each place can get that changes where it goes,
  including errors. Keep record fields only where they change the path
  (`tries`, and `FreshUnmaking`/`FreshRemoving`'s `failed`).
- Give `Init` (pc = "FreshMaking" as `fresh` starts it) and `Next`.

Then, under the module, give a table: one row per transition, columns
`from | answer/condition | asked | to`.
