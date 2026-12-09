# The machine-report experiment (docs/m4-model-check.md §MK20.3)

Subject: puritty `app/src/RestoreMachine.geng` at puritty 0640eb2, and its
report, `RestoreMachine.report.txt`, made by

    GENG_DUMP_IR=DIR ... make RestoreWalks   # in puritty app/tests
    machine_report.py DIR/app.RestoreMachine.core RestoreMachine.geng next \
        --place Pc --effect Op --outcome Outcome

Each agent read one directory only: A held the source and the task, B the
source, the report and the task. The prompt said the module is Geng (Gren
with `when ... is`), named the files it may read, forbade every other file,
and asked for the answers (questions.md) or the module and table
(task-tla.md). B's prompt added one sentence on what the report is.

`truth.md` is the questions' ground truth; the TLA+ task's is the 20
`fresh` transitions in §MK20.3. `scores.tsv` and `scores-tla.tsv` are
the scores, with each run's tokens, tool calls and time. Runs: `A`/`B`
Sonnet, `HA`/`HB` Haiku; `-q` questions, `-t` TLA+.
