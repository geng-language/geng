## Module: Array
### header
On JavaScript and natively an array is a flat block of its elements, or a view into a buffer with room at either end: a push or `++` writes in place onto the latest version of a buffer, the one that ends where the buffer's written elements end (or starts where they start), a slice is a view while it keeps at least a quarter of the buffer it would hold alive, and `set`, and `insert` and `remove` away from the ends, copy the whole array. On the BEAM an array is a tuple, read in O(1), until it is at least 64 long and has been grown, sliced or set, and it is then a persistent 32-way tree, whose reads and writes cost O(log₃₂ n), at most about five steps, and whose older versions are as cheap to change as the latest. Making a long tuple a tree costs O(n) once, and an array that comes out of a whole-array function such as `map`, `keepIf` or `sort`, or out of `Array.Builder.toArray`, is a tuple again. So a traversal stated as O(n) below takes O(n log₃₂ n) on the BEAM when the array is a tree. Each cost is per call, n being the array's length.
### Array.singleton
It costs O(1).
### Array.initialize
It costs O(n), calling the function n times.
### Array.repeat
It costs O(n).
### Array.range
It costs O(n) in the number of elements it makes.
### Array.map
It costs O(n).
### Array.indexedMap
It costs O(n).
### Array.foldl
It costs O(n).
### Array.foldr
It costs O(n).
### Array.indexedFoldl
It costs O(n).
### Array.indexedFoldr
It costs O(n).
### Array.keepIf
It costs O(n).
### Array.indexedKeepIf
It costs O(n).
### Array.mapAndKeepJust
It costs O(n).
### Array.reverse
It costs O(n).
### Array.isEmpty
It costs O(1).
### Array.length
It costs O(1).
### Array.get
It costs O(1), and O(log n) on the BEAM when the array is a tree.
### Array.findFirst
It costs O(n), stopping at the first element that passes the test.
### Array.findLast
It costs O(n), stopping at the last element that passes the test.
### Array.member
It costs O(n) comparisons, stopping at the first match.
### Array.any
It costs O(n), stopping at the first element that passes the test.
### Array.all
It costs O(n), stopping at the first element that fails the test.
### Array.minimum
It costs O(n) comparisons.
### Array.maximum
It costs O(n) comparisons.
### Array.set
It costs O(n) on JavaScript and natively, where it copies the array, and O(log n) on the BEAM once the array is a tree, which the first set of a long array makes it, at O(n); to set many elements in a loop, use [`Array.Builder.set`](Array-Builder#set).
### Array.setMany
It costs O(n + m) for m values, as [`splice`](#splice) does, rebuilding the array around them; to set elements one at a time in a loop, use [`Array.Builder.set`](Array-Builder#set).
### Array.update
It costs what [`set`](#set) costs: O(n) on JavaScript and natively, where it copies the array, and O(log n) on the BEAM once the array is a tree; to update many elements in a loop, use [`Array.Builder.get`](Array-Builder#get) and [`Array.Builder.set`](Array-Builder#set).
### Array.insert
It costs O(n), copying the array, except at either end, where it is [`pushFirst`](#pushFirst) or [`pushLast`](#pushLast) and costs what they do.
### Array.insertMany
It costs O(n + m) for m values, as [`splice`](#splice) does, and at either end what `++` costs.
### Array.remove
It costs O(n), copying the array, except at either end, where it is a slice, as in [`popFirst`](#popFirst) and [`popLast`](#popLast), and costs O(1) amortized on JavaScript and natively and O(log n) on the BEAM, so draining an array from one end is linear on every target.
### Array.removeMany
It costs O(n), copying the array, except when the elements removed reach either end, where it is a [`slice`](#slice) and costs what that does.
### Array.pushFirst
It costs O(1) amortized on JavaScript and natively when the array is the latest version of its buffer at the front, as in a loop that pushes onto what the step before answered, and O(n) otherwise, where it copies; on the BEAM it costs O(log n), onto any version.
### Array.pushLast
It costs O(1) amortized on JavaScript and natively when the array is the latest version of its buffer, as in a loop that pushes onto what the step before answered, and O(n) otherwise, where it copies (pushing twice onto one array, or onto what `popLast` answered); on the BEAM it costs O(log n), onto any version.
### Array.splice
It costs O(n + m) for m values, rebuilding the array around them, and at either end it costs what `++` costs when it removes nothing and what [`slice`](#slice) costs when it inserts nothing.
### Array.prepend
It costs O(n + m) where it copies both arrays into a new buffer, and on JavaScript and natively only the length of the side it writes when the other is the latest version of its buffer at that end, so `acc ++ chunk` in a loop is linear; on the BEAM it joins two tuples of comparable length in O(n + m), and otherwise pushes the shorter array's k elements onto the longer, O(k log n).
### Array.append
It costs what [`prepend`](#prepend) costs, with its arguments the other way round.
### Array.flatten
It costs O(n) in the total length of the arrays, plus one step for each array.
### Array.mapAndFlatten
It costs O(n) plus the total length of the arrays the function answers.
### Array.intersperse
It costs O(n).
### Array.map2
It costs O(n) in the length of the shorter array.
### Array.map3
It costs O(n) in the length of the shortest array.
### Array.first
It costs O(1), and O(log n) on the BEAM when the array is a tree.
### Array.last
It costs O(1), and O(log n) on the BEAM when the array is a tree.
### Array.slice
It costs O(1) on JavaScript and natively, where it answers a view, unless the slice is very short or would keep under a quarter of the buffer it holds alive, where it copies its m elements, O(m); on the BEAM it is a view of a tree in O(log n) when it drops at most 32 elements from the end of a tree, or at most 32 in all from a long tuple, which it first makes a tree at O(n), and otherwise it copies its m elements, O(m).
### Array.dropFirst
It costs what [`slice`](#slice) costs, and a loop of `dropFirst 1` is linear on every target.
### Array.dropLast
It costs what [`slice`](#slice) costs, and a loop of `dropLast 1` is linear on every target.
### Array.takeFirst
It costs what [`slice`](#slice) costs.
### Array.takeLast
It costs what [`slice`](#slice) costs.
### Array.popFirst
It costs O(1) amortized on JavaScript and natively and O(log n) on the BEAM once the array is a tree, which the first pop of a long array makes it, at O(n), so a loop of `popFirst` is linear on every target.
### Array.popLast
It costs O(1) amortized on JavaScript and natively and O(log n) on the BEAM once the array is a tree, which the first pop of a long array makes it, at O(n), so a loop of `popLast` is linear on every target.
### Array.partition
It costs O(n).
### Array.sort
It costs O(n log n) comparisons, and O(n) on an array already in order.
### Array.sortBy
It costs O(n log n) comparisons, calling the function once for each element, and O(n) on an array already in order by it.
### Array.sortWith
It costs O(n log n) comparisons, and O(n) on an array already in order.

## Module: Array.Builder
### header
On JavaScript and natively a builder is a mutable buffer with the count of its elements, written in place while it is used linearly, each call given the builder the call before answered; a write to a builder already passed on, or handed out by `toArray`, copies it first, O(n), so a non-linear use stays correct and costs a copy. On the BEAM a builder is the same persistent 32-way tree an `Array` becomes, where a push, `set` or `get` costs O(log₃₂ n), at most about five steps, however the builder is used, and `toArray` builds a tuple. Each cost is per call, n being the builder's length.
### Array.Builder.empty
It costs O(1): the hint is taken as at most 65,536.
### Array.Builder.fromArray
It costs O(n) once: on JavaScript and natively the builder's first write copies the array, and on the BEAM a tuple is made a tree at once, where an array that is a tree already costs O(1).
### Array.Builder.pushLast
It costs O(1) amortized on JavaScript and natively when the builder is the one the call before answered, and O(n) otherwise, where it copies; on the BEAM it costs O(log n), onto any version.
### Array.Builder.append
It costs O(m) for an array of m elements, which it pushes one by one.
### Array.Builder.set
It costs O(1) on JavaScript and natively when the builder is the one the call before answered, and O(n) otherwise, where it copies, and O(log n) on the BEAM, so a loop of builder sets is linear on every target.
### Array.Builder.get
It costs O(1), and O(log n) on the BEAM.
### Array.Builder.length
It costs O(1).
### Array.Builder.toArray
It costs O(1) on JavaScript and natively, handing over the builder's buffer, after which the next write to that builder copies it, O(n), and O(n) on the BEAM, where it builds a tuple; so a loop that calls `toArray` at every step is quadratic on every target, and should read the builder with [`get`](#get) and [`length`](#length) instead.

## Module: Bytes
### header
A `Bytes` is a `DataView` over a range of an `ArrayBuffer` on JavaScript, a length and a pointer into a block natively, the same struct as a `String`, which is UTF-8 there, and a binary on the BEAM, where a `String` is UTF-8 too. A slice is a view on every target and keeps all of what it was cut from alive. Reading a byte is O(1) everywhere, and two `Bytes` compare in O(n), byte by byte. Each cost is per call, n being the length in bytes.
### Bytes.empty
It costs O(1).
### Bytes.isEmpty
It costs O(1).
### Bytes.length
It costs O(1).
### Bytes.getHostEndianness
It costs O(1).
### Bytes.fromString
It costs O(n) on JavaScript, where it encodes the string as UTF-8, and O(1) natively and on the BEAM, where a string is UTF-8 bytes already, but for a string grown at the front on the BEAM, which it joins first, O(n).
### Bytes.toString
It costs O(n), checking that the bytes are UTF-8, and on JavaScript decoding them as well.
### Bytes.toStringLossy
It costs O(n).
### Bytes.toHexString
It costs O(n).
### Bytes.flatten
It costs O(n) in the total length, copying every piece, so `flatten [ acc, piece ]` in a loop is quadratic; to append bytes a piece at a time, collect the pieces in an array and flatten it once, or build a [`Bytes.Encode.sequence`](Bytes-Encode#sequence) and encode it once.
### Bytes.get
It costs O(1).
### Bytes.slice
It costs O(1), a view that keeps all of the bytes it was cut from alive.

## Module: Bytes.Encode
### header
An `Encoder` describes the bytes to write and holds its width, so building one costs only its own parts, and `encode` allocates the result once at its exact length and writes each piece in order at O(1) a byte: into a zero-filled buffer on JavaScript and natively, and on the BEAM by appending to a binary, which the emulator grows in place. [`bytes`](#bytes) copies its argument only when the encoder is encoded. So a `sequence` built up a piece at a time and encoded once is the linear way to join bytes, where [`Bytes.flatten`](Bytes#flatten) onto an accumulator copies the whole accumulator each time. Each cost is per call.
### Bytes.Encode.encode
It costs O(n) for the n bytes it writes, plus O(1) for each encoder in it.
### Bytes.Encode.signedInt8
It costs O(1).
### Bytes.Encode.signedInt16
It costs O(1).
### Bytes.Encode.signedInt32
It costs O(1).
### Bytes.Encode.unsignedInt8
It costs O(1).
### Bytes.Encode.unsignedInt16
It costs O(1).
### Bytes.Encode.unsignedInt32
It costs O(1).
### Bytes.Encode.float32
It costs O(1).
### Bytes.Encode.float64
It costs O(1).
### Bytes.Encode.bytes
It costs O(1), and [`encode`](#encode) copies the bytes, O(n).
### Bytes.Encode.sequence
It costs O(k) for k encoders, adding up their widths, and a sequence holds its width, so nesting one in another adds O(1).

## Module: Bytes.Decode
### header
A `Decoder` is a function from the bytes and an offset to a value and the next offset, so the costs stated are those of running it: a number reads its fixed width in O(1), [`bytes`](#bytes) answers a view in O(1), and [`string`](#string) checks its bytes in O(n). The combinators add O(1) to the decoders they run. A byte is read in O(1) on every target: `getUint8` on a `DataView` on JavaScript, an index into the bytes natively, `binary:at` on the BEAM. Each cost is per call, n being the number of bytes read.
### Bytes.Decode.decode
It costs what running the decoder costs.
### Bytes.Decode.decodeWithReason
It costs what running the decoder costs.
### Bytes.Decode.signedInt8
It costs O(1).
### Bytes.Decode.signedInt16
It costs O(1).
### Bytes.Decode.signedInt32
It costs O(1).
### Bytes.Decode.unsignedInt8
It costs O(1).
### Bytes.Decode.unsignedInt16
It costs O(1).
### Bytes.Decode.unsignedInt32
It costs O(1).
### Bytes.Decode.float32
It costs O(1).
### Bytes.Decode.float64
It costs O(1).
### Bytes.Decode.string
It costs O(n) for n bytes, checking that they are UTF-8, and on JavaScript decoding them as well.
### Bytes.Decode.bytes
It costs O(1), a view that keeps all of the input alive.
### Bytes.Decode.map
It costs O(1) beyond the decoder it runs.
### Bytes.Decode.map2
It costs O(1) beyond the decoders it runs.
### Bytes.Decode.map3
It costs O(1) beyond the decoders it runs.
### Bytes.Decode.map4
It costs O(1) beyond the decoders it runs.
### Bytes.Decode.map5
It costs O(1) beyond the decoders it runs.
### Bytes.Decode.andThen
It costs O(1) beyond the two decoders it runs and the callback.
### Bytes.Decode.succeed
It costs O(1).
### Bytes.Decode.fail
It costs O(1).
### Bytes.Decode.failWith
It costs O(1).
### Bytes.Decode.loop
It costs O(1) a step beyond the decoders its steps run, and to collect items it should push them onto its state with [`Array.pushLast`](Array#pushLast), which is linear on every target when it pushes onto what the step before answered.

## Doubts
- **Types and constructors have no sentence**: `Array`, `Array.Builder.Builder`, `Bytes`, `Bytes.Endianness(..)` (`LE`, `BE`), `Bytes.Encode.Encoder`, `Bytes.Decode.Decoder` and `Bytes.Decode.Step(..)` (`Loop`, `Done`) are exposed but have no cost of their own. If D751 counts the constructors as exposed values, each is "It costs O(1)."
- **`Array.Builder.empty` on JavaScript**: `tr_new` is `new Array(capacity)`, which may make V8 fill a holey backing store as large as the hint. The hint is capped at 65,536, so "O(1)" holds as a bound, but the per-call constant at a big hint was not measured. Natively and on the BEAM it is O(1) (`geng_prim.h` `tr_new`; `geng_prim.erl` `tr_new/1` ignores the hint).
- **The BEAM's log factor is read, not measured per function.** `get`, `first`, `last` and every traversal over a tree cost O(log₃₂ n) a read (`geng_prim.erl` `ga_get`). §CO4/§CO10/§CO11 measured loops whose steps fit O(1) or O(log n) a call, but no traversal was measured on a tree against one on a tuple. The `Array.Builder` sentences say O(log n) on the BEAM, but `tr_write`'s focus and the tail make most pushes and in-order sets one `setelement` of a 32-wide tuple, so they are nearer O(1) amortized in practice. O(log n) is the bound the code guarantees.
- **The BEAM's `slice` rule is read, not measured, for slices that drop more than 32 elements from the end.** `takeFirst k` with `n - k > 32`, `dropLast k` with `k > 32`, and `removeMany` of more than 32 at the end copy what they keep, O(m), on the BEAM (`arr_slice`'s `N - L > ?W` clause for a tuple; `ga_view`'s `Cnt - To > ?W` clause for a tree). On JavaScript and natively the same slice is a view. Only `dropFirst 1`, `popFirst`, `remove 0` and `insert 0` loops were measured (§CO10). The sentence describes the code.
- **`pushFirst`'s "latest version at the front" on JavaScript** is read from `_Arr_append`. A buffer that the copying branch makes with `al >= bl` (an array grown at the back) has no room at the front, so the first `pushFirst` onto it copies, and later ones write in place. Natively both sides get room (`room / 4` and `room - room / 4`). The amortized O(1) is §CO10's `array-insert-front` measurement, which goes through the same path.
- **`Array.prepend`/`append` on the BEAM**: making the longer array a tree when it is a tuple (`as_tree`) costs O(n) once. The header says this rather than the sentence. §CO10 measured `acc ++ chunk` as linear from 64,000. A join of two tuples within a factor of four of each other still copies both, so a loop that doubles an accumulator is O(n) a step, which is the intent of D752.
- **JavaScript's copy cliff**: §CO4 found that on node a copy past about 16,000 elements is far dearer per element (×125 for ×4 in n with plain `toSpliced`). Every "O(n), copying" sentence is true in its growth but understates the constant there. I did not add this to the sentences.
- **`Bytes.fromString` on the BEAM** joins a two-part string (`str_flat`, D608) in O(n). This is read from `geng_prim.erl:995`, not measured.
- **Existing doc text these sentences must replace or that contradicts them** (not costs, but the person applying the sentences should know):
  - `Array.pushLast`'s paragraph "On the BEAM every push copies the whole array, unless the compiler has rewritten the loop…" has been stale since D715/D716 and should go, replaced by the sentence above.
  - `Array.Builder.set`'s existing paragraph agrees with its sentence and could be shortened to it.
  - `Bytes.slice`'s "copies nothing" and `Bytes.Decode.bytes`' "costs the same at any length" agree with their sentences.
  - `Bytes.Encode.encode`'s example calls `Encode.getStringWidth` and `Encode.string`, which do not exist.
  - `Bytes.Decode.loop`'s example uses Elm's `(n, xs)` tuples and `x :: xs`. Its accumulation should become `Array.pushLast` if the loop sentence's advice is kept.
