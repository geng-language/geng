# The `os` survey's measurements

`docs/m3-os.md`. Nothing here is built into Geng: each program measures one
question the survey asks, and the section it answers is in its header.

| file | measures | § |
|---|---|---|
| `census.py` | what the tree's `.geng` files use of `node`'s platform modules and `Stream`, by value and by project (`-v` lists the projects) | OS2 |
| `fsops.c`, `fsops.js` | a `stat`, and a walk that lists, stats and reads a tree, in place and through a worker thread natively, and with node's `Sync` and callback APIs | OS4 |
| `coldread.c` | one whole-file read, cold (its pages dropped with `posix_fadvise`) and cached | OS4 |
| `console.py`, `console/` | 100,000 `Console.write` calls natively and on node, to `/dev/null`, a file and a pipe: stdio's buffer against `write(2)` (D532), by running it with each version of `core`'s rows | OS15 |
| `path.py`, `path/` | 100,000 paths of 40 bytes through `Os.Path` natively and through `node`'s `FileSystem.Path` on node: parse, file name and extension, parent, append | OS17 |
| `walk.py`, `walk/` | `fsops.c`'s walk (list, metadata following links, read every file) written in Geng through `Os.Directory` and `Os.File` natively and through `node`'s `FileSystem` on node, over each directory given | OS19 |
| `spawn.c`, `spawn.js` | starting `/bin/true` and waiting for it with a heap held: `fork`+`execve` and `posix_spawn`, and node's `spawn` and `spawnSync` | OS5 |
| `spawn.py`, `spawn/` | the same written in Geng through `Os.Process` natively and through `node`'s `ChildProcess` on node, with each heap given: `spawn` and `waitForExit`, and `run` | OS20 |

Build the C with `gcc -O2 -o <out> <file>.c -lpthread` (with
`NIX_HARDENING_ENABLE=""` under devbox), and run the JavaScript with devbox's
node:

    ./fsops stat <path> 200000      node fsops.js stat <path> 200000
    ./fsops walk <dir>              node fsops.js walk <dir>
    ./coldread <file>...
    ./spawn <heap MB> 1000          node spawn.js <heap MB> 1000
    cc -O1 -o pty-end pty-end.c && ./pty-end   # m3-os.md §OS25: a pty master
