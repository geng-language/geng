# The environment variables the toolchain reads

A survey, written 2026-12-18 at geng-lang `31ee8aefd`, of every environment
variable that the compiler, the programs it builds, the standard library and
the scripts beside them read. It is the list to decide from, not a user
page: which variables a user should be told about, which stay developer
switches, and what to change before they are presented.

**How the list was made.** Every read in each language was searched for, and
each hit was read in context:

- Haskell: `lookupEnv`, and the helpers built on it (`nonEmpty`, `isSet`,
  `dirFromEnv`, `fromEnv`);
- the Geng front end: `Dict.get`/`Dict.member` on the environment
  `Node.getEnvironmentVariables` gives it, and every upper-case string
  literal in `compiler/src`;
- JavaScript: `process.env`;
- C: `getenv`, `secure_getenv` and `GetEnvironmentVariable`;
- Erlang: `os:getenv`;
- shell and Python: `${X:-…}` and `os.environ`.

`bench/` and `corpus/` were left out; they are measurements and fixtures, not
the toolchain. Names that are only C macros (`GENG_GC_STRESS`, `GENG_RESERVE`,
`GENG_ORACLE`, `GENG_STACK`) are compile-time `-D` settings, not environment
variables, and are not listed.

**Who reads it.** *FE* is the Geng front end (`compiler/src`, run by node);
*BE* is the Haskell backend (`compiler/geng`), which the front end starts as a
child with its own environment plus what it adds. *Program* is a program Geng
built, at run time.

**Set or empty.** Three conventions are in use, and the tables say which
applies:

- *non-empty*: an empty value counts as unset;
- *present*: any value counts, an empty one too;
- *exact*: only the value named, such as `1`.

## 1. Installing and running `geng`

| variable | read by | value | what it does |
|---|---|---|---|
| `GENG_BIN` | FE | path | The backend binary. When it is unset, the front end looks for the backend in the cache root, and nothing is downloaded. The install's launcher sets it to `lib/geng/bin/geng-backend` (`release/tree/build.sh`). In a checkout, it points at `compiler/geng`. |
| `GENG_STD` | FE, `bootstrap.js`, `build_front_end.sh` | directory | The standard library. When it is unset, the front end uses the `std` beside the directory it runs from. The launcher sets it. `core` is found here, as are the packages that no manifest lists. |
| `GENG_HELP` | FE | directory | Where `geng help`'s pages are. When it is unset, the front end uses the `help` beside it. The launcher sets it. |
| `GENG_HOME` | FE, BE | directory | The compiler's home: package sources, the backend and the build caches. When it is unset, it is the platform's cache directory plus `geng`. The front end always passes its choice to the backend, so both keep one home (Dgmk95). The site's docs mention it. |
| `XDG_CACHE_HOME` | FE, BE | directory | Linux: where the home goes when `GENG_HOME` is unset (`~/.cache` otherwise). The backend uses `getXdgDirectory`, which reads it too. |
| `LOCALAPPDATA` | FE | directory | Windows: the same, falling back to `~/AppData/Local`. macOS uses `~/Library/Caches` and reads no variable. |
| `GENG_CACHE_KEEP_DAYS` | BE | digits | How many days an unused cache directory is kept before pruning. The default is 30, and a value that is not all digits gives 30. The site's docs mention it. |
| `XDG_CONFIG_HOME` | FE | directory | Where the user's `geng/config.toml` (`[sources]`) is; `~/.config` otherwise. Help mentions it. |
| `HOME` / `USERPROFILE` | FE (via node's `os.homedir`) | directory | The fallback for the three above. |
| `NO_COLOR` | FE, BE | non-empty | No color. The front end decides once and hands the backend `NO_COLOR=1` or `FORCE_COLOR=1`. |
| `FORCE_COLOR` | FE, BE | FE: non-empty and not `0`; BE: present | Color even when the output is not a terminal. |
| `GENG_DEP_ERRORS` | BE | present | Prints a dependency's compile errors, instead of the one-line "one of its modules does not compile" (§TT37). The site and CLAUDE.md mention it. |

**Git, when `geng` fetches packages.** The front end runs git with the user's
environment plus three variables, each added only if the user hasn't set it.
Setting one yourself replaces Geng's default:

| variable | Geng's default | why |
|---|---|---|
| `GIT_TERMINAL_PROMPT` | `0` (always set) | git never stops to ask for a password. |
| `GIT_SSH_COMMAND` | `ssh -o BatchMode=yes -o ConnectTimeout=15` | ssh doesn't prompt either, and gives up on a host that doesn't answer. |
| `GIT_ALLOW_PROTOCOL` | `file:git:http:https:ssh` | No `ext::` or other transports run commands. |

## 2. Building native programs

All of these are read by the front end. The table under `geng help native`
documents the first six.

| variable | value | what it does |
|---|---|---|
| `GENG_CC` | program | The C compiler. Unset, the first of `clang`, `gcc` and `cc` on `PATH` is used; on Windows, `x86_64-w64-mingw32-clang`. |
| `GENG_CXX` | program | The C++ compiler and linker for a package with C++. Unset, it is derived from `GENG_CC` (`gcc`→`g++`, `clang`→`clang++`, `cc`→`c++`), or else `clang++`. |
| `GENG_CFLAGS` | words | Added after the optimization level, so an `-O` in it wins. Split on spaces, with no quoting. |
| `GENG_CXXFLAGS` | words | Added after the C flags for C++. |
| `GENG_LDFLAGS` | words | Added to the link. |
| `GENG_PKG_CONFIG` | program | The `pkg-config` for a package's system libraries. |
| `GENG_LLVM_PROFDATA` | program | `llvm-profdata` for profile-guided builds (`geng help profile`). |
| `PATH` | | Searched for the C compiler when `GENG_CC` is unset (not on Windows). |
| `NIX_HARDENING_ENABLE` | | Not read: the front end *sets* it to empty for one compiler run (`Native.geng:2306`), so that Nix's wrapper doesn't add its flags. |

`geng profile` adds three of its own, which `geng help profile` documents:
`GENG_VALGRIND`, `GENG_ADDR2LINE` and `GENG_PERF`. Each names the tool to run
in place of the one on `PATH`.

## 3. Building for the BEAM

All of these are read by the front end. The order is D390's: the flag, then
the variable, then the bare name on `PATH`.

| variable | value | what it does |
|---|---|---|
| `GENG_ERLC` | program | `erlc`, after `--erlc`. |
| `GENG_ESCRIPT` | program | `escript`, after `--escript`. |
| `GENG_ERL` | program | The `erl` that `geng test` starts an application's tests with. When it is unset, the `erl` beside the resolved `escript` is used, or `erl` on `PATH`. |
| `ERL_LIBS` | path list | Read to extend it: the build puts its library directories in front and keeps the user's value after them. |

## 4. The checkers' reports and switches

These are user-facing, and `geng help refinements` and `geng help quadratic`
document the first five. The front end runs the checkers, so most of them are
read there. A few reach the backend too, because the front end passes the
environment on.

| variable | read by | value | what it does |
|---|---|---|---|
| `GENG_REFINE_JSON` | FE | file | Writes every goal checked, as JSON. |
| `GENG_REFINE_SUMMARY` | FE | file | Writes the goals grouped by what was asked. |
| `GENG_REFINE_PROFILE` | FE | file (present) | Writes the checker's work, by goal. Present also turns profiling on. |
| `GENG_REFINE_EXPLAIN` | FE | present | Each refinement error names the values in its counterexample. |
| `GENG_QUAD_REPORT` | BE | file | Lists the quadratic shapes (`geng help quadratic`). |
| `GENG_REFINE_REPORT` | FE | file | The refinement report as text. Not in help. |
| `GENG_REFINE_QUERIES` | FE | file (present) | Writes the solver queries. Present also asks the worker to keep them. Not in help. |
| `GENG_REFINE_ERRORS` | FE | file | Writes the refinement errors as laid out. Not in help. |
| `GENG_OWN_ERRORS` | FE | file | Writes the ownership errors. Not in help. |
| `GENG_OWN_REPORT` | FE, BE | file (FE), non-empty (BE) | Appends the ownership checker's lines. In the backend, it also stages every build for the check. Not in help. |
| `GENG_REFINE_CORE` | FE: present; BE: non-empty | flag | Checks `core`'s goals too, and stages all of `core`. |
| `GENG_REFINE_EVERY_MODULE` | FE: present; BE: non-empty | flag | Checks every module, not only those that owe a check. |
| `GENG_UNCHECKED_REFINEMENTS` | FE: present; BE: non-empty | flag | A goal the checker didn't prove no longer stops the build, and stderr says so on every build. It never lets an ownership refusal through (D977). |

## 5. What a built program reads at run time

### Geng's own

| variable | where | value | what it does |
|---|---|---|---|
| `GENG_LOG_LEVEL` | JS (`std/log` `Log.js`), native (`geng_log.c`) | `debug`, `info`, … | The `Log` threshold, `notice` unless set. On the BEAM, OTP's `logger` configuration decides instead (`sys.config`). |
| `GENG_GC_PAUSES` | native runtime | file | Writes each collection's wall time at exit (`geng help native`). |
| `GENG_NURSERY` | native runtime | bytes | The nursery budget, 4 MiB unless set. Not in help. |
| `GENG_NURSERY_STATS` | native runtime | file | Writes the nursery's counters at exit. Not in help. |
| `GENG_EMBED_STACK` | native library (`geng_embed.c`) | bytes ≥ 1 MiB | An embedded library's stack, 1 GiB unless set; for the harness's crash tests. |
| `GENG_SIMULATION_SEED`, `GENG_SIMULATION_LATE`, `GENG_SIMULATION_START` | JS built with `--simulate` | numbers | Seed (1), how late a timer fires in ms (0), and `Time.now` at time 0 (2030-01-01). The simulation's own config, `globalThis.__gengSimulation`, wins over these. |

The four native runtime variables are read with `secure_getenv` on glibc, so
a setuid or setcap program ignores them (security review N4: the report files
would be written with that privilege to a path the caller chose).

### Boehm's, in every native program

The vendored Boehm collector (`internal/c-backend/boehm`) is built with its
environment reads on, so every native program honors its 33 variables:

> `GC_ABORT_ON_LEAK`, `GC_ALL_INTERIOR_POINTERS`, `GC_BACKTRACES`,
> `GC_COLLECT_AT_MALLOC`, `GC_DISABLE_INCREMENTAL`, `GC_DONT_GC`,
> `GC_DUMP_REGULARLY`, `GC_ENABLE_INCREMENTAL`, `GC_FIND_LEAK`,
> `GC_FINDLEAK_DELAY_FREE`, `GC_FORCE_UNMAP_ON_GCOLLECT`,
> `GC_FREE_SPACE_DIVISOR`, `GC_FULL_FREQUENCY`, `GC_IGNORE_GCJ_INFO`,
> `GC_INITIAL_HEAP_SIZE`, `GC_LARGE_ALLOC_WARN_INTERVAL`, `GC_LOG_FILE`,
> `GC_LOOP_ON_ABORT`, `GC_MARKERS`, `GC_MAXIMUM_HEAP_SIZE`,
> `GC_NO_BLACKLIST_WARNING`, `GC_NPROCS`, `GC_ONLY_LOG_TO_FILE`,
> `GC_PAUSE_TIME_TARGET`, `GC_PRINT_ADDRESS_MAP`, `GC_PRINT_BACK_HEIGHT`,
> `GC_PRINT_STATS`, `GC_PRINT_VERBOSE_STATS`, `GC_RETRY_SIGNALS`, `GC_TRACE`,
> `GC_UNMAP_THRESHOLD`, `GC_USE_ENTIRE_HEAP`, `GC_USE_GETWRITEWATCH`

None of these is documented, and some of them (`GC_DONT_GC`, `GC_ENABLE_INCREMENTAL`,
`GC_FIND_LEAK`) change how a Geng program behaves. See §9 item 4.

### The standard library's, which follow the platform

| variable | where | use |
|---|---|---|
| `TZ`, `TZDIR` | `core` time, native and BEAM | The local zone, and where the zone files are. |
| `TMPDIR` | `os` (Linux) | The temporary directory. |
| `HOME` (Linux), `USERPROFILE` (Windows) | `os` | The home directory. |
| `PATH` | `os` and `node` `ChildProcess` | Resolving a program to spawn. |
| `PATHEXT`, `comspec` | `node` `ChildProcess` (Windows) | Which extensions run, and the shell. |
| `NO_COLOR` | `argparse-node/-os/-beam`, `test-runner-node/-os`, `tools/format`, `tools/coverage` | No color (*present*: any value). |

A program's own reads through `Node.getEnvironmentVariables`,
`Os.Env.getEnvironmentVariables` and `Beam.getEnvironmentVariables` are its
own business, and are not listed.

## 6. Between the front end and the backend

The front end sets these for the backend; the user isn't meant to. Since
`startBackend` (`Main.geng:3183`), the first nine are *scrubbed*: each one
the front end didn't set for this run is passed as empty, so a value in the
user's shell never reaches the backend.

| variable | set by | what it tells the backend |
|---|---|---|
| `GENG_REFINE_STAGE` | refine check | The directory to stage Core in for the checker. It also holds the build's "Success!" (`Make.hs`). |
| `GENG_REFINE_HOLD` | refine check | After staging, print the staged line and wait for `go` on stdin (D876). |
| `GENG_REFINE_CHECKED` | refine check | The front end's check ran, so the build may go on. |
| `GENG_REFINE_VERDICTS` | refine check | The file of verdicts to fold into the documentation. |
| `GENG_OWN_CHECKER` | every build | The checker script, whose bytes key the ownership records. Without it or `GENG_OWN_REPORT`, a program build is refused as unchecked. |
| `GENG_OWN_STAGE` | `package docs/diff/bump/validate` | Where to stage for the ownership facts. |
| `GENG_OWN_FACTS` | the same, and refine | The facts file to put into docs. |
| `GENG_OWN_PACKAGES` | workspace builds | Lines of package name, a tab, and directory: errors in those packages are printed with their file paths. |
| `GENG_PROJECT_CACHE` | `geng test` | The cache directory for a build that isn't the project's own (`.geng/test/<runtime>/`, Dnene123). |
| `GENG_HOME` | always | See §1. Set, not scrubbed. |
| `GENG_STAGE_WRITE` | BEAM and native builds | `passed:<dir>`: stop after the passes and write the Core there, since the BEAM and C backends are Geng code. These builds **refuse to start** when `GENG_STAGE_WRITE` or `GENG_STAGE_READ` is already set, rather than override a developer's setting. |

## 7. Compiler developers' switches (backend)

All of these are read once per process. A user is never told about them; the
harness and `geng profile` set some.

| variable | value | what it does |
|---|---|---|
| `GENG_DUMP_IR` | directory (empty = `.`) | Writes each module's Core as it is compiled. |
| `GENG_DUMP_PROGRAM_IR` | directory | The whole program's Core, before the passes. |
| `GENG_DUMP_PASSED` | directory | The program's Core after the passes, as text and wire. |
| `GENG_DUMP_WIRE` | directory | The encoded modules. |
| `GENG_DUMP_TYPES` | module list | Show node types in these modules' dumps. |
| `GENG_DUMP_LINK` | file | A summary of the linked program. |
| `GENG_DUMP_PRIMS` | file | Which primitives the program reaches (D337). |
| `GENG_DUMP_PRIM_JS` | file | Each numeric primitive's JavaScript, for `beam-prim-diff`. |
| `GENG_LINK_ROOTS` | `exports` | Link from every export instead of `main`; for measurement. |
| `GENG_CORE_PASSES` | `none` or a list | Which Core passes run. |
| `GENG_SPECIALIZE_STRICT` | `1` | Refuse a program that still has a witness (D127). |
| `GENG_MONO_STRICT` | `1` | Refuse a type variable left after mono (D491). |
| `GENG_EXTERN_BODIES` | `1` | Compile externs as their Geng bodies (D225). |
| `GENG_WIRE` | `1` | Round-trip every module through the wire format (D90). |
| `GENG_WIRE_READ` | file | Decode one wire file, print it, and exit. |
| `GENG_STAGE_READ` | `stage:dir` | Start the build at a stage. A malformed value is fatal. |
| `GENG_STAGE_WRITE` | `stage:dir` | Stop after a stage and write it. |
| `GENG_CORE_LINT` | non-empty | Lint the Core between passes. |
| `GENG_CHECK_NODE_TYPES` | non-empty | Check node types against the checker's. |
| `GENG_SPECIALIZE_REPORT` | file | Bindings left with witnesses (`suites.py`, D356). |
| `GENG_INLINE_REPORT` | file | The calls Inline left as calls; `geng profile` sets it (D1005). |
| `GENG_INPLACE_REPORT`, `GENG_DROP_REPORT`, `GENG_APPEND_REPORT` | file | What the InPlace pass did. |
| `GENG_ARRAYTR_CENSUS`, `GENG_FLOATIN_CENSUS`, `GENG_FOLDSPEC_CENSUS`, `GENG_TRANSIENT_CENSUS` | file | Pass censuses. |
| `GENG_CORE_FINGERPRINT` | file | Writes `core`'s fingerprint, for `harness/refine.py`. |
| `GENG_BOOTSTRAP` | directory | The front end's first build in `build_front_end.sh`, which is neither refinement- nor ownership-checked. It counts only when it names the binary's own directory and the build runs from there. It says so on stderr. |

## 8. Scripts beside the toolchain

These aren't the toolchain, and are listed so that the list is complete.

- **`compiler/build_front_end.sh`** sets `GENG_STD` (keeping one already
  set), `GENG_BIN` and `GENG_BOOTSTRAP`.
- **`compiler/bootstrap.js`** reads `GENG_STD`, and sets `GENG_BOOTSTRAP` and
  `NO_COLOR`.
- **`release/tree/build.sh`** writes the launcher, which keeps any
  `GENG_BIN`, `GENG_STD` and `GENG_HELP` already set.
- **`release/`**:
  - `GENG_GATE_OUT` and `GENG_APPS_OUT` are where the logs go;
  - `GENG_LANG` is the checkout `apps.sh` builds against;
  - `GENG_VERSION` is passed into the gate's container;
  - `PURITTY`, `SALOON` and `OHNOTYPE` are the sibling checkouts.
- **`harness/`**:
  - `GENG_RUN_CFLAGS` is added to `geng-c`'s flags;
  - `GENG_GATES_REMOTE` is `gates.py`'s default for `--remote`;
  - the harness also reads `GENG_GHC_LOG`, `GENG_APP`, `FUZZ_PROJECT_KEEP`,
    `FUZZRUN_TOKEN`, `REC_DIR` and `TZ`.
- **`std/format/tests`** reads `GREN_FORMAT_NODE`.
- **`tools/coverage/run-coverage.sh`** sets `GENG_BIN` and `GENG_STD`.

## 9. Things found, for the decision

1. **`NO_COLOR` has two rules.** The front end and the backend count it only
   when it is non-empty, which is what no-color.org asks. `argparse`, the test
   runners, `tools/format` and `tools/coverage` count it when it is present
   (`Dict.member`), so `NO_COLOR=` turns color off there and not in `geng`.
   `FORCE_COLOR=0` is "off" in the front end and "on" in the backend. That
   difference never shows, since the backend only ever sees the front end's
   `1`.
2. **Present versus non-empty in the refinement switches.**
   `GENG_REFINE_CORE`, `GENG_REFINE_EVERY_MODULE` and
   `GENG_UNCHECKED_REFINEMENTS` are *present* in the front end and
   *non-empty* in the backend. With `GENG_REFINE_CORE=` (empty), the front end
   asks for `core`'s goals while the backend stages only what owes a check. I
   haven't run this; it is what the code says.
3. **About half the user-facing ones are undocumented for users.** `geng help`
   names most of §2, the first five of §4, and `GENG_GC_PAUSES` from §5. The
   site names `GENG_HOME`, `GENG_CACHE_KEEP_DAYS` and `GENG_DEP_ERRORS`, and
   INSTALL.md names `GENG_BIN`, `GENG_STD` and `GENG_HELP`. Nothing names:
   - from §3: `GENG_ERLC`, `GENG_ESCRIPT`, `GENG_ERL`;
   - from §4: `GENG_REFINE_REPORT`, `GENG_REFINE_QUERIES`,
     `GENG_REFINE_ERRORS`, `GENG_OWN_ERRORS`, `GENG_OWN_REPORT`,
     `GENG_REFINE_CORE`, `GENG_REFINE_EVERY_MODULE`,
     `GENG_UNCHECKED_REFINEMENTS`;
   - from §5: `GENG_LOG_LEVEL` (the `Log` module's docs do mention it),
     `GENG_NURSERY`, `GENG_NURSERY_STATS`, and the simulation's three;
   - `XDG_CACHE_HOME` and `LOCALAPPDATA`.

   There is no single page.
4. **Boehm's `GC_*` variables reach every native program through plain
   `getenv`.** `geng.c` reads its own settings with `secure_getenv` so that a
   setuid program can't be made to write a file. Boehm's `GC_LOG_FILE`
   reaches `open(name, O_CREAT|O_WRONLY|O_APPEND)` in `misc.c:1058`: no
   `secure_getenv`, and no `O_NOFOLLOW`. That is the case N4 closed for Geng's
   own variables. `GC_DONT_GC` and `GC_ENABLE_INCREMENTAL` can also change a
   program's memory behavior in ways the nursery wasn't measured against.
   Building Boehm with `-DNO_GETENV` would turn all of them off. That would
   also drop `GC_MARKERS`/`GC_NPROCS`, which someone might want, so it is a
   decision, not a fix.
5. **The scrubbing in §6 covers nine of the hand-off variables, not all of
   them.** `GENG_OWN_REPORT`, `GENG_QUAD_REPORT` and every §7 switch pass from
   the user's shell to the backend. That is how the harness drives them. It
   also means a stray `GENG_CORE_PASSES=none` or `GENG_WIRE=1` left in a shell
   quietly changes every build, and nothing says so. The two exceptions are
   `GENG_STAGE_*`, which BEAM and native builds refuse, and the unchecked
   switches, which announce themselves on stderr.
6. **`GENG_LOG_LEVEL` is JS and native only**, by design: on the BEAM,
   `logger`'s own configuration decides. A user page would have to say so.
7. **Spelling of the values.**
   - §2's flag variables are split on spaces with no quoting, so a path with
     a space can't be given.
   - `GENG_CACHE_KEEP_DAYS` falls back to 30 on a bad value and says nothing.
   - `GENG_STAGE_*` is fatal on a bad value.
   - The dump directories treat empty as `.`.

   That makes three policies for a malformed value.
