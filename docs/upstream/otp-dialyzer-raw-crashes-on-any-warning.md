# `dialyzer --raw` crashes as soon as it has a warning to print

**Repository:** `erlang/otp`
**Found against:** Erlang/OTP 27.2, `erts` 15.2, Dialyzer 5.3, and again on 27.3.4.17 (Dialyzer 5.3.1.1), which this repository's devbox pins since 2026-09-21; also reproduced on OTP 26 (Dialyzer 5.1.3), 28 (5.4) and 29.0-rc1 (6.0)
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-20-dialyzer-raw-crash`; `./run.sh` does every step below and ends by saying `BUG REPRODUCED` or `NOT REPRODUCED`.
**Filed:** 2026-09-23, as [otp#11695](https://github.com/erlang/otp/issues/11695).

## Summary

`dialyzer --raw` is Dialyzer's machine-readable output: each warning printed as
an Erlang term rather than as an English sentence, which is what a tool that
wants to sort, filter or count warnings reads. It works for as long as there is
nothing to report. The first warning it has to print crashes the runtime during
boot:

```
Runtime terminating during boot ({function_clause,
  [{dialyzer_cl,'-set_warning_id/2-inlined-0-',
     [{warn_return_no_exit,{".../m.erl",{6,1}},{no_return,[only_normal,g,0]}}],
     [{file,"dialyzer_cl.erl"},{line,697}]},
   {lists,map,2,...},
   {dialyzer_cl,print_warnings,1,[{file,"dialyzer_cl.erl"},{line,812}]},
   ...]})

Crash dump is being written to: erl_crash.dump...done
```

The same analysis without `--raw` prints the warning and exits 2, as documented.

The crash is in printing the warning and not in finding it, so it does not
depend on which warning it is: it was first seen here on a `pattern_match_cov`
warning and reduces to the `no_return` below. `print_warnings/1` maps
`set_warning_id/2` over every warning `--raw` is about to write, and the fun
inlined into `set_warning_id/2` has no clause for the warning it is handed.

## Reproduction

### The quick way

```sh
git clone https://github.com/gilramir/gren-bug-reports
cd gren-bug-reports/2026-09-20-dialyzer-raw-crash
./run.sh
```

It needs [devbox](https://www.jetify.com/devbox), which installs Erlang/OTP 27
into that directory and nowhere else; the first run spends a minute or two
downloading it. It runs the three steps below, says before each what it is
doing, and ends with:

```
BUG REPRODUCED: step 3 printed 'Runtime terminating during boot'
and left an erl_crash.dump. Step 2, the same analysis, printed the
warning and exited 2.
```

### By hand, if Erlang is already installed

No Erlang knowledge is needed; it is one file and three commands.

**1. Write this module as `m.erl`** in an empty directory. It is the shortest
one Dialyzer warns about with no flags: `f/0` always raises, so `g/0` can never
return normally.

```erlang
-module(m).
-export([g/0]).

f() -> erlang:error(bad).

g() -> f().
```

**2. Build Dialyzer's PLT.** Dialyzer will not analyse anything without one;
it is its cache of what it knows about the standard library. This takes about
ten seconds and prints a page of warnings about OTP's own code, which are
normal. What matters is that `otp.plt` exists afterwards.

```sh
dialyzer --build_plt --output_plt otp.plt --apps erts kernel stdlib
```

**3. Run Dialyzer on `m.erl` the ordinary way.** This works:

```
$ dialyzer --plt otp.plt --src m.erl
  Checking whether the PLT otp.plt is up-to-date... yes
  Proceeding with analysis...
m.erl:6:1: Function g/0 has no local return
 done in 0m0.07s
done (warnings were emitted)
$ echo $?
2
```

Exit status 2 is Dialyzer's "there were warnings", which is expected.

**4. Run exactly the same command with `--raw` added.** This crashes:

```
$ dialyzer --plt otp.plt --src --raw m.erl
  Checking whether the PLT otp.plt is up-to-date... yes
  Proceeding with analysis...{error,function_clause,[{dialyzer_cl,'-set_warning_id/2-inlined-0-',...
Runtime terminating during boot ({function_clause,[{dialyzer_cl,'-set_warning_id/2-inlined-0-',...]})

Crash dump is being written to: erl_crash.dump...done
$ echo $?
1
```

and an `erl_crash.dump` is left in the directory.

### What was ruled out

- **The output file.** `--raw` crashes the same way with no `-o` at all and
  with `-o raw.txt`, which is left empty. The ordinary run with `-o plain.txt`
  writes the warning into the file and exits 2.
- **One release.** The same `run.sh`, with `devbox.json` pointed at each
  package in turn, reproduces on OTP 26, 27, 28 and 29.0-rc1 — the newest
  devbox has of each.
- **Any warning at all.** With nothing to report, `--raw` exits 0 and prints
  `done (passed successfully)`. That is why a clean codebase never meets it,
  and why it surfaces the first time a warning appears.

The tracker was searched for `dialyzer raw`, `set_warning_id` and
`dialyzer function_clause` on 2026-09-20; nothing matched. `#11320` is the
nearest — a misspelled warning tag from `dialyzer:run/1` — and is a different
path.

## What it costs here

Nothing that blocks: this project's gate reads Dialyzer's ordinary output and
never needed `--raw` (`harness/beam.py`, `docs/m2-beam.md` §BM26.5). It is
written up because a tool that wants to *classify* warnings rather than count
lines has no other mode to use, and because the failure is a boot crash with a
dump rather than an error message, which is a long way from the cause.
