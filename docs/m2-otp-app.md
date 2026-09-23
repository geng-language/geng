# M2 · A `beam` build as an OTP application: a survey

Status: **survey, written 2026-09-23, before any code.** Gilbert asked whether
Geng on the BEAM takes part in OTP releases, and then asked for it to be
supported, with as much of the BEAM's normal output as possible. This document
measures what a `beam` build is against what OTP and its build tools expect,
and ends with the questions to decide.

Every row was measured by `bench/otp-app/run.sh`, which makes three Geng
library builds and runs two probes over them: `probe.escript` with OTP's own
tools (`systools`, `beam_lib`, `erl -boot`) on this repository's OTP
27.3.4.17, and `otp.sh` with `rebar3` 3.27.0 and Elixir 1.20.4 on OTP 28
(erts 16.4.0.5), which is `~/prj/beam-experiment`'s devbox, since this one has
neither. Gleam 1.18.1, from the same devbox, is the comparison. Fork at
`7eb11938`, geng-lang at `1f1d2f9`.

Governing decisions: **R1** (a specialized copy is compiled into its caller),
**D371** (no single-module reload; a running program is upgraded by replacing
the whole build), **D384** and **D388** (a build writes an escript and
`<output>.ebin/`), **D399** (a library build), **D418** (`erlang-libraries`),
**D426** (a build compiles every Geng module of the project), and **D430** (a
source ends with its tree's root).

---

## OA1 · What "normal output" is on the BEAM

What an Erlang, Elixir or Gleam project hands the rest of the ecosystem, from
least to most:

| output | what it is | who makes it |
|---|---|---|
| an **OTP application** | `<name>-<vsn>/ebin/` with the `.beam` files and `<name>.app`, the resource file naming the application's version, modules, the applications it needs, and its start module if it has one; `priv/` and `include/` beside | every build tool |
| a **release** | a set of applications at fixed versions, a `.rel`, a `.boot` script, `sys.config` and `vm.args`, usually with the runtime, and a start script (`start`, `foreground`, `daemon`, `eval`, `stop`, `upgrade`) | `systools` (OTP), relx (in `rebar3`), `mix release` |
| an **upgrade** | an `.appup` per changed application and a `relup` per release step, applied to a running node by `release_handler` | `systools`, `rebar3 relup` |
| a **dependency** | an application another project's build tool can take: source with a `rebar.config` or `mix.exs`, or a Hex package | `rebar3`, `mix`, `gleam` |

What a `beam` build writes today is an escript and `<output>.ebin/` holding
`.beam` files and, for some of them, their `.erl` (D384, D388), or only the
directory for a library (D399). That is the raw material of the first row, not
the row. There is no `.app` file, so nothing above it can take a Geng build as
it stands.

## OA2 · What a build is, measured

### OA2.1 · Its modules, and which are the build's own

A build's modules are named `<package>@<Module>` for Geng code
(`app@Counter`, `core@Basics`,
`github_dcom@geng_hlanguage@beam@Beam@Server`), and by their own names for the
carried runtime (`geng_rt`, `geng_prim`, `geng_in`) and for each package's
`erlang` rows (`geng_server`, `geng_core_random`, …). `run.sh` builds two
libraries of one project, `Counter` and `Other`, and compares every module the
two have in common by its code (`beam_lib:md5`, which leaves out the compile
information):

| | modules |
|---|---|
| in `Counter`'s build | 21 |
| in `Other`'s build | 30 |
| in both | 21 |
| in both, with different code | **2**: `core@Basics`, `core@Bitwise` |

A pair of earlier builds (the interop cases `probe-server-stop` and
`server-monitor`) differed in `core@Basics`, `core@Task` and `Beam.Server`
out of 18 in common. **Which ones differ depends on what each build reaches, and
any of the Geng-compiled ones can**, because the specializer writes each copy
into its caller (R1) and the link keeps only what the build reaches. The
hand-written ones never differ in code, the runtime's and the rows' alike.
Byte for byte every module differs between the two workspaces, since `erlc`
records the source's path in the `.beam`; that is a reproducibility question
of its own, not this document's.

**This is the fact the rest of the design turns on, and it is where Geng is not
Gleam.** Gleam compiles each package on its own, so each is an OTP application
of its own: its build directory holds `gleam_stdlib`, `gleam_otp` and every
other dependency as a separate `ebin/` with a separate `.app`, whose
`applications` list is the package's dependencies, and two Gleam programs in
one release share `gleam_stdlib` as one application. A Geng package's modules
are the build's, not the package's, so **a Geng build is one application, core
and runtime included**, or it is nothing OTP can share.

D426 makes it wider still: `Other`'s build holds `app@Counter`, since a `beam`
build compiles every Geng module of the project.

### OA2.2 · The Erlang in it

The `.ebin` directory keeps the `.erl` for the generated modules and the
carried runtime, 9 of 22 in one build, and **not for the rows**, whose source
stays in each package's `src/Ext` and whose `.beam` alone is copied. A build
tool that compiles from source (§OA4) has to be handed both.

### OA2.3 · What it needs from OTP

The applications a build's modules call, from each module's imports:

| application | modules called | from |
|---|---|---|
| `erts` | `erlang`, `persistent_term`, `atomics` | the runtime |
| `kernel` | `code`, `file`, `os` | the runtime, the rows |
| `stdlib` | `lists`, `maps`, `io`, `unicode`, `gen_server`, `proc_lib`, `sys`, `queue`, `array`, `binary`, `calendar`, `math`, `string`, `io_lib` | the runtime, the rows |
| **`crypto`** | `crypto:strong_rand_bytes/1` | `core`'s `Random` row, in **every** build |

`crypto` is the one that matters. The row's own comment says it "needs no
application started", which is true, but a release that does not *include*
`crypto` does not have its modules: booted in embedded mode, the way a release
runs, **`Random.seedFromEntropy` fails with `undef crypto:strong_rand_bytes`**,
and succeeds once `crypto` is in the `.app`'s `applications` (§OA3). So the
list cannot be written as `[kernel, stdlib]`; it is computed from what the
build calls, and `erlang-libraries`' applications (D418) join it.

### OA2.4 · What names it

An application's manifest has `geng`, `runtime`, `target` and
`source-directories` (`m1b-manifest.md` §MF8.1), and **no name and no
version**. A package has both, but a build is not a package's. OTP needs both,
for the directory `<name>-<vsn>`, the `.app` and the `.rel`.

## OA3 · A release, with OTP's own tools

`probe.escript` writes an `.app` for each library build by hand, with the
modules the build wrote, and makes releases of them with `systools`:

| what | answer |
|---|---|
| `make_script` for a release of `Counter`'s build | `ok` |
| `make_script` for a release of both builds | **refused, `duplicate_modules`, 21 of them** — `app@Counter`, every `core@` module both have, the runtime, every row |
| boot it, `-mode embedded`, and call the Geng server twice | `embedded`, `0`, `1` |
| the same, then `Seed`, with `crypto` not in the release | `{undef, crypto, strong_rand_bytes}` |
| with `crypto` in the `.app` and the release | `2` |
| `init:stop(3)` in a booted release | the node exits with status **3** |

Three findings. **A Geng build is an ordinary OTP application once it has an
`.app`**, and embedded mode, which loads only what the `.app` lists and never
loads on demand, holds it: `geng_server` calls the callback module by name,
and it is listed. **Two Geng builds cannot share a release**, and `systools`
says so before anything runs, naming every module; the rule "one Geng build to
a release" is OTP's to enforce, as "one build to a node" was D371's. And
**`init:stop(Status)` carries a status out of a release**, which is what a
`main` is for.

A `main` in a release is where the escript's shape does not carry.
`geng_main:main/1` and `Beam.exitWithCode` call `erlang:halt/1`, which ends the
node without stopping its applications: no supervisor's shutdown, no
`terminate`, no logger flushed. In a release the node is the release's, and
the orderly exit is `init:stop/1`, which stops every application in reverse
order and then exits with the status. Measured the other way too: a supervisor
started outside any application is not shut down by `init:stop`, it is killed
after the applications have stopped, so a `main` in a release should run under
its application's own supervisor, not beside it.

## OA4 · `rebar3` and `mix`

`otp.sh` hands a Geng build to `rebar3` as a checkout (`_checkouts/counter`):
a `src/` of the Erlang the build wrote plus the rows' Erlang from each
package's `src/Ext`, a one-line `rebar.config`, and an `.app.src` by hand.

| what | answer |
|---|---|
| `rebar3 tar` of an Erlang application `host` whose supervisor runs the Geng server, with `counter` as a dependency | compiles the generated Erlang on **OTP 28** with no errors and assembles the release |
| relx's start script: `daemon`, then `eval` a call to the server | the server answers `0`, `1`, `2` (entropy); `which_applications` has `counter`, `crypto` |
| `mix release` of an Elixir project with the same checkout as `{:counter, path: …, manager: :rebar3}` | `ex eval 'Ex.count()'` answers `{0, 1}` |

**The generated Erlang is ordinary Erlang**, and both build tools take it
without complaint, on an OTP one major version past the one Geng pins. What
had to be done by hand is what a build would do: gather the rows' `.erl`,
which the build does not keep (§OA2.2); write the `.app.src`; and put an
`.appup` in `ebin/`, since `rebar3` did not make one from a checkout's
`src/*.appup.src`.

## OA5 · An upgrade is D371, and OTP's shape of it has a hole

D371 says a running Geng program is upgraded by replacing the whole build.
OTP's instruction for that is `restart_application` in the application's
`.appup`, and `rebar3 relup` expands it to: load every module of the new
version, `application:stop`, **`brutal_purge` every module of the old one** —
Geng's, the runtime's and the rows' — and start the application again.
`otp.sh` upgrades the running `host` release from `Counter` at step 0 to a
second build at step 1000, through relx's `upgrade`:

| | the server's pid | its three answers |
|---|---|---|
| 0.1.0 | `<0.311.0>` | `0`, `1`, `2` |
| after `upgrade 0.2.0` | **`<0.311.0>`** | `1002`, `1003`, `1004` |

The upgrade succeeds, and it is the hazard D371 was written against: **the
server kept its pid and v1's state, and runs v2's code on it.** It belongs to
`host`'s supervisor, not to `counter`, so restarting `counter` does not touch
it, and a brutal purge kills only a process running a purged module, which a
`gen_server` between calls is not. Here the state is an `Int` and v2 reads it
the same way; a v2 whose state had another representation would meet v1's
value, which is exactly the "values built by two versions of the code meet in
one process" of §BM7.

Measured by hand with `probe-server-stop`'s `Holder` (the probe's scripts are
not kept): after the same upgrade the server lived on, and **the `Source` and
the `Time.every` ticker in its state were dead**, since their processes were in
purged runtime code. Since D430 a read of such a source answers `Nothing`, so
the server does not crash; it goes quiet.

So "replace the whole build" is `restart_application` only when **every
process running Geng code belongs to the Geng application**: its servers under
its own supervisors, not under a dependent's. Otherwise the dependents have to
restart too, or the node does (`restart_emulator`, which OTP also has).

## OA6 · What a Geng OTP application would be

The pieces, each with what the measurement says and a leaning.

1. **Its name and version.** OTP needs both; the manifest has neither
   (§OA2.4). *Leaning*: `name` and `version` in `[application]`, required
   only by the OTP outputs, `name` an unquoted Erlang atom so that it is also
   the directory and the `.app`'s key.
2. **The layout.** *Leaning*: a `beam` build writes `<output>/` as an OTP
   `lib` directory — `<name>-<vsn>/ebin/` with every `.beam` and
   `<name>.app`, `src/` with every `.erl`, the rows' included, and a
   `rebar.config` — so that `erl -pa`, `systools`, relx, `rebar3` and `mix`
   all take it as it is. Whether that replaces `<output>.ebin/` or sits
   beside it is D388's question again.
3. **The `.app`.** `modules`: every module the build wrote. `applications`:
   computed from the modules' imports, each mapped to the OTP application that
   holds it on the build's own code path (§OA2.3 is that computation), plus
   `erlang-libraries`' applications. `registered`: empty, since a Geng name is
   a runtime string (D416). `mod`: only when there is a start module (item 4).
4. **A `main` as an application.** *Leaning*: an application with a `main`
   gets a generated start module, whose supervisor runs `main` as a worker
   (`geng_worker`, D406) and, when `main` ends, calls `init:stop(Status)`;
   `Beam.exitWithCode` does the same inside a release and keeps `halt` in the
   escript. A library build has no `mod`, as a Gleam package has none.
5. **A Geng supervision tree.** §OA5 says an upgradable Geng application owns
   the processes running its code, and today its supervisors can only be
   Erlang. *Question*: whether Geng should declare an application's
   supervision tree (a `Beam.Supervisor`, or `init` of a start module
   answering child specifications), or document that a Geng server under an
   Erlang supervisor is upgraded by restarting that supervisor's application
   too.
6. **One Geng build to a release.** `systools` refuses a second (§OA3).
   *Leaning*: a rule, documented and not worked around: two Geng components
   of one system are built together, as one build with several roots (D399
   already takes several modules). Prefixing each build's modules with its
   name would let two coexist, at the price of two copies of `core` and the
   runtime in one node and names nearer D385's 255-byte limit.
7. **A release from `geng`.** `rebar3` and `mix` already make one (§OA4).
   *Leaning*: the application first, since it is what every tool needs; then
   `geng release`, on `systools` alone so that it needs nothing outside OTP,
   writing the `.rel`, the boot script, `sys.config`, `vm.args`, a tarball
   and a start script in relx's shape.
8. **Upgrades.** *Leaning*: generate the `.appup` as `restart_application`
   for every version step, which is D371 in OTP's terms, and write down §OA5's
   hole where item 5 lands.
9. **As a dependency.** Item 2's layout makes a Geng build a `rebar3` or `mix`
   path dependency as measured. *Leaning*: no Hex publishing of Geng-built
   libraries, since two of them in one release collide by item 6.
10. **What Geng cannot reach yet.** Application environment (`sys.config`
    values, `application:get_env`) has no Geng API; `priv/` has no user in
    Geng. Both are one `beam` package function each when a program asks.

## OA7 · For Gilbert

- **OQ1** · The name and the version: `[application] name` and `version`
  (item 1)?
- **OQ2** · The layout: an OTP `lib` directory with `src/` and a
  `rebar.config`, replacing `<output>.ebin/` or beside it (item 2)?
- **OQ3** · A `main` as an application stopping the node with
  `init:stop(Status)`, and `exitWithCode` doing the same in a release (item 4)?
- **OQ4** · A Geng supervision tree, or the documented restart of the
  supervising application (item 5)? This one decides how whole an upgrade is.
- **OQ5** · One Geng build to a release, as a rule (item 6)?
- **OQ6** · `geng release` on `systools`, after the application (item 7)?
- **OQ7** · A generated `restart_application` `.appup` (item 8)?

The order to build in, whatever the answers: the `.app` and the layout (OQ1,
OQ2) are what everything else stands on and what `rebar3` and `mix` need; the
`main` (OQ3) next; the release and the upgrade (OQ6, OQ7) after; and OQ4 before
any upgrade is promised.
