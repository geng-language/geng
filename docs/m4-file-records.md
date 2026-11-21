# M4 · A file read as a stream of fixed-size records (survey, 2026-11-20)

Status: **survey, measured on gmktec7; an API proposed and not built.**
Gilbert, 2026-11-20: register it, survey it and propose an API, but build
nothing until a real program needs it, so that the API is settled against
that program's use rather than guessed. `bench/record-fold/` is the program
and the script that measured it.

The use: replaying a large recorded input log without loading it all. A
simulation steps a state over a recorded input, one fixed-size record per
step, for ten million steps or more; an `Array` of the records would not fit,
and reading the file whole costs its size in memory before the first step.
What is wanted is a fold over the file's records in constant memory.

## FR1 · What `os` has

`Os.File` (native only: the `os` package is the `os` runtime's, which
`geng-c` builds) has what the loop needs, and nothing that is the loop:

- `open` / `withHandle` / `close`;
- `read : Handle -> Task Error Bytes`, the next piece of at most 65,536
  bytes, empty at the end, on a file or a pipe alike;
- `seek` and `handleMetadata`, for a file's size and a record's place.

`Bytes.slice` is a view, so a record cut from a piece is not copied, and
`Bytes.Decode` reads fixed-width fields from it.

## FR2 · What was measured

`bench/record-fold/src/Main.geng` folds a file of fixed-size records,
counting them and adding each one's first byte, two ways:

- **chunks**: `File.read` a piece at a time; the bytes of a record that
  straddles two pieces carried over (`Bytes.flatten [ carried, piece ]`);
  every whole record in a piece folded where it is, a pure tail-recursive
  loop over offsets.
- **whole**: `File.readFile`, then the same fold over the one `Bytes`.

Natively (clang, no sanitizers), 16-byte records unless said, the peak
resident set and the time from GNU `time`:

| records | file | chunks | whole |
|---|---|---|---|
| 10^6 | 16 MB | 21 MB, 0.03 s | 24 MB, 0.03 s |
| 10^7 | 160 MB | 25 MB, 0.08 s | 161 MB, 0.11 s |
| 10^8 | 1.6 GB | 24 MB, 0.57 s | 1,537 MB, 0.82 s |
| 1.2 × 10^7, 13-byte | 160 MB | 23 MB, 0.10 s | 161 MB, 0.10 s |
| the same, from a pipe | 160 MB | 23 MB, 0.10 s | — |

Every column gives the same count and sum (`Int` wraps at 10^8, alike in
both); the 13-byte sums match a count made in Python.

**What it says.** The loop is already constant in memory and fast, about
2.8 GB/s at 10^8 records: the `Task` chain is one link a piece (some 24,000
at 1.6 GB), and the fold within a piece is a loop. Records that straddle
pieces, which a 13-byte record does in most pieces, cost about a quarter
more time for the copy `flatten` makes of each piece; a pipe reads the same.
So nothing in the runtime stands in the way. What a program lacks is the
loop itself: about thirty lines every program would write again, with the
straddling record the part easy to get wrong.

Not measured: node and the BEAM. `os` is native-only, and those targets read
files through their platforms' own packages (`FileSystem` on node); a
program that needs this on them is a separate question.

## FR3 · An API, proposed and not built

In `Os.File`, beside `read`:

```geng
{-| Fold over a handle's records of `size` bytes each, from where it is to
its end, a piece at a time: memory stays the size of a piece, however long
the file. Each record is a view of the piece it is in. Bytes left at the
end that are not a whole record are answered beside the result.
-}
foldRecords :
    (size : Int where 1 <= size)
    -> (Bytes -> acc -> acc)
    -> acc
    -> Handle
    -> Task Error { result : acc, leftover : Bytes }
```

and its pure half in `Bytes`, which the fold uses for each piece and a
program can use on a `Bytes` it already holds:

```geng
foldRecords : (size : Int where 1 <= size) -> (Bytes -> acc -> acc) -> acc -> Bytes -> { result : acc, leftover : Bytes }
```

The record handed to the step would carry its length, `Bytes.length r ==
size`, so `Bytes.getProven` and `Bytes.Decode` on it need no `Maybe` for a
field inside it.

## FR4 · What the real program should settle

1. **A partial record at the end**: answered beside the result (as
   proposed), an error, or dropped?
2. **A step that needs a `Task`**: a simulation may write as it goes. A
   pure step and a `Task` step are different functions
   (`foldRecordsTask`); which does the program need, or both?
3. **Stopping early**: a step that answers `Continue acc` or `Stop acc`,
   for a replay that stops at a condition, or a fold to the end and nothing
   more?
4. **Records of more than one size**: a header then fixed records, or
   length-prefixed records. A fold driven by a `Bytes.Decode` decoder would
   cover both and is more work, since a decoder would have to say how much
   it needs before it is given a piece.
5. **Where it lives**: `Os.File` and `Bytes`, as proposed, or a small module
   of streams beside them; and whether node and the BEAM need the same.
