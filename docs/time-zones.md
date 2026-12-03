# Time zones: `Time.here` with the zone's rules

*2026-12-01, nene.* `Time.here` gave a zone of one offset, the one in force
when it was asked, with no eras. A time on the other side of a change to or
from summer time came out an hour off, and a program left running across a
change kept the old offset. puritty's folder picker showed both (its roadmap's
"Time zones' rules"). Gilbert took the plan on 2026-12-01: read the system's
rules, keep the `Zone` type, handle the TZif footer's rule, and record it as a
decision. This document is that work. Its decision is **Dnene88**.

Upstream has this as `gren-lang/core#124` ("Time.here is missing eras", open).
The discussion there leans toward an opaque `Zone` that names an IANA zone and
leaves the arithmetic to `Intl` on JavaScript. That cannot serve the native
and BEAM targets, which have no `Intl`, so Geng does the arithmetic in Geng
and asks each host only for the rules.

## TZ1 · What was wrong

- `here` was `customZone offset []`, the offset now (`m1b-extern.md` §H17).
  Every calendar function then used that offset for any time.
- A zone's eras were walked from the newest to the oldest with
  `Array.slice 1`. That cost O(e) per call, and O(e²) on the BEAM below 64
  eras, where each slice copies.
- An era began a minute late. The test was `era.start < m`, so for the minute
  an era starts at, the era before it held (TZ5).

## TZ2 · Dnene88: the system's rules, in the same `Zone`

`Time.here` answers the computer's zone with its rules. The `Zone` type stays
as it was, with one more field inside it, so nothing that uses a zone
changes:

```gren
type Zone =
  Zone { offset : Int, eras : Array Era, rule : Maybe Rule }
```

- `eras` are as before: newest first, each `{ start, offset }` in minutes,
  from its `start` on.
- `rule` is a POSIX TZ rule (RFC 8536 §3.3.1) that holds from its `from`
  minute on: a TZif file's footer after the file's last transition, or `TZ`'s
  rule for all time.
- A time at or after the rule's `from` gets the rule's offset, worked out for
  its year in O(1). Any other time gets the era it falls in, found by halving,
  O(log e). Before every era, the default offset applies.

Two functions for package authors read rules from elsewhere, and say why when
they refuse (they do not answer a bare `Nothing`):

- `Time.fromTzif : Bytes -> Result String Zone`: TZif versions 1 to 4, with
  the footer.
- `Time.fromPosixRule : String -> Result String Zone`: `EST5EDT,M3.2.0,M11.1.0`,
  `<+0330>-3:30` and the like. A rule with summer time and no changes named
  gets `M3.2.0,M11.1.0`, as glibc gives it.

`customZone` is unchanged, but its documentation now says what was always
required: eras newest first (`core#79`).

Not done, on purpose:

- **No bundled tzdata.** The system's copy is kept up to date by the system,
  and a copy of ours would go stale.
- **No abbreviations** (`CST`, `CDT`). `Era` has never had them, and nothing
  asks for them.
- **No leap seconds.** Only the `right/` zones carry them; they are ignored.

## TZ3 · The rule's arithmetic

For a time `m` under a rule with summer time:

1. The year is the year of `m` in local standard time.
2. Summer time starts at `start`'s local standard time and ends at `end`'s
   local summer time, both in that year, converted to UTC.
3. If the start is before the end, `m` is in summer time when
   `start <= m < end`. If the start is after the end (a southern zone, in
   summer time across the new year), `m` is in summer time unless
   `end <= m < start`.

The day forms are:

- `Jn`: 1 to 365, February 29th never counted.
- `n`: 0 to 365, February 29th counted.
- `Mm.w.d`: week 5 is the month's last.

A change's time runs from −167 to 167 hours (RFC 8536 §3.3.1): Jerusalem's
`M3.4.4/26` and Nuuk's `M3.5.0/-1` both read. The dates are proleptic
Gregorian, through `daysFromCivil` and the existing `toCivil`.

## TZ4 · What each kernel answers

`hereWith : (Bytes -> zone) -> Task x zone`. The bytes are the offset now in
minutes, in decimal, then a newline, then the rules (`Time.fromHost`). Rules
that are missing or that do not read leave the zone as the offset now, which
is what `here` always gave.

| kernel | where the rules come from | form |
|---|---|---|
| C, Linux | `TZ` unset: `/etc/localtime`. `TZ` empty: UTC. `TZ` naming a file (a path, or a name under `TZDIR` or `/usr/share/zoneinfo`): that file. Any other `TZ`: a POSIX rule. This is glibc's order. The file must be a regular file of at most 1 MiB that starts with `TZif`. | the TZif file, or `rule R` |
| BEAM | the same order, in Erlang (OTP has no zone rules) | the same |
| C, Windows | `TZ` set: a rule, as the C library reads it. Otherwise Windows' rules: `GetDynamicTimeZoneInformationEffectiveYears`, then `GetTimeZoneInformationForYear` for each of those years, each year written as a POSIX rule. With no dynamic years, the zone's one rule. With summer time turned off by the user, the standard offset alone. | `year Y R` lines, or `rule R` |
| JavaScript | `Date`, which knows the zone's rules but cannot list them. The offset is read once a week from 1900 to 2100, and wherever it changes, the change is found to the minute by halving. The offset is taken to the second from `Date`'s own fields, then floored, because `getTimezoneOffset` truncates local mean time's seconds the other way. | `base O`, then `era S O` lines |

From Windows' `year` lines, each year from 1970 to the year before the last is
worked out into eras, and the last year's rule holds from its start on. A year
before the first has the first's rule, as Windows itself has it. Before 1970,
the first rule's standard offset applies.

On JavaScript, after 2100 the offset stays as it was then. A change and its
undoing within one week would be missed; no zone has had one since 1970. The
rules are the JavaScript engine's own tzdata, which can be older or newer than
the system's. node 22's ICU carries 2026a, while nene's system has 2026e,
which moved Dublin's end of summer time in 1925. That one instant is the
only difference the TZ6 check found on JavaScript.

## TZ5 · An era holds from its `start` minute

`offsetAt` takes an era for `m` when `era.start <= m`. Elm's and stock Gren's
`<` kept the old offset for the whole minute of every change. On 2026-03-08
in New York, the clock went from 01:59:59 to 02:00:00, a time that did not
exist there, and only reached 03:01 a minute later. The report is
`docs/upstream/core-zone-era-starts-a-minute-late.md`; `core#77` has had it open since 2022 (filed again as `core#181`, closed as its duplicate);
`elm/time#7` has had it open since 2018.

`TZ6`'s oracle fails at every change of every zone with `<`, so the check
can fail. It was run that way once to confirm it.

## TZ6 · How it was checked

All results are from 2026-12-01 on nene (tzdata 2026e).

- **`harness/tz-oracle.py`**: every zone in `/usr/share/zoneinfo` except
  `posix/`, `right/`, `Etc/` and `SystemV/` (562 zones), plus ten POSIX rules,
  read through `fromTzif` and `fromPosixRule` on `geng-c`. Each was compared
  with Python's `zoneinfo`, which reads the same files and footers. The
  instants were:
  - a minute before, at, and after each transition;
  - January 15 and July 15 of each year from 1800 to 2200;
  - the footer's changes from 2030 to 2200, found by halving.

  **769,959 lines, all equal.** An instant inside the minute of a transition
  that is not on a minute is left out, since the era is taken to start at
  the minute.
- **`--here YEAR`**: `Time.here` itself, against the machine's zone, with the
  instants written into the program so that it runs on every target:

  | target | zones | span | result |
  |---|---|---|---|
  | `geng-hs` (JS), `geng-beam`, `geng-c` | Chicago (`/etc/localtime`); Lord Howe, Apia, Kathmandu, Dublin (`TZ`) | 1900 to 2100 | all equal, but JS for Dublin |
  | `geng-hs` (JS) | Dublin (`TZ`) | 1900 to 2100 | differs at 1925-09-20 only, per TZ4 |
  | `geng-c-windows` under Wine | Chicago | 1987 to 2100 | all equal |
  | the same program on beelink1 (Windows 11, Central Standard Time) | Chicago | 1987 to 2100 | 904 lines, all equal |

  Before 1987, Windows' rules are not the zone's history, as TZ4 says.
- **`corpus/accept/time-zone-rules`**, on every target:
  - three real TZif files: Kolkata, Apia, and Lord Howe;
  - ten POSIX rules, including the default changes;
  - twenty-two refusals with their reasons;
  - `customZone`'s era starts and its halving.

  Python's `zoneinfo` wrote the times. `accept/core-time` still holds,
  unchanged.
- **The BEAM's extern rows** (`geng_core_ext_rules`):
  - the offset line;
  - `TZ=Europe/Oslo` gives the file's bytes;
  - `TZ=<+05>-5` gives `rule <+05>-5`;
  - an empty `TZ` gives `rule UTC0`.

- **The gates** (all but `fmt-fuzz`, since the syntax is unchanged): 17 of
  18 pass. `core-golden`, and the `fmt` and `beam` gates that read its link
  goldens, moved only for `core-time`, `time-past-2-to-the-31` and the new
  `time-zone-rules`, whose Core takes in the new `Time`. Those were
  re-recorded. In `run`, `accept/os-write-some-windows` timed out under Wine.
  It times out with `core`'s changes stashed as well, twice in a row, so it
  is this machine's Wine and not this change. The `refine` gate proved the
  new `core`, and the fork's `core-proved` names it.

## TZ7 · What it costs

`here`, measured 2026-12-01 on nene, America/Chicago (a 3.5 KB TZif file):

| target | per `here` |
|---|---|
| `geng-c` (UBSan build) | 25 µs |
| `geng-beam` | 465 µs |
| node 22, the kernel alone | 3.5 ms (Chicago, 6.5 KB of eras); 0.95 ms (Kolkata) |

The calendar functions cost O(log e) at an era and O(1) under a rule.
Before, they walked every era newer than the time. A zone from `here` today
is under its rule for any time since the last transition: 2007 in Chicago's
fat file, until 2037, where the footer starts.

## TZ8 · Used by

- puritty's folder picker (`docs/sftp.md` FT54) asks `Time.here` when it
  opens, so its times follow the zone and summer time at that moment, not
  as they were when puritty started.
