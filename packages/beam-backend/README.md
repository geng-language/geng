# `geng/beam` — the BEAM backend

D382: the BEAM backend is a Geng package in this repository, with the program
that drives it beside it, and it moves behind `geng make` when it compiles the
corpus. It has: the fork's `geng.toml` takes this package as a `[sources]`
path and its `Terminal.Beam` is the second driver (`docs/m2-beam.md` §BM23).
§BM17 is the plan and §BM19 records each commit.

## `src/`

`Geng.Beam.Link` is the link: `Core/Program.hs`'s `link` and `chooseExterns`
ported onto `Geng.Core`, because a Geng backend outside the Haskell binary
cannot call the compiler's. What it is not is the whole of `Core.Program` —
there is no emission order to compute (Erlang functions may be defined in any
order), no field table to shorten (a record is a map keyed by its own atoms),
and no kernel to walk. `harness/beam.py` holds what it answers to the
compiler's own link on 129 of the corpus's 131 accept cases (§BM19.3).

`Geng.Beam.Build` is everything between reading a stage directory's bytes and
writing Erlang text: the link, the emit, and the two file-name rules a stage
directory has. It exists because there are two drivers — `Terminal.Beam` in
the fork, which is what `geng make` runs, and `harness/beam-backend`, which is
what `harness/beam.py` gates — and a rule that held in one and not the other
would be a rule the corpus does not state. It reads and writes nothing, which
is what keeps this package's `runtime = "any"` honest; the file system is the
caller's, about 25 lines in each.

`Geng.Beam.Runtime` is generated: the `runtime/` Erlang below, minus the
gate's `*_rules`, and `build/geng_escript.erl`, as string literals a build
writes out for `erlc` and `escript`. The runtime is the backend's, the way the
JS kernel is the JS backend's, so the compiler carries it rather than looking
for it on disk (D389, `m2-beam.md` §BM24.1). `./harness/beam.py --embed`
rewrites it and a plain run of that gate holds it to the files.

## `runtime/`

The Erlang every program the backend emits will call. It is an ordinary module
and not emitted code, which is the one place this backend is smaller than the
JavaScript one: `Generate.CoreJS.Prim` emits about 500 lines of scheduler into
every program because a JavaScript bundle has no modules, and a `.beam` file is
loaded once.

| file | what |
|---|---|
| `geng_rt.erl` | `m1b-bracket.md` §E18's scheduler as D375 runs it: the `task_`/`source_` primitives, the run queue and the step, cancellation, the scopes, `Task.parallel`, the `Source` process, and `main`'s endings |
| `geng_prim.erl` | the 171 live primitives of `Core.Prim`'s 179 codes, by hand (§BM19.5–§BM19.10) |
| `geng_rt_rules.erl` | §E18 rule by rule, each row naming the corpus case that pins it on JavaScript |
| `geng_prim_rules.erl` | the other half of the primitive table's claim: every primitive at a list of edge values, against what the JavaScript backend answers for the same one |
| `geng_rt_server.erl` | §BM4's `gen_server` whose `handle_call` is a Geng function, for the rules to call. Glue, not runtime |
| `geng_core_ext_rules.erl` | `core`'s ten `erlang` extern rows held to D387's calling convention. The implementations are in the `core` checkout, at `src/Ext/geng_core_*.erl`, where `ffi.md` F1 puts them; an extern never names the runtime, which is what makes them testable with no compiler |

`./harness/beam.py` compiles them, and `core`'s `src/Ext/*.erl` beside them,
with `erlc +warnings_as_errors`, and runs the rules. A *build* does not come
through there: `geng make` writes out the three it carries and finds each
package's `src/Ext/*.erl` at that package's own path, which is where `ffi.md`
F1 puts an extern's implementation. Erlang is this
repository's own devbox (OTP 27.3.4.17, `m2-beam.md` §BM27).

A `*_rules` module is the gate's and no program calls one, which is why
`build/geng_escript.erl` leaves them out of what it ships.

## `build/`

The Erlang the *build* runs, rather than the program. `geng_escript.erl`
writes D384's escript: a directory of `.beam` files in, a single self-contained
file out, with the runtime archived beside the emitted modules so that it runs
from anywhere with nothing on the code path (`docs/m2-beam.md` §BM22). It is
Erlang because `escript:create/2` is what writes the format, and it is here
rather than in the harness because the build that calls it is the harness's
today and `geng make`'s tomorrow (D382).

`bench/beam-survey/` is where these came from and stays as the survey's
evidence. Its `geng_rt.erl` is the *other* process mapping, one Erlang process
per Geng process, which D375 rejected; it shares nothing with this one but the
name.
