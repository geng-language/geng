# The embedding prototypes

`docs/m3-embed.md`'s prototypes: `lib/src/Main.geng`, a native program whose
C is compiled again as a shared library, and three hosts that load it.
`embed.py` builds them, under `.harness-work/embed/`; its docstring lists the
modes and flags.

    ./embed.py build
    ./embed.py so switch asm privategc
    cd ../../.harness-work/embed/switch-asm-privategc
    GENG_EMBED_STACK=16777216 ./host check       # or: crashes 1000, threads 8 20000,
                                                 #     time, startup, fork
    GENG_EMBED_STACK=16777216 ./gohost check     # or: signals, sigpwr, time

    ./embed.py two switch asm privategc          # two libraries in one process
    cd ../two-switch-asm-privategc && GENG_EMBED_STACK=16777216 ./host2

| file | what it is |
|---|---|
| `embed_rt.c` | the boundary: D20's lock, D21's jump, the handle table, the fault handler, and the ways of reaching the library's stack |
| `exports.c`, `probe.h` | what a generator would write for `Main`'s exports, by hand |
| `geng_embed.h` | F5's layers 0 and 2, prefixed |
| `host.c`, `host2.c`, `gohost/` | the hosts |

`privategc` fetches Boehm 8.2.12's release once, checked by its SHA-256. The
hosts are built by devbox's compiler: the library links devbox's glibc 2.42,
which a host on the system's 2.39 cannot load (§EM9).
