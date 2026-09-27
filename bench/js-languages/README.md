# `bench/languages` on node

`bench/languages` timed Geng on the BEAM against Erlang, Elixir and Gleam
(`docs/m2-beam-toptier.md` §TT10) and was what M2's speed work was measured
against. JavaScript had nothing like it. This is the same three pure workloads,
plus `split` alone, on node, and `docs/pre-m3-js.md` §JS1 reads it.

| directory | what |
|---|---|
| `geng/` | the fork, built with the default passes (no `inline` on JavaScript since D487) and again with `inline` |
| `stock/` | published gren 0.6.6 and `gren-lang/core` 7.4.2, the peer: the same ordered-tree `Dict` and the same language, with the upstream kernel |
| `plain/ref.js` | idiomatic JavaScript over `Map` and `String.prototype.split`: a ceiling, not a peer, since D444 keeps `Dict` ordered |
| `plain/flat-nodes.js` | a red-black insert over a node that wraps a record (Geng's and stock's) against a flat one (§JS4) |

`./run.sh [RUNS]` builds all of it and prints milliseconds per round. Every
program builds its input, then runs its workload 20 times; `Base` only builds
the input. A round is `(best wall time − best time of Base) / 20`, so node's
startup and the input are not in it. The answers are checked against
`plain/ref.js`'s before anything is timed.

Do not leave the fork's `GREN_BIN` or `GENG_BIN` exported for the stock build;
`run.sh` unsets them for it.

Node has to be devbox's (22): stock's kernel calls `Array.prototype.toSpliced`,
which the system's node 18 does not have.
