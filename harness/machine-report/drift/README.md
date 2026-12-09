# The drift experiment (docs/m4-model-check.md §MK20.5)

`mutate.py` makes each of five changes to puritty's
`app/src/RestoreMachine.geng` (at puritty 8f94018). `run.sh` makes, for the
code and each change, the Core report (`--no-lines`), the code and report
diffs (`diffs/`), and the ground truth (`truth/`): puritty's trace check
against `Restore.tla` and its explorer. It edits puritty's working tree and
puts the file back on exit.

The agents read `task.md`, `Restore.tla`, the code, and `change-N.diff`
(condition A), plus the report and `change-N.report.diff` (B).
`mapping.tsv` maps change-N to m1–m5. `truth.md` holds the answers and the
scoring; `scores.tsv` holds the scores (S Sonnet, H Haiku; A or B).
