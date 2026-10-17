## Module: Dict
### header
Costs are per call, and they are counted in comparisons of keys, which is what they are for a key whose `compare` costs O(1); a key whose comparison reads its value multiplies each O(log n) below by what one comparison costs. A dictionary is a red-black tree of records, `{ color, key, value, left, right }`, with no stored size, and it is the same Geng code on every target, so each cost here is the same on all three. A loop that threads one dictionary through `set`, `update`, `updateWithDefault` or `remove` and keeps no older version writes the tree in place on JavaScript and natively (D579), which changes the constant and not the growth; on the BEAM each change copies its path. Two different `String` keys on JavaScript are both scanned whole for a surrogate before they are ordered, unless both are Latin-1, where natively and on the BEAM a comparison reads only their common prefix.
### Dict.empty
It costs O(1).
### Dict.singleton
It costs O(1).
### Dict.set
It costs O(log n) comparisons of keys and allocates a new path of O(log n) nodes, which a loop that keeps no older version writes in place instead on JavaScript and natively.
### Dict.update
It costs one descent, O(log n) comparisons of keys, and a second descent when `alter` answers `Nothing` for a key that is present, to remove it.
### Dict.updateWithDefault
It costs one descent, O(log n) comparisons of keys, as `update` does.
### Dict.remove
It costs O(log n), up to two comparisons of keys at each level, and it rebuilds the path even when the key is absent.
### Dict.isEmpty
It costs O(1).
### Dict.count
It costs O(n), since a dictionary does not store its size: it walks every entry, so ask `isEmpty` to know whether there are any, and keep a count beside the dictionary when a loop needs one.
### Dict.get
It costs O(log n) comparisons of keys, and at `String` keys on JavaScript each comparison of two different keys scans both whole strings unless both are Latin-1.
### Dict.member
It costs O(log n) comparisons of keys, as `get` does.
### Dict.first
It costs O(log n): it walks down the left edge of the tree.
### Dict.last
It costs O(log n): it walks down the right edge of the tree.
### Dict.findFirst
It costs one call of the test for each pair from the lowest key up to the first that passes, O(n) when none does.
### Dict.findLast
It costs one call of the test for each pair from the highest key down to the first that passes, O(n) when none does.
### Dict.any
It costs one call of the test for each pair up to the first that passes, O(n) when none does.
### Dict.all
It costs one call of the test for each pair up to the first that fails, O(n) when all pass.
### Dict.keys
It costs O(n): one walk of the tree into an `Array.Builder`.
### Dict.values
It costs O(n): one walk of the tree into an `Array.Builder`.
### Dict.map
It costs O(n) calls of the function, and it keeps the tree's shape, comparing no keys.
### Dict.foldl
It costs O(n) calls of the function, from the lowest key to the highest.
### Dict.foldr
It costs O(n) calls of the function, from the highest key to the lowest.
### Dict.keepIf
It costs O(n log n): it sets each pair that passes into a new tree, though the pairs arrive in order.
### Dict.mapAndKeepJust
It costs O(n log n): it sets each `Just` into a new tree, though the pairs arrive in order.
### Dict.partition
It costs O(n log n): it sets each pair into one of two new trees, though the pairs arrive in order.
### Dict.union
It costs O(m log (m + n)) for a first dictionary of m pairs, since each of them is set into the second, so put the smaller first when the other is the one that grows.
### Dict.intersect
It costs O(m log n) for a first dictionary of m pairs and a second of n, one lookup in the second for each of the first's keys, and O(k log k) to build the k pairs it keeps.
### Dict.diff
It costs O(s log l) for a smaller dictionary of s pairs and a larger of l, whichever is first: it compares the two sizes in O(s), and then keeps the first's keys that the second lacks, or removes the second's keys from the first.
### Dict.merge
It costs O(n + m) comparisons of keys and calls of the three functions, walking both dictionaries once in key order after copying the left one's pairs into an array, each step through which costs O(log₃₂ n) on the BEAM.
### Dict.fromStringPairs
It costs O(n log n) comparisons of strings, one `set` for each pair.

## Module: Set
### header
A set is a `Dict` whose values are `{}`, so each cost here is `Dict`'s: a red-black tree with no stored size, the same Geng code on every target, and in-place writes on JavaScript and natively for a loop of `set` or `remove` that keeps no older version. Costs are per call, counted in comparisons of members, which a `String` member on JavaScript makes dearer as `Dict` describes. `==` on two sets builds both as arrays before it compares anything, O(n + m), where `Dict`'s `==` compares the sizes first.
### Set.empty
It costs O(1).
### Set.singleton
It costs O(1).
### Set.set
It costs O(log n) comparisons of members and allocates a new path of O(log n) nodes.
### Set.remove
It costs O(log n), up to two comparisons of members at each level, and it rebuilds the path even when the member is absent.
### Set.toggle
It costs two descents, O(log n) comparisons each: a lookup, and then a `set` or a `remove`.
### Set.isEmpty
It costs O(1).
### Set.member
It costs O(log n) comparisons of members.
### Set.count
It costs O(n), since a set does not store its size: it walks every member, so ask `isEmpty` to know whether there are any, and keep a count beside the set when a loop needs one.
### Set.first
It costs O(log n): it walks down the left edge of the tree.
### Set.last
It costs O(log n): it walks down the right edge of the tree.
### Set.findFirst
It costs one call of the test for each member from the lowest up to the first that passes, O(n) when none does.
### Set.findLast
It costs one call of the test for each member from the highest down to the first that passes, O(n) when none does.
### Set.any
It costs one call of the test for each member up to the first that passes, O(n) when none does.
### Set.all
It costs one call of the test for each member up to the first that fails, O(n) when all pass.
### Set.union
It costs O(m log (m + n)) for a first set of m members, since each of them is set into the second, so put the smaller first when the other is the one that grows.
### Set.intersect
It costs O(m log n) for a first set of m members and a second of n, one lookup in the second for each of the first's members, and O(k log k) to build the k it keeps.
### Set.diff
It costs O(s log l) for a smaller set of s members and a larger of l, whichever is first: it compares the two sizes in O(s), and then keeps the first's members that the second lacks, or removes the second's members from the first.
### Set.toArray
It costs O(n): one walk of the tree into an `Array.Builder`.
### Set.fromArray
It costs O(n log n): one `set` for each element, even when the array is already sorted.
### Set.map
It costs O(n log n): one call of the function and one `set` into a new tree for each member.
### Set.foldl
It costs O(n) calls of the function, from the lowest member to the highest.
### Set.foldr
It costs O(n) calls of the function, from the highest member to the lowest.
### Set.keepIf
It costs O(n log n): it sets each member that passes into a new tree, though the members arrive in order.
### Set.mapAndKeepJust
It costs O(n log n): one call of the function and one `set` into a new tree for each `Just`.
### Set.partition
It costs O(n log n): it sets each member into one of two new trees, though the members arrive in order.

## Module: Basics
### header
Costs are per call. An `Int` is a 32-bit integer on every target (a JavaScript number, a C `int32_t`, an Erlang integer wrapped to 32 bits) and a `Float` an IEEE double, so arithmetic on either is O(1), and on the BEAM a `Float` operation is a guarded call, since a `Float` there may be an atom standing for NaN or an infinity (A1). `Int64` and `UInt64` are BigInts on JavaScript, about 2.2 times a float on timestamp-shaped code and 20 to 30 times an `Int` in arithmetic-heavy loops (`int64-migration.md`), and a `Float32` is rounded after every operation, with `Math.fround` on JavaScript. `==` and `compare` cost what the instance at the type costs: O(1) at a number, `Char` or `Bool`, a walk to the first difference at a `String` or an `Array`, and a derived instance compares components in order and stops at the first that differs. `++` on strings and arrays writes in place onto the latest version of an operand on JavaScript and natively, so a loop that appends to an accumulator is linear there.
### Basics.(+)
It costs O(1) at every numeric type.
### Basics.(-)
It costs O(1) at every numeric type.
### Basics.(*)
It costs O(1) at every numeric type.
### Basics.(^)
It costs one multiplication or two for each bit of an integer exponent, at most the type's width, and at `Float` and `Float32` one run of fdlibm's `pow` written in Geng, a constant factor over the host's own (`m2-fdlibm.md` §FD13).
### Basics.negate
It costs O(1) at every numeric type.
### Basics.(//)
It costs O(1): a test of the divisor for zero and one division.
### Basics.divFloor
It costs O(1): a test of the divisor for zero, one division and one remainder.
### Basics.remainderBy
It costs O(1): a test of the divisor for zero and one remainder.
### Basics.modBy
It costs O(1): a test of the divisor for zero and one remainder.
### Basics.(/)
It costs O(1), and at `Float32` a rounding to single precision after the division.
### Basics.isNaN
It costs O(1).
### Basics.isInfinite
It costs O(1).
### Basics.toFloat
It costs O(1).
### Basics.(==)
It costs what the type's `eq` costs: O(1) at a number, a `Char` or a `Bool`, O(1) for two `String`s or `Array`s of different lengths and at most the length otherwise, and for a derived instance a comparison of the components in order that stops at the first that differs (`Dict`'s and `Set`'s say their own).
### Basics.(/=)
It costs what `==` costs at the type.
### Basics.compare
It costs what the type's `compare` costs: O(1) at a number or a `Char`, the common prefix of two `Array`s, and of two `String`s natively and on the BEAM, while on JavaScript two different strings are both scanned whole for a surrogate unless both are Latin-1; a derived instance orders by constructor first and then compares components until the first that is not `EQ`.
### Basics.(<)
It costs one `compare`.
### Basics.(>)
It costs one `compare`.
### Basics.(<=)
It costs one `compare`.
### Basics.(>=)
It costs one `compare`.
### Basics.max
It costs one `compare`.
### Basics.min
It costs one `compare`.
### Basics.clamp
It costs at most two `compare`s.
### Basics.not
It costs O(1).
### Basics.(&&)
It costs O(1), and the operator does not evaluate its right operand when the left one is `False`.
### Basics.(||)
It costs O(1), and the operator does not evaluate its right operand when the left one is `True`.
### Basics.xor
It costs O(1).
### Basics.(++)
At `String` and `Array` it costs the operand added, amortized, when the other is the latest version grown at that end (on JavaScript a string append is V8's, which joins the two at once and copies when the result is next read), and O(n + m) otherwise, except that on the BEAM an `Array` append pushes the shorter operand onto the longer as a tree, O(k log₃₂ n) for k pushed, unless both are flat and longer than 32 and within a factor of four of each other, which copies both.
### Basics.identity
It costs O(1).
### Basics.(<|)
It costs one call.
### Basics.(|>)
It costs one call.
### Basics.(<<)
It costs O(1) to compose, and two calls each time the composition is called.
### Basics.(>>)
It costs O(1) to compose, and two calls each time the composition is called.
### Basics.never
It costs nothing, since no value of `Never` exists to call it with.

## Module: Maybe
### header
none
### Maybe.hasValue
It costs one `==` of the contained value, at its type.
### Maybe.checkValue
It costs one call of the test, or O(1) for `Nothing`.
### Maybe.keepIf
It costs one call of the test, or O(1) for `Nothing`.
### Maybe.withDefault
It costs O(1).
### Maybe.withDefaultLazy
It costs O(1), and one call of the default's function for `Nothing`.
### Maybe.map
It costs one call of the function, or O(1) for `Nothing`.
### Maybe.map2
It costs one call of the function, or O(1) when either is `Nothing`.
### Maybe.map3
It costs one call of the function, or O(1) when any is `Nothing`.
### Maybe.andMap
It costs one call of the function, or O(1) when either is `Nothing`.
### Maybe.andThen
It costs one call of the callback, or O(1) for `Nothing`.

## Module: Result
### header
none
### Result.hasValue
It costs one `==` of the contained value, at its type.
### Result.checkValue
It costs one call of the test, or O(1) for an `Err`.
### Result.firstOk
It costs one look at each result up to the first `Ok`, O(n) when there is none.
### Result.allOk
It costs O(n): one pass to collect the errors and, when there are none, a second to collect the values.
### Result.sequence
It costs O(n): one pass collecting the values into an `Array.Builder`, which stops at the first `Err`.
### Result.sequenceMap
It costs one call of the function for each element up to the first `Err`, collected into an `Array.Builder`, so O(n) in all.
### Result.map
It costs one call of the function, or O(1) for an `Err`.
### Result.map2
It costs one call of the function, or O(1) when either is an `Err`.
### Result.map3
It costs one call of the function, or O(1) when any is an `Err`.
### Result.andMap
It costs one call of the function, or O(1) when either is an `Err`.
### Result.andThen
It costs one call of the callback, or O(1) for an `Err`.
### Result.onError
It costs one call of the callback, or O(1) for an `Ok`.
### Result.withDefault
It costs O(1).
### Result.withDefaultLazy
It costs O(1), and one call of the default's function for an `Err`.
### Result.toMaybe
It costs O(1).
### Result.fromMaybe
It costs O(1).
### Result.mapError
It costs one call of the function, or O(1) for an `Ok`.

## Module: Task
### header
A `Task` is a description: a tree of nodes that each target's scheduler interprets, JavaScript objects stepped by the helpers the compiler emits, C structs natively, and on the BEAM Erlang terms run by `geng_rt` in the Erlang process that runs the tree. Building a task costs O(1) a node, and running one costs a scheduler step a node on top of what the task's own functions cost. `concurrent`, `race` and `map2` run each task in a light-weight process of the scheduler's, which is not an Erlang process on the BEAM and not a thread anywhere; `parallel` on the BEAM is the one that starts an Erlang process for each task. Costs are per call.
### Task.succeed
It costs O(1): one node.
### Task.fail
It costs O(1): one node.
### Task.map
It costs O(1) to build, and one scheduler step beyond the task when it runs.
### Task.map2
It costs O(1) to build, and when it runs it starts both tasks in light-weight processes, as `concurrent` does, unless one of them is already a `succeed` or the first a `fail`, which makes it a `map` or the failure itself.
### Task.map3
It costs O(1) to build, and when it runs two nested `map2`s, three tasks in light-weight processes.
### Task.andMap
It costs a `map2`.
### Task.sequence
It costs O(n log n) element copies for n tasks, which it splits in halves and appends, and it runs them one after another.
### Task.concurrent
It costs one light-weight process for each task, O(n) natively and on JavaScript and O(n log n) on the BEAM, where each result waits in an Erlang map until all have arrived.
### Task.parallel
It costs what `concurrent` costs, and on the BEAM also an Erlang process for each task, with what each task captures and answers copied between processes; on JavaScript and natively it is `concurrent`.
### Task.race
It costs one light-weight process for each task, O(n), and when the first settles the cancellation of the rest, release handlers included.
### Task.andThen
It costs O(1) to build, and one scheduler step beyond the two tasks when it runs.
### Task.await
It costs O(1) to build, and one scheduler step beyond the two tasks when it runs, as `andThen` does.
### Task.onError
It costs O(1) to build, and one scheduler step beyond the task when it fails.
### Task.mapError
It costs an `onError`: O(1) to build, and one step when the task fails.
### Task.bracket
It costs O(1) to build, and one stack frame for the release task, which runs however the body ends.
### Task.finally
It costs a `bracket`: O(1) to build, and one stack frame for the release task.

## Module: Task.Context
### header
A context is an array of key and value strings that the scheduler keeps with each process (D449), and each function here turns it into a `Dict` to read it, so its costs grow with the number k of keys in the context, which is small in practice. Costs are per call.
### Task.Context.current
It costs O(k log k) for k keys: it builds a `Dict` from the context's entries.
### Task.Context.get
It costs O(k log k) for k keys, since it builds the whole context as a `Dict` before the lookup, so read `current` once where a task asks for several keys.
### Task.Context.with
It costs O(k log k + f log (k + f)) for k keys in the context and f in `fields`: it builds the context as a `Dict`, unions `fields` into it and turns it back into an array, which the task then runs under.

## Module: Process
### header
none
### Process.spawn
It costs O(1): it makes a light-weight process and queues it.
### Process.sleep
It costs one timer: a push onto the runtime's heap of timers natively, O(log t) in the t pending, `setTimeout` on JavaScript, and on the BEAM a `receive` in a tree of one process, or a timer process otherwise.
### Process.kill
It costs a walk of the killed process's stack to find its release handlers, O(its depth), and then what those handlers do, which it waits for.
### Process.work
It costs one step: one system call natively (`clock_gettime`) and on node (`process.cpuUsage`), with a `BigInt` built from it on JavaScript, and one `erlang:statistics(reductions)` on the BEAM.

## Module: Math
### header
Costs are per call, and every function here is O(1). `sqrt` and the four roundings are the host's own operations; `cos`, `sin`, `tan`, `acos`, `asin`, `atan`, `atan2` and `logBase` are fdlibm's C ported to Geng (A9, `m2-fdlibm.md`), the same code on every target so that their answers are the same bits everywhere, and that costs a constant factor over the host's own: `m2-fdlibm.md` measured them on node 22 and OTP 27 in 2026-09 at 1.0 to 5.6 times the host's on JavaScript and 16.7 to 78.5 times on the BEAM, before much of the BEAM backend's later work, so the BEAM's ratios may have moved. Natively the same Geng is compiled to C, and it has not been measured against libm.
### Math.round
It costs O(1): a floor, a comparison and a saturating conversion.
### Math.floor
It costs O(1): a floor and a saturating conversion.
### Math.ceiling
It costs O(1): a ceiling and a saturating conversion.
### Math.truncate
It costs O(1): a truncation and a saturating conversion.
### Math.abs
It costs O(1): one comparison and at most one subtraction.
### Math.sqrt
It costs O(1): the host's square root.
### Math.logBase
It costs one fdlibm `log10` when the base is 10 and two fdlibm `log`s and a division otherwise, a constant factor over the host's own.
### Math.e
It costs O(1): it is a constant.
### Math.pi
It costs O(1): it is a constant.
### Math.maxSafeInteger
It costs O(1): it is a constant.
### Math.minSafeInteger
It costs O(1): it is a constant.
### Math.maxFloat
It costs O(1): it is a constant.
### Math.minFloat
It costs O(1): it is a constant.
### Math.degrees
It costs O(1): a multiplication and a division.
### Math.radians
It costs O(1): it answers its argument.
### Math.turns
It costs O(1): one multiplication.
### Math.cos
It costs O(1): fdlibm's `cos` in Geng, a constant factor over the host's own.
### Math.sin
It costs O(1): fdlibm's `sin` in Geng, a constant factor over the host's own.
### Math.tan
It costs O(1): fdlibm's `tan` in Geng, a constant factor over the host's own.
### Math.acos
It costs O(1): fdlibm's `acos` in Geng, a constant factor over the host's own.
### Math.asin
It costs O(1): fdlibm's `asin` in Geng, a constant factor over the host's own.
### Math.atan
It costs O(1): fdlibm's `atan` in Geng, a constant factor over the host's own.
### Math.atan2
It costs O(1): fdlibm's `atan2` in Geng, a constant factor over the host's own.
### Math.toBits
It costs O(1), a reinterpretation of the bits, which on JavaScript builds a `BigInt`.
### Math.fromBits
It costs O(1), a reinterpretation of the bits, read from a `BigInt` on JavaScript.

## Module: Bitwise
### header
Costs are per call, and every function here is O(1) at every type. The logical operations are one machine operation each; a shift is one as well, with a comparison or two that clamp its count (A4), which constant folding removes where the count is a literal. At `Int64` and `UInt64` on JavaScript each is a `BigInt` operation, a shift count widened to a `BigInt` first, and on the BEAM a 64-bit value beyond 2^59 in magnitude is a bignum on the heap.
### Bitwise.and
It costs O(1).
### Bitwise.or
It costs O(1).
### Bitwise.xor
It costs O(1).
### Bitwise.complement
It costs O(1).
### Bitwise.shiftLeftBy
It costs O(1): one shift, and a clamp of the count.
### Bitwise.shiftRightBy
It costs O(1): one shift, and a clamp of the count.
### Bitwise.shiftRightZfBy
It costs O(1): one shift, and a clamp of the count.
### Bitwise.countLeadingZeros
It costs O(1): one instruction natively, `Math.clz32` on JavaScript, and on the BEAM a loop of at most 32 shifts.

## Module: Random
### header
A generator is a function from a `Seed` to a value and the next seed, and a seed is PCG's two `UInt32` words, so one step of it is a few 32-bit operations on every target, on plain numbers on JavaScript and not BigInts. The costs below are per draw, a run of the generator by `step` or `generate`; building a generator costs O(1) unless its sentence says otherwise.
### Random.int
It costs O(1) per draw, expected: one step, and another for each rare draw that falls in the biased remainder of the range.
### Random.float
It costs O(1) per draw: two steps.
### Random.uniform
It costs O(k) to build for k options, and per draw a walk of the options to the one it picks, O(k) natively and on JavaScript and on the BEAM O(k²) below 64 options and O(k log₃₂ k) above, since each step of the walk there copies or slices the rest.
### Random.weighted
It costs O(k) to build for k options, and per draw a walk of the options to the one it picks, O(k) natively and on JavaScript and on the BEAM O(k²) below 64 options and O(k log₃₂ k) above, since each step of the walk there copies or slices the rest.
### Random.constant
It costs O(1) per draw.
### Random.array
It costs n draws of the generator, collected in O(n) natively and on JavaScript and in O(n log₃₂ n) on the BEAM.
### Random.pair
It costs a draw of each of the two generators.
### Random.map
It costs a draw of the generator and one call of the function.
### Random.map2
It costs a draw of each generator and one call of the function.
### Random.map3
It costs a draw of each generator and one call of the function.
### Random.andMap
It costs a draw of each generator and one call of the function.
### Random.andThen
It costs a draw of the first generator, one call of the callback, and a draw of the generator it answers.
### Random.lazy
It costs one call of the callback at each draw, and a draw of the generator it answers.
### Random.minInt
It costs O(1): it is a constant.
### Random.maxInt
It costs O(1): it is a constant.
### Random.generate
It costs one read of the host's entropy, `crypto.getRandomValues` on JavaScript, `getrandom(2)` natively and `crypto:strong_rand_bytes` on the BEAM, and one draw of the generator.
### Random.seedFromEntropy
It costs one read of the host's entropy, `crypto.getRandomValues` on JavaScript, `getrandom(2)` natively and `crypto:strong_rand_bytes` on the BEAM.
### Random.step
It costs one draw of the generator.
### Random.initialSeed
It costs O(1): two steps.
### Random.independentSeed
It costs O(1) per draw: three steps.

## Module: Time
### header
A `Posix` and a `Duration` hold an `Int64` of milliseconds, which is a `BigInt` on JavaScript, so their arithmetic there is a `BigInt` operation, about 2.2 times a float's on timestamp-shaped code (`int64-migration.md`). A `Zone` is an offset and an array of eras, and the calendar functions walk the eras to the first that starts before the time they are asked about, so they cost O(1) at `utc` and at `here`'s zone, which have none. Costs are per call.
### Time.now
It costs one read of the wall clock, and on JavaScript a `BigInt` built from it.
### Time.every
It costs O(1) to start a repeating timer, natively a heap entry, O(log t) in the t timers pending, and then one emit into the source at each tick.
### Time.cancel
It costs O(1).
### Time.posixToMillis
It costs O(1).
### Time.millisToPosix
It costs O(1).
### Time.milliseconds
It costs O(1).
### Time.seconds
It costs O(1): one `Int64` multiplication.
### Time.minutes
It costs O(1): one `Int64` multiplication.
### Time.hours
It costs O(1): one `Int64` multiplication.
### Time.days
It costs O(1): one `Int64` multiplication.
### Time.inMilliseconds
It costs O(1).
### Time.inSeconds
It costs O(1): one `Int64` division.
### Time.inMinutes
It costs O(1): one `Int64` division.
### Time.inHours
It costs O(1): one `Int64` division.
### Time.inDays
It costs O(1): one `Int64` division.
### Time.add
It costs O(1): one `Int64` addition.
### Time.diff
It costs O(1): one `Int64` subtraction.
### Time.utc
It costs O(1).
### Time.here
It costs one query of the host's current UTC offset.
### Time.toYear
It costs O(e) for a zone of e eras, a walk to the era the time falls in that is O(e²) on the BEAM below 64 eras, where each step copies the rest, and then a constant amount of calendar arithmetic.
### Time.toMonth
It costs O(e) for a zone of e eras, a walk to the era the time falls in that is O(e²) on the BEAM below 64 eras, where each step copies the rest, and then a constant amount of calendar arithmetic.
### Time.toDay
It costs O(e) for a zone of e eras, a walk to the era the time falls in that is O(e²) on the BEAM below 64 eras, where each step copies the rest, and then a constant amount of calendar arithmetic.
### Time.toWeekday
It costs O(e) for a zone of e eras, a walk to the era the time falls in that is O(e²) on the BEAM below 64 eras, where each step copies the rest, and then a division and a remainder.
### Time.toHour
It costs O(e) for a zone of e eras, a walk to the era the time falls in that is O(e²) on the BEAM below 64 eras, where each step copies the rest, and then a division and a remainder.
### Time.toMinute
It costs O(e) for a zone of e eras, a walk to the era the time falls in that is O(e²) on the BEAM below 64 eras, where each step copies the rest, and then a remainder.
### Time.toSecond
It costs O(1), since it does not look at the zone: an `Int64` division and remainder.
### Time.toMillis
It costs O(1), since it does not look at the zone: an `Int64` remainder.
### Time.customZone
It costs O(1).
### Time.getZoneName
It costs one query of the host: `Intl.DateTimeFormat` on JavaScript, and natively `TZ`, the `/etc/localtime` link or `/etc/timezone`.

## Module: Int64
### header
An `Int64` is a JavaScript `BigInt`, wrapped with `BigInt.asIntN` after each operation that can leave the range, so every operation on one there, the conversions here and the arithmetic in `Basics` alike, is a `BigInt` operation: about 2.2 times a float's on timestamp-shaped code and 20 to 30 times an `Int`'s in arithmetic-heavy loops (`int64-migration.md`). Natively it is an `int64_t`, and on the BEAM an Erlang integer wrapped to 64 bits after each operation, which is a bignum on the heap beyond 2^59 in magnitude. Every function here is O(1). Costs are per call.
### Int64.minValue
It costs O(1): it is a constant.
### Int64.maxValue
It costs O(1): it is a constant.
### Int64.fromInt
It costs O(1).
### Int64.toInt
It costs O(1): two comparisons and a narrowing.
### Int64.toIntWrap
It costs O(1).
### Int64.toIntChecked
It costs O(1): two comparisons and a narrowing.
### Int64.fromUInt32
It costs O(1).
### Int64.fromUInt64
It costs O(1): a comparison and a reinterpretation.
### Int64.fromUInt64Wrap
It costs O(1).
### Int64.fromUInt64Checked
It costs O(1): a comparison and a reinterpretation.
### Int64.toFloat
It costs O(1).
### Int64.round
It costs O(1): a floor, a comparison and a saturating conversion.
### Int64.floor
It costs O(1): a floor and a saturating conversion.
### Int64.ceiling
It costs O(1): a ceiling and a saturating conversion.
### Int64.truncate
It costs O(1): a truncation and a saturating conversion.

## Module: UInt64
### header
A `UInt64` is a JavaScript `BigInt`, wrapped with `BigInt.asUintN` after each operation that can leave the range, so every operation on one there is a `BigInt` operation, at `Int64`'s cost: about 2.2 times a float's on timestamp-shaped code and 20 to 30 times an `Int`'s in arithmetic-heavy loops (`int64-migration.md`). Natively it is a `uint64_t`, and on the BEAM an Erlang integer masked to 64 bits after each operation, which is a bignum on the heap from 2^59 up. Every function here is O(1). Costs are per call.
### UInt64.minValue
It costs O(1): it is a constant.
### UInt64.maxValue
It costs O(1): it is a constant.
### UInt64.fromInt
It costs O(1).
### UInt64.fromIntWrap
It costs O(1).
### UInt64.fromIntChecked
It costs O(1).
### UInt64.toInt
It costs O(1).
### UInt64.toIntWrap
It costs O(1).
### UInt64.toIntChecked
It costs O(1).
### UInt64.fromUInt32
It costs O(1).
### UInt64.fromInt64
It costs O(1).
### UInt64.fromInt64Wrap
It costs O(1).
### UInt64.fromInt64Checked
It costs O(1).
### UInt64.toFloat
It costs O(1).
### UInt64.round
It costs O(1): a floor, comparisons and a saturating conversion.
### UInt64.floor
It costs O(1): a floor and a saturating conversion.
### UInt64.ceiling
It costs O(1): a ceiling and a saturating conversion.
### UInt64.truncate
It costs O(1): a truncation and a saturating conversion.

## Module: UInt32
### header
A `UInt32` is a JavaScript number kept in `[0, 2^32)` by `>>> 0` after each operation, a `uint32_t` natively, and an Erlang integer masked to 32 bits on the BEAM, so each operation on one costs about what an `Int`'s does, and none is a `BigInt`. Every function here is O(1). Costs are per call.
### UInt32.minValue
It costs O(1): it is a constant.
### UInt32.maxValue
It costs O(1): it is a constant.
### UInt32.fromInt
It costs O(1).
### UInt32.fromIntWrap
It costs O(1).
### UInt32.fromIntChecked
It costs O(1).
### UInt32.toInt
It costs O(1).
### UInt32.toIntWrap
It costs O(1).
### UInt32.toIntChecked
It costs O(1).
### UInt32.fromInt64
It costs O(1), and on JavaScript it reads a `BigInt`.
### UInt32.fromInt64Wrap
It costs O(1), and on JavaScript it reads a `BigInt`.
### UInt32.fromInt64Checked
It costs O(1), and on JavaScript it reads a `BigInt`.
### UInt32.fromUInt64
It costs O(1), and on JavaScript it reads a `BigInt`.
### UInt32.fromUInt64Wrap
It costs O(1), and on JavaScript it reads a `BigInt`.
### UInt32.fromUInt64Checked
It costs O(1), and on JavaScript it reads a `BigInt`.
### UInt32.toFloat
It costs O(1).
### UInt32.round
It costs O(1): a floor, comparisons and a saturating conversion.
### UInt32.floor
It costs O(1): a floor and a saturating conversion.
### UInt32.ceiling
It costs O(1): a ceiling and a saturating conversion.
### UInt32.truncate
It costs O(1): a truncation and a saturating conversion.

## Module: Int8
### header
none
### Int8.minValue
It costs O(1): it is a constant.
### Int8.maxValue
It costs O(1): it is a constant.
### Int8.toInt
It costs O(1).
### Int8.fromInt
It costs O(1): two comparisons and a narrowing.
### Int8.fromIntWrap
It costs O(1).
### Int8.fromIntChecked
It costs O(1): two comparisons and a narrowing.
### Int8.toFloat
It costs O(1).

## Module: UInt8
### header
none
### UInt8.minValue
It costs O(1): it is a constant.
### UInt8.maxValue
It costs O(1): it is a constant.
### UInt8.toInt
It costs O(1).
### UInt8.fromInt
It costs O(1): two comparisons and a narrowing.
### UInt8.fromIntWrap
It costs O(1).
### UInt8.fromIntChecked
It costs O(1): two comparisons and a narrowing.
### UInt8.toFloat
It costs O(1).

## Module: Int16
### header
none
### Int16.minValue
It costs O(1): it is a constant.
### Int16.maxValue
It costs O(1): it is a constant.
### Int16.toInt
It costs O(1).
### Int16.fromInt
It costs O(1): two comparisons and a narrowing.
### Int16.fromIntWrap
It costs O(1).
### Int16.fromIntChecked
It costs O(1): two comparisons and a narrowing.
### Int16.toFloat
It costs O(1).

## Module: UInt16
### header
none
### UInt16.minValue
It costs O(1): it is a constant.
### UInt16.maxValue
It costs O(1): it is a constant.
### UInt16.toInt
It costs O(1).
### UInt16.fromInt
It costs O(1): two comparisons and a narrowing.
### UInt16.fromIntWrap
It costs O(1).
### UInt16.fromIntChecked
It costs O(1): two comparisons and a narrowing.
### UInt16.toFloat
It costs O(1).

## Module: Float32
### header
A `Float32` is a JavaScript number rounded with `Math.fround` after every operation, a C `float` natively, and on the BEAM an Erlang float rounded through 32 bits after every operation, so arithmetic on one costs more than on a `Float` on JavaScript and the BEAM. Every function here is O(1). Costs are per call.
### Float32.fromFloat
It costs O(1): one rounding to single precision.
### Float32.toFloat
It costs O(1).
### Float32.toBits
It costs O(1), a reinterpretation of the bits.
### Float32.fromBits
It costs O(1), a reinterpretation of the bits.

## Module: Debug
### header
none
### Debug.log
It costs what `inspect` of the value costs, which grows with the size of its rendering, and one write of that line to standard error.
### Debug.todo
It costs O(1), and it ends the program.

## Module: Console
### header
none
### Console.write
It costs O(n) in the string's bytes: `write(2)` until every byte is taken natively, a `stream.write` on node whose task completes in its callback, and an `io:put_chars` to the standard I/O server on the BEAM.
### Console.writeErr
It costs O(n) in the string's bytes: `write(2)` until every byte is taken natively, a `stream.write` on node whose task completes in its callback, and an `io:put_chars` to the standard error server on the BEAM.

## Module: Source
### header
A source is a queue of events with at most one parked reader: a JavaScript array on JavaScript, a ring of slots that doubles when full natively, and on the BEAM an Erlang process of its own holding an Erlang `queue`, so reading one there is a message to that process and an answer back. Costs are per call.
### Source.new
It costs O(1): an empty mailbox, and on the BEAM the Erlang process that holds it.
### Source.next
It costs amortized O(1) natively and on the BEAM, where it is a message to the source's process and back, and on JavaScript an `Array.prototype.shift` of the queue, which V8 makes O(1) for a short queue and may make O(the queue's length) for a long one.
### Source.close
It costs O(1), and it answers a parked reader `Nothing`.

## Module: Inbound
### header
On JavaScript nothing is checked and `inbound` answers the term (D419); natively it checks the shape of the boxed value once (D516); on the BEAM the backend generates, for each type it is used at, a walk of the term that checks it, so its cost grows with the term, and a `Dict` or a `Set` arrives as an Erlang map that is sorted under the key's order and built into a tree. Costs are per call.
### Inbound.inbound
It costs O(1) on JavaScript and natively, and on the BEAM O(the size of the term), plus O(n log n) to sort and build each `Dict` or `Set` of n entries in it.

## Module: Outbound
### header
On JavaScript nothing is converted and `outbound` answers the value (D200); natively it boxes the value's slot, one allocation (D516); on the BEAM the backend generates, for each type it is used at, a conversion that walks the value into the shape every `beam` package is promised, a record a map and a `Dict` or a `Set` an Erlang map, so its cost grows with the value. Costs are per call.
### Outbound.outbound
It costs O(1) on JavaScript, one allocation natively, and on the BEAM O(the size of the value), each `Dict` or `Set` of n entries becoming an Erlang map of n insertions.

## Module: Migrate
### header
On JavaScript nothing is upgraded in place and `migrate` answers the term; natively it is `Inbound`'s check of the boxed value's shape (D516); on the BEAM the backend generates a walk of the value at the new build's type, which rebuilds each `Dict` or `Set` under the new build's order, so its cost grows with the value. Costs are per call.
### Migrate.migrate
It costs O(1) on JavaScript and natively, and on the BEAM O(the size of the value), plus O(n log n) to sort and rebuild each `Dict` or `Set` of n entries in it.

## Module: Extern
### header
none

## Doubts
- `Source.next` on JavaScript: `_SourcePrim_next` calls `source.queue.shift()` (`Prim.hs`, `sourceHelpers`). V8 left-trims a short array's backing store in O(1) and falls back to moving the elements for some long ones; which, and from what length, was not measured, so the sentence says "may".
- `Math`'s ratios (and `Basics.(^)`'s 4.2 and 78.5) are `m2-fdlibm.md` §FD11–§FD13's, measured 2026-09-21 on node 22 and OTP 27. The BEAM backend has changed since (the top-tier work, D716 and after), so the BEAM ratios may be stale; nothing natively was measured. Re-measure before printing numbers, or drop them for "a constant factor over the host's".
- `Task.sequence` O(n log n): read, not measured. `Array.prepend` on JavaScript and natively writes the second half in place onto the first when the first is the latest version (`_Arr_append`), which halves the copying but leaves O(n log n); the D287 comment in `Task.geng` predates D703/D709.
- `Task.concurrent` O(n log n) on the BEAM is read from `geng_rt.erl`'s `child/6` (each result put in a map, then a list comprehension of `maps:get` at the end); not measured.
- `Basics.(++)` on JavaScript strings: that V8 joins two strings in O(1) and flattens when the result is next read is V8's documented behaviour (cons strings), not measured here; the fork's `SAppend` is plain `+`.
- `Basics.(==)` at `String` on JavaScript: `===`, which V8 answers at once for different lengths on flat strings; for a cons string it may flatten first. Natively (`geng_string_equal`) and on the BEAM (`str_eq`) the lengths are compared first, read from the code.
- `Random.uniform`/`weighted` and `Time.to*` on the BEAM: the O(k²) and O(e²) below 64 rest on `arr_slice` copying any result shorter than `geng_limits:arr_tree_from()`, whose least value is 64 (`?TREE_FROM_LEAST`); its configured value was not read.
- `Dict.merge`'s O(log₃₂ n) a step on the BEAM assumes `Array.Builder.toArray` answers a tuple of 64 or more that the first `popFirst` makes a tree (`arr_slice`), or a tree; what `toArray` answers on the BEAM is the `Array.Builder` drafter's to confirm.
- `Inbound`, `Outbound` and `Migrate` on the BEAM: the `Dict`/`Set` costs are read from `geng_in.erl` (`dict_in`, `dict_out`, `dict_kept`); the per-type walk `Geng.Beam.Inbound` generates was not read, so "O(the size of the term)" is the shape of that walk as the module docs describe it.
- `Result.allOk`'s O(n) assumes `Array.mapAndKeepJust` (over `mapAndFlatten`) is linear; that is the `Array` drafter's to confirm.
- `Debug.log` defers to `inspect`'s cost; §CO10 registers that derived `Inspect` of a deeply nested value on the BEAM still steps ×10 from 256,000, which the `Inspect` drafter's sentence should carry.
- `Console.write` on the BEAM: a string grown at the front is a two-part `{gs, …}` term inside Geng; that it is flattened to one binary before `io:put_chars` (D610, "the one binary, which is what leaves Geng") was not traced to the extern call. O(n) either way.
- `Time.getZoneName` and `Time.here` on the BEAM (`geng_core_time.erl`) and `Time.every`/`cancel` on the BEAM were not read; the sentences name only what was read.
- Class methods: D121 makes exposing a class expose all its methods, so `add`, `sub`, `mul`, `pow`, `idiv`, `fdiv`, `eq` and `append` (the operators' methods) and `fromInt` and `fromFloat` (which `Basics`' doc says are not exposed) are exposed names with no sentence of their own here; the operators' sentences cover the first eight, and `fromInt`/`fromFloat` are O(1). The method entries given (`negate`, `divFloor`, `remainderBy`, `modBy`, `isNaN`, `isInfinite`, `compare`, `Bitwise.*`, `inbound`, `outbound`, `migrate`) have no doc comment of their own: they belong in the class's doc comment.
- Types and constructors (`Int`, `Order(..)`, `Bool(..)`, `Never`, `Dict`, `Set`, `Task`, `Process.Id`, `Source`, `Generator`, `Seed`, `Posix`, `Timer`, `Zone`, `Extern.Handle`, ...) are given no sentence.
