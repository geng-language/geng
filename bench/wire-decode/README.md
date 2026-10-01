# Reading a stage

`docs/m3-bytes-access.md` §BA15 and §BA16: what reading Core's wire format
costs, part by part, and the floor a reader on `Bytes.get` starts from. §BA16's
`strict`, `diagnose` and `agree` columns went with the modes they measured
(D550, §BA17); the agreement is `harness/wire.py`'s check 9 now.

| file | what |
|---|---|
| `src/Walk.geng` | the columns: `read`, `canonical`, `decode`, `decode-encode`, `walk-decode`, `walk-get` |
| `src/Schema.geng` | which fields of `v7.proto` hold messages; written by `gen.py`, do not edit |
| `src/Run.geng` | one column, timed, best of N |
| `native/`, `node/` | the drivers, over `os` and over node's `FileSystem` |

`./run.py [--runs N] [--stage DIR]` builds `bench/native-self`'s passed stage
(or reads the one `--stage` names), builds the program natively under clang and
for node, and runs each column in a process of its own, so that no column
collects a heap another left behind. The answers have to agree across targets,
and the two walkers with each other, before a time is printed.

`./gen.py` rewrites `src/Schema.geng` when the schema changes.
