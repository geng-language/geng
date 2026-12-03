# A `Time.Zone` era takes effect a minute after its `start`

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.6.1, `gren-lang/node` 6.2.0, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-12-01-zone-era-starts-a-minute-late
**Filed:** already open as [core#77](https://github.com/gren-lang/core/issues/77) (since 2022-08-08). Filed as [core#181](https://github.com/gren-lang/core/issues/181) on 2026-12-03 and closed by Gilbert the same day as its duplicate.

An era of a `Time.Zone` is documented as starting at `start`, "the beginning
of this `Era` in minutes since the Unix Epoch". For the whole minute an era
starts at, the zone answers the offset of the era before it.

## Reproduction

New York's offset with one era, summer time from 2026-03-08 07:00 UTC
(29549220 minutes since 1970):

```gren
ny = Time.customZone -300 [ { start = 29549220, offset = -240 } ]
```

| UTC | `toHour`, `toMinute`, `toSecond` answer | expected |
|---|---|---|
| 06:59:59 | 01:59:59 | 01:59:59 |
| 07:00:00 | 02:00:00 | 03:00:00 |
| 07:00:30 | 02:00:30 | 03:00:30 |
| 07:01:00 | 03:01:00 | 03:01:00 |

The clock goes from 01:59:59 to 02:00:00, a time that does not exist in New
York that day, and from 02:00:59 to 03:01:00. Every transition of a zone loaded
from the time zone database through `customZone` is a minute late the same way,
in both directions.

## Why

```gren
toAdjustedMinutesHelp defaultOffset posixMinutes eras =
  when Array.get 0 eras is
    ...
    Just era ->
      if era.start < posixMinutes then
```

`posixMinutes` is the time floored to the minute, so at the minute `start` the
test is false and the walk goes on to the older era. `<=` is meant.

This is `elm/time`'s line, and `elm/time#7` ("Zone transitions should take
effect on their start times", 2018) is open for it there. Gren's tracker has
no report of it.

## The fix

```gren
      if era.start <= posixMinutes then
```

A package that worked around it by writing each `start` a minute early would
then be a minute early; nothing in `customZone`'s documentation asks for that.
