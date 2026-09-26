# A task's sequential parts as Erlang calls

`docs/m2-beam-toptier.md` §TT42. `geng_direct.erl` is a runtime in which a
task is a fun that runs on the process's own stack; `hybrid.diff` lets
`geng_rt` interpret those funs for a scope's children, and `externdirect.diff`
gives the runtime as built a direct form for externs instead.

```bash
BUILD_ONLY=1 ../fanout/run.sh   # the emitted code every build starts from
./prep.sh                       # base/, basex/, direct/, directx/
erl -noshell -pa base/ebin -eval 'code:ensure_loaded(geng_rt)' -s client_micro main
erl -noshell -pa basex/ebin -run fanout_driver main sequential fanout
erlc -o basex/ebin rules_probe.erl && erl -noshell -pa basex/ebin -s rules_probe main
```

`prep.sh` patches the runtime as it was at geng-lang 530e9d2, before D467 and
D470 (§TT43); `basei/` is what was built. Run it against a build of that
commit.
