# Reading a stage

`docs/m3-bytes-access.md` §BA15 and §BA16: what reading Core's wire format
costs, part by part, the floor a reader on `Bytes.get` starts from, and whether
`canonical`'s comparison and its `Diagnose` mode accept the same files.

| file | what |
|---|---|
| `src/Walk.geng` | the columns: `read`, `canonical`, `decode`, `strict`, `diagnose`, `decode-encode`, `walk-decode`, `walk-get`, and `agree`, a count |
| `src/Schema.geng` | which fields of `v7.proto` hold messages; written by `gen.py`, do not edit |
| `src/Run.geng` | one column, timed, best of N |
| `native/`, `node/` | the drivers, over `os` and over node's `FileSystem` |

`./run.py [--runs N] [--stage DIR]` builds `bench/native-self`'s passed stage
(or reads the one `--stage` names), builds the program natively under clang and
for node, and runs each column in a process of its own, so that no column
collects a heap another left behind. `protobuf` is copied into the work
directory with `Protobuf.Decode` exposing `strictOnly` and `diagnoseOnly`, the
two modes `canonical` uses, for the `strict`, `diagnose` and `agree` columns;
nothing else in the copy differs. The answers have to agree across targets,
and the two walkers with each other, before a time is printed.

`./gen.py` rewrites `src/Schema.geng` when the schema changes.
