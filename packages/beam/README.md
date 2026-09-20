# `geng/beam` — the BEAM backend

D382: the BEAM backend is a Geng package in this repository, with the program
that drives it beside it, and it moves behind `geng make` when it compiles the
corpus. `docs/m2-beam.md` §BM17 is the plan and §BM19 records each commit.

There is no `geng.toml` here yet, and no Geng: the first commit is the runtime,
which is Erlang, and the Geng arrives with the backend (§BM17.8 commit 3).

## `runtime/`

The Erlang every program the backend emits will call. It is an ordinary module
and not emitted code, which is the one place this backend is smaller than the
JavaScript one: `Generate.CoreJS.Prim` emits about 500 lines of scheduler into
every program because a JavaScript bundle has no modules, and a `.beam` file is
loaded once.

| file | what |
|---|---|
| `geng_rt.erl` | `m1b-bracket.md` §E18's scheduler as D375 runs it: the `task_`/`source_` primitives, the run queue and the step, cancellation, the scopes, `Task.parallel`, the `Source` process, and `main`'s endings |
| `geng_rt_rules.erl` | §E18 rule by rule, each row naming the corpus case that pins it on JavaScript |
| `geng_rt_server.erl` | §BM4's `gen_server` whose `handle_call` is a Geng function, for the rules to call. Glue, not runtime |
| `geng_core_ext_rules.erl` | `core`'s ten `erlang` extern rows held to D387's calling convention. The implementations are in the `core` checkout, at `src/Ext/geng_core_*.erl`, where `ffi.md` F1 puts them; an extern never names the runtime, which is what makes them testable with no compiler |

`./harness/beam.py` compiles them, and `core`'s `src/Ext/*.erl` beside them,
with `erlc +warnings_as_errors`, and runs the rules. Erlang is this
repository's own devbox (`erlang@27`).

`bench/beam-survey/` is where these came from and stays as the survey's
evidence. Its `geng_rt.erl` is the *other* process mapping, one Erlang process
per Geng process, which D375 rejected; it shares nothing with this one but the
name.
