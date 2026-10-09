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

    ./embed.py so runtime                        # the runtime's own boundary,
                                                 # packages/c-backend/runtime's
                                                 # geng_embed.c (§EM16); also
                                                 # `system`, `noreserve`, `stress`
    GENG_EMBED_STACK=16777216 ./host unusable    # D618's status, `runtime` only

    ./embed.py generated                         # generated/src/Lib.geng as the
                                                 # library `gen`, by `geng make`
                                                 # alone (§EM17, §EM18); also
                                                 # `system`
    cd ../../.harness-work/embed/generated && ./host && ./gohost
    ./embed.py generated system                  # and from Python, its signatures
    python3 generated/pyhost.py \               # read from gen.h (§EM20)
        ../../.harness-work/embed/generated-system check
                                # or: raises, answers, borrow 8 2000,
                                #     hoard 1000000 lend, finalizers 200,
                                #     forkthreads 200

    ./embed.py two switch asm privategc          # two libraries in one process
    cd ../two-switch-asm-privategc && GENG_EMBED_STACK=16777216 ./host2

    # Python (§EM14): the system's compiler and glibc, which the system's
    # Python can load
    ./embed.py so switch asm privategc system
    GENG_EMBED_STACK=16777216 python3 pyhost.py \
        ../../.harness-work/embed/switch-asm-privategc-system check
                                # or: crashes 200, threads 8 5000, fork,
                                #     faulthandler, time; `two` against
                                #     `embed.py two ... system`'s directory

| file | what it is |
|---|---|
| `embed_rt.c` | the boundary: D20's lock, D21's jump, the handle table, the fault handler, and the ways of reaching the library's stack |
| `exports.c`, `probe.h` | what a generator would write for `Main`'s exports, by hand |
| `geng_embed.h` | F5's layers 0 and 2, prefixed |
| `host.c`, `host2.c`, `gohost/`, `pyhost.py` | the hosts |
| `generated/` | a `host` module, and a C and a Go host against the header `geng make` writes for it, every export, maker, reader and caller (§EM17, §EM18), and a Python host typed from that header (§EM20) |

`privategc` fetches Boehm 8.2.12's release once, checked by its SHA-256. The
hosts are built by the library's compiler: devbox's links glibc 2.42, which a
host on the system's 2.39 cannot load (§EM9), and `system` the system's.
