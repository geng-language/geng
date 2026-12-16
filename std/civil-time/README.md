# civil-time

Calendar dates and clock times, with or without an offset from UTC.

`core`'s `Time` module deals in *moments*. A `Posix` is one exact point in
time, the same everywhere in the world, and that is the right type for
recording when something happened. It is the wrong type for a birthday, a
shop's opening hour, the date on an invoice, or the `1979-05-27T07:32:00` in a
config file. Those are readings from a calendar and a clock. They only become
moments once you know where they were read.

This package provides the types for those readings. This package was originally
written to support reading TOML files, so that's why there are many references
to TOML in the docs and in the tests.

```geng
import Civil.DateTime as DateTime

DateTime.fromString "1979-05-27 07:32:00-07:00"
    |> Maybe.map DateTime.toString
--> Just "1979-05-27T07:32:00-07:00"
```

## The four shapes

[RFC 3339](https://www.rfc-editor.org/rfc/rfc3339) is the standard for writing
dates and times as text, and TOML uses it for its date and time values. Both
distinguish four shapes. So does this package:

| example | what it is | module |
|---|---|---|
| `1979-05-27` | a date | `Civil.Date` |
| `07:32:00` | a time of day | `Civil.Time` |
| `1979-05-27T07:32:00` | a date and a time, but still not a moment | `Civil.DateTime` |
| `1979-05-27T07:32:00-07:00` | a moment | `Civil.DateTime` |

The last shape carries an *offset*: how far the clock was ahead of or behind
UTC when the reading was taken. That is enough to pin down a moment, so
`DateTime.toPosix` works on it. The third shape has no offset, so `toPosix`
returns `Nothing` for it.

Turning the third shape into a moment needs a time zone, such as
`America/Denver`. A time zone is a set of rules for which offset applies when,
and those rules change over the years. They live in the IANA time zone
database, which is far larger than this package and is deliberately left out
of it.

## Every value is valid

The only way to build a value is through a constructor, and every constructor
checks its input. `2023-02-29`, `24:00:00`, `+25:00` and `1979-5-27` all give
`Nothing`, so code that receives a value never has to check it again.

```geng
Civil.Date.fromString "2100-02-29"   --> Nothing   -- 2100 is not a leap year
Civil.Date.fromString "2024-02-29"   --> a date
```

Years run from 0 to 9999, the range RFC 3339 allows. Year 0 is the leap year
before year 1.

## Three ways to write a zero offset

`Z`, `+00:00` and `-00:00` all mean zero minutes from UTC, but RFC 3339 gives
them three different meanings. `Z` says the time is in UTC. `+00:00` is an
ordinary offset that happens to be zero. `-00:00` means the offset is unknown.
`Civil.Offset` keeps the three apart: they are different values under `==`,
but `toMinutes` returns `0` for all of them. Use whichever comparison you need.

## Fractions of a second are kept in full

There is no millisecond or nanosecond limit. The digits after the decimal
point are stored as text, however many there are, so nothing is rounded away.
Trailing zeroes are dropped, so `10:32:00.5` and `10:32:00.50` are the same
value.

## Leap seconds

`23:59:60` parses, because RFC 3339 allows a leap second and a timestamp that
records one is valid. The package does no arithmetic that would need to decide
what a leap second means. `secondOfDay` simply returns `86400` for it, one past
the last ordinary second of the day.

The `60` is checked as a seconds field on its own, not as part of an
`HH:MM:SS` that has to read `23:59:60`. `12:30:60` parses too, and
`secondOfDay` gives it `45060`. That is RFC 3339's grammar, which allows `60`
in the seconds field and leaves the question of whether a leap second was
really inserted at that instant to whoever knows. It has to: a leap second
falls at `23:59:60` UTC, which is some other wall clock at every other offset,
so the same second is `1990-12-31T15:59:60-08:00` in California.

