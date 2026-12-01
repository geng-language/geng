#!/usr/bin/env python3
"""Time's zone rules against Python's `zoneinfo`, over every zone on the machine.

`docs/time-zones.md` TZ6. Each TZif file under `/usr/share/zoneinfo` (and a
list of POSIX rules) is read by a Geng program through `Time.fromTzif` (or
`Time.fromPosixRule`), which prints the local time of a list of instants: a
minute before, at and after each of the file's transitions, the 15th of
January and of July of every year from 1800 to 2200, and the changes Python
finds by halving from 2030 to 2200, which the file's footer rule makes. Python's
`zoneinfo`, which reads the same files and their footers, writes what the
program should print, as an `expected.txt`, and `run.py` runs the case on the
native targets (the only ones with `os`) and compares.

Where an offset is not whole minutes (local mean time, before about 1900) the
zone's offset is the minute below it, as `Time.here` says; the expected time is
worked the same way, and an instant inside the minute of a transition that is
not on a minute is left out, since the era is taken to start at the minute.

    ./harness/tz-oracle.py [-t geng-c] [--zones America/New_York ...]

`--here YEAR` checks `Time.here` instead, on any target: the machine's zone
(`TZ`, else `/etc/localtime`) at the same instants from YEAR to 2100, with the
instants written into the program. Windows keeps its rules from about 2006
(`docs/time-zones.md` TZ4), so a Windows run starts there.

    ./harness/tz-oracle.py --here 1900 -t geng-hs -t geng-beam -t geng-c
    ./harness/tz-oracle.py --here 2007 -t geng-c-windows
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import shutil
import struct
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
WORK = REPO / ".harness-work" / "tz-oracle"
ZONEINFO = Path("/usr/share/zoneinfo")

RULES = [
    "EST5EDT,M3.2.0,M11.1.0",
    "AEST-10AEDT,M10.1.0,M4.1.0/3",
    "IST-1GMT0,M10.5.0,M3.5.0/1",
    "<-02>2<-01>,M3.5.0/-1,M10.5.0/0",
    "IST-2IDT,M3.4.4/26,M10.5.0",
    "<+0330>-3:30",
    "EST5EDT,0/0,J365/25",
    "CET-1CEST,J60/2,J300/3",
    "NZST-12NZDT,M9.5.0,M4.1.0/3",
    "<-03>3",
]

PROGRAM = '''module Main exposing (main)

{-| `harness/tz-oracle.py`'s reader (geng-lang `docs/time-zones.md` TZ6): a
manifest of zones and instants in, each instant's local time out. -}

import Bytes exposing (Bytes)
import Console
import Int64
import Os.Env
import Os.Error
import Os.File
import Os.Path
import Task exposing (Task)
import Time


main : Task Never {}
main =
    Os.Env.getEnvironment
        |> Task.andThen
            (\\env ->
                when Array.get 0 env.args is
                    Just manifest ->
                        Os.File.initialize
                            |> Task.andThen (\\permission -> Os.File.readFile permission (Os.Path.fromString manifest))
                            |> Task.andThen (\\bytes -> Os.File.initialize |> Task.andThen (\\permission -> run permission (Maybe.withDefault "" (Bytes.toString bytes))))
                            |> Task.onError (\\_ -> Console.write "cannot read the manifest\\n")

                    Nothing ->
                        Console.write "no manifest\\n"
            )


run : Os.File.Permission -> String -> Task Os.Error.Error {}
run permission manifest =
    Array.foldl
        (\\line acc ->
            acc
                |> Task.andThen
                    (\\zone ->
                        if String.startsWith "Z " line then
                            Os.File.readFile permission (Os.Path.fromString (String.dropFirst 2 line))
                                |> Task.map Time.fromTzif
                                |> Task.andThen (\\z -> started line z)

                        else if String.startsWith "R " line then
                            started line (Time.fromPosixRule (String.dropFirst 2 line))

                        else
                            when { zone = zone, m = String.toInt line } is
                                { zone = Just z, m = Just m } ->
                                    Console.write (shown z m ++ "\\n") |> Task.map (\\_ -> zone)

                                _ ->
                                    Task.succeed zone
                    )
        )
        (Task.succeed Nothing)
        (String.split "\\n" manifest)
        |> Task.map (\\_ -> {})


started : String -> Result String Time.Zone -> Task x (Maybe Time.Zone)
started line got =
    when got is
        Ok z ->
            Console.write (line ++ "\\n") |> Task.map (\\_ -> Just z)

        Err why ->
            Console.write (line ++ " refused: " ++ why ++ "\\n") |> Task.map (\\_ -> Nothing)


shown : Time.Zone -> Int -> String
shown zone m =
    let
        t = Time.millisToPosix (Int64.fromInt m * 60000)

        two n = String.padLeft 2 '0' (String.fromInt n)
    in
    String.fromInt (Time.toYear zone t)
        ++ "-"
        ++ two (monthNumber (Time.toMonth zone t))
        ++ "-"
        ++ two (Time.toDay zone t)
        ++ " "
        ++ two (Time.toHour zone t)
        ++ ":"
        ++ two (Time.toMinute zone t)


monthNumber : Time.Month -> Int
monthNumber month =
    when month is
        Time.Jan -> 1
        Time.Feb -> 2
        Time.Mar -> 3
        Time.Apr -> 4
        Time.May -> 5
        Time.Jun -> 6
        Time.Jul -> 7
        Time.Aug -> 8
        Time.Sep -> 9
        Time.Oct -> 10
        Time.Nov -> 11
        Time.Dec -> 12
'''


def transitions(path: Path) -> list[int] | None:
    """A TZif file's transition times in seconds, from its 64-bit data."""
    data = path.read_bytes()
    if data[:4] != b"TZif":
        return None

    def header(at: int) -> tuple[int, ...]:
        return struct.unpack(">6l", data[at + 20 : at + 44])

    isut, isstd, leap, timecnt, typecnt, charcnt = header(0)
    if data[4] < ord("2"):
        return list(struct.unpack(f">{timecnt}l", data[44 : 44 + 4 * timecnt]))
    second = 44 + timecnt * 5 + typecnt * 6 + charcnt + leap * 8 + isstd + isut
    isut, isstd, leap, timecnt, typecnt, charcnt = header(second)
    at = second + 44
    return list(struct.unpack(f">{timecnt}q", data[at : at + 8 * timecnt]))


def zones() -> list[str]:
    skip = {"posix", "right", "Etc", "SystemV"}
    found = []
    for path in sorted(ZONEINFO.rglob("*")):
        rel = path.relative_to(ZONEINFO)
        if not path.is_file():
            continue
        if rel.parts[0] in skip or rel.name in ("posixrules", "localtime", "Factory"):
            continue
        if path.read_bytes()[:4] != b"TZif":
            continue
        found.append(str(rel))
    return found


LOW = int(dt.datetime(1800, 1, 1, tzinfo=dt.timezone.utc).timestamp()) // 60
HIGH = int(dt.datetime(2200, 1, 1, tzinfo=dt.timezone.utc).timestamp()) // 60


def instants(zone: ZoneInfo, trans: list[int]) -> list[int]:
    found: set[int] = set()
    for t in trans:
        m = t // 60
        found.update((m - 1, m, m + 1))
    for year in range(1800, 2200):
        for month in (1, 7):
            found.add(int(dt.datetime(year, month, 15, tzinfo=dt.timezone.utc).timestamp()) // 60)
    # the footer's changes, by halving between monthly samples
    def off(m: int) -> dt.timedelta:
        return dt.datetime.fromtimestamp(m * 60, zone).utcoffset()

    month = 31 * 1440
    start = int(dt.datetime(2030, 1, 1, tzinfo=dt.timezone.utc).timestamp()) // 60
    end = int(dt.datetime(2200, 1, 1, tzinfo=dt.timezone.utc).timestamp()) // 60
    m = start
    before = off(m)
    while m < end:
        n = m + month
        now = off(n)
        if now != before:
            lo, hi = m, n
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if off(mid) == before:
                    lo = mid
                else:
                    hi = mid
            found.update((hi - 1, hi, hi + 1))
            before = now
        m = n
    odd = {t // 60 for t in trans if t % 60}
    return sorted(i for i in found if LOW <= i < HIGH and i not in odd)


def local(zone, m: int) -> str:
    offset = dt.datetime.fromtimestamp(m * 60, zone).utcoffset()
    minutes = m + int(offset.total_seconds()) // 60
    t = dt.datetime(1970, 1, 1) + dt.timedelta(minutes=minutes)
    return f"{t.year}-{t.month:02}-{t.day:02} {t.hour:02}:{t.minute:02}"


def rule_zone(rule: str) -> ZoneInfo:
    """A POSIX rule through `zoneinfo`, which reads one only as a TZif file's
    footer: a file of no transitions, one type, and the rule."""
    body = struct.pack(">6l", 0, 0, 0, 0, 1, 4) + struct.pack(">lBB", 0, 0, 0) + b"UTC\0"
    head = b"TZif2" + b"\0" * 15
    data = head + body + head + body + b"\n" + rule.encode() + b"\n"
    return ZoneInfo.from_file(io.BytesIO(data), key=rule)


HERE_PROGRAM = '''module Case exposing (run)

{-| `harness/tz-oracle.py --here`: `Time.here`'s zone at each instant. -}

import Int64
import Task exposing (Task)
import Time


run : (String -> Task Never {}) -> Task Never {}
run write =
    Time.here
        |> Task.andThen (\\zone -> write (String.join "\\n" (Array.map (shown zone) instants)))

''' + PROGRAM[PROGRAM.index("shown : Time.Zone -> Int -> String"):]


def host_zone() -> str:
    tz = os.environ.get("TZ", "").lstrip(":")
    if tz:
        return tz
    link = os.readlink("/etc/localtime")
    return link.split("zoneinfo/", 1)[1]


def here_case(case: Path, since: int) -> int:
    """`Time.here` against `zoneinfo` for the machine's zone, from `since` to
    2100: every target, since the instants are in the program."""
    name = host_zone()
    zone = ZoneInfo(name)
    low = int(dt.datetime(since, 1, 1, tzinfo=dt.timezone.utc).timestamp()) // 60
    high = int(dt.datetime(2100, 1, 1, tzinfo=dt.timezone.utc).timestamp()) // 60
    trans = [t for t in transitions(ZONEINFO / name) or []]
    ms = [m for m in instants(zone, trans) if low <= m < high]
    program = HERE_PROGRAM + "\n\ninstants : Array Int\ninstants =\n    [ " + "\n    , ".join(str(m) for m in ms) + "\n    ]\n"
    (case / "src" / "Case.geng").write_text(program)
    (case / "expected.txt").write_text("\n".join(local(zone, m) for m in ms) + "\n")
    (case / "case.json").write_text(
        json.dumps(
            {
                "title": f"Time.here's zone agrees with Python's zoneinfo for {name}",
                "backs": "time-zones.md TZ6",
                "spec": "docs/time-zones.md",
                "shape": "task",
                "requires": ["time-zone-rules", "sized-numeric-types"],
            },
            indent=4,
        )
    )
    print(f"Time.here as {name}, {since} to 2100: {len(ms)} instants", flush=True)
    return len(ms)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-t", "--target", action="append", help="target(s) to run (geng-c)")
    ap.add_argument("--zones", nargs="*", help="zones to check, by name (all by default)")
    ap.add_argument(
        "--here",
        type=int,
        metavar="YEAR",
        help="check Time.here against the machine's zone from YEAR to 2100, on any target",
    )
    args = ap.parse_args()

    corpus = WORK / "corpus"
    shutil.rmtree(WORK, ignore_errors=True)
    case = corpus / "accept" / "tz-oracle"
    (case / "src").mkdir(parents=True)
    if args.here is not None:
        here_case(case, args.here)
        return run_case(corpus, args.target)
    manifest = WORK / "manifest.txt"
    lines: list[str] = []
    expected: list[str] = []
    names = args.zones or zones()
    for name in names:
        path = ZONEINFO / name
        zone = ZoneInfo(name)
        lines.append(f"Z {path}")
        expected.append(f"Z {path}")
        for m in instants(zone, transitions(path) or []):
            lines.append(str(m))
            expected.append(local(zone, m))
    for rule in RULES:
        zone = rule_zone(rule)
        lines.append(f"R {rule}")
        expected.append(f"R {rule}")
        for m in instants(zone, []):
            lines.append(str(m))
            expected.append(local(zone, m))
    manifest.write_text("\n".join(lines) + "\n")
    (case / "src" / "Main.geng").write_text(PROGRAM)
    (case / "expected.txt").write_text("\n".join(expected) + "\n")
    (case / "case.json").write_text(
        json.dumps(
            {
                "title": "Time's zone rules agree with Python's zoneinfo",
                "backs": "time-zones.md TZ6",
                "spec": "docs/time-zones.md",
                "shape": "main",
                "root-module": "Main",
                "requires": ["task-main", "console", "os"],
                "args": [str(manifest)],
            },
            indent=4,
        )
    )
    print(f"{len(names)} zones and {len(RULES)} rules, {len(expected)} lines", flush=True)
    return run_case(corpus, args.target)


def run_case(corpus: Path, targets: list[str] | None) -> int:
    sys.path.insert(0, str(REPO / "harness"))
    import run

    run.CORPUS = corpus
    sys.argv = ["run.py", "-k", "accept", "--timeout", "1200", "-v"]
    for t in targets or ["geng-c"]:
        sys.argv += ["-t", t]
    return run.main()


if __name__ == "__main__":
    sys.exit(main())
