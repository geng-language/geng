## Module: String
### header
Each function below states its cost per call, n being the length of the string. On JavaScript a `String` is V8's: an offset is a UTF-16 unit, a slice is O(1), an append makes a rope that V8 flattens, O(n) once, the first time it is sliced or read by offset, and counting code points is a scan for surrogate pairs that V8 answers at once on a string whose characters are all below U+0100. Natively a `String` is UTF-8 bytes with no cached length or index: a slice is an O(1) view, counting code points reads every byte, a search is a naive loop (O(n·m) at worst, m being the length of what is searched for), and an append writes in place into the room beside the latest string grown from a buffer. On the BEAM a `String` is a UTF-8 binary, or two parts with the front reversed once it has been grown at its front: slicing a binary is O(1), slicing a two-part string copies what it cuts, counting code points reads every byte, and an append extends the latest binary in place. So the functions that take a code-point index (`slice` and its family, `firstIndexOfFrom`) count the string at every call, and [`popFirst`](#popFirst) and [`popLast`](#popLast) are the O(1) way along a string on every target.
### String.String
Comparing two strings with `==` costs O(1) when their lengths (in UTF-16 units on JavaScript, in bytes elsewhere) differ and up to O(n) when they are the same, and `compare`, which `Dict`, `Set` and `Array.sort` call at every step, costs their common prefix natively and on the BEAM, and on JavaScript up to both strings' whole length whenever they differ and either has a character above U+00FF.
### String.isEmpty
It costs O(1).
### String.count
It costs O(n) on every target, except that JavaScript answers at once for a string whose characters are all below U+0100.
### String.reverse
It costs O(n), turning the string into an array of characters and back.
### String.repeat
It costs O(r) in the length r of the result, which it builds by doubling the piece, so n copies take O(log n) appends.
### String.replace
It costs O(n) in the length of the string plus the length of the result, a [`split`](#split) followed by a [`join`](#join) (natively O(n·m) at worst, m being the length of the string replaced).
### String.prepend
It costs O(1) on JavaScript, which makes a rope; natively and on the BEAM it writes one string into the room beside the other when that one is the latest string grown from its buffer, costing the string it writes, and otherwise copies both, so `acc ++ piece` and `piece ++ acc` in a loop are linear but appending twice onto one version copies it the second time.
### String.append
It costs what [`prepend`](#prepend) costs, being `prepend` with its arguments reversed.
### String.split
It costs O(n) in the length of the string: the host's `split` on JavaScript, `binary:split` on the BEAM, and natively a naive search, O(n·m) at worst, m being the length of the separator.
### String.join
It costs O(n) in the length of the result, appending each piece onto the one before in place (a rope on JavaScript).
### String.words
It costs O(n), one whitespace lookup a character.
### String.lines
It costs O(n), a few passes over the string.
### String.slice
It costs O(n) at every call: it counts the string and, on any text that is not ASCII, walks from the start to the index (on JavaScript it counts a string whose characters are all below U+0100 at once, and walks only on text with a character above U+FFFF); to walk along a string, use [`popFirst`](#popFirst), which costs O(1).
### String.takeFirst
It is [`slice`](#slice) and costs the same, the whole string's length at every call however few characters it takes; to take characters one at a time, use [`popFirst`](#popFirst), which costs O(1).
### String.takeLast
It is [`slice`](#slice) and costs the same, the whole string's length at every call however few characters it takes; to take characters one at a time from the end, use [`popLast`](#popLast), which costs O(1).
### String.dropFirst
It is [`slice`](#slice) and costs the same, the whole string's length at every call, so `dropFirst 1` in a loop is quadratic; use [`popFirst`](#popFirst), which costs O(1).
### String.dropLast
It is [`slice`](#slice) and costs the same, the whole string's length at every call, so `dropLast 1` in a loop is quadratic; use [`popLast`](#popLast), which costs O(1).
### String.contains
It costs O(n), one search from the start (natively a naive loop, O(n·m) at worst, m being the length of the first string).
### String.startsWith
It costs O(m) in the length m of the first string, which it compares with the slice of the second that has the same width.
### String.endsWith
It costs O(m) in the length m of the first string, which it compares with the slice of the second that has the same width.
### String.firstIndexOf
It costs O(n) at worst: a search up to the first match (natively O(n·m) at worst, m being the length of the first string), then a count of the code points before the match, which on JavaScript may run to the end of any text with a character above U+00FF.
### String.firstIndexOfFrom
It costs O(n) at every call wherever the search starts, because it counts the string, walks to the start on text that is not ASCII (on JavaScript, text with a character above U+FFFF) and counts code points from the beginning up to the match; on JavaScript a string whose characters are all below U+0100 costs only the search. To find every match, use [`indices`](#indices), which takes one pass.
### String.lastIndexOf
It costs O(n): a search back from the end natively and on JavaScript, a search forward from the start that keeps the last match on the BEAM, then a count of the code points before the match.
### String.indices
It costs O(n) however many matches it finds, one search and one count of code points from each match to the next (natively the search is O(n·m) at worst, m being the length of the first string).
### String.toInt
It costs O(n).
### String.fromInt
It costs O(1), since the result is at most eleven characters.
### String.fromInt64
It costs O(1): at most twenty digits by repeated division, each division a `BigInt` division on JavaScript.
### String.fromUInt32
It costs O(1), at most ten digits by repeated division.
### String.fromUInt64
It costs O(1): at most twenty digits by repeated division, each division a `BigInt` division on JavaScript.
### String.toFloat
It costs O(n): it checks the string, then hands it to the host's decimal reader (natively `strtod`, on a copy of the string).
### String.fromFloat
It costs O(1); the shortest digits come from the host on JavaScript and from Ryu, written in Geng, elsewhere.
### String.fromFloat32
It costs O(1), with the shortest digits from Ryu, written in Geng, on every target.
### String.fromChar
It costs O(1).
### String.pushFirst
It costs O(1) on JavaScript; natively and on the BEAM it writes in place onto a string that is the latest grown at its front and otherwise copies the string once, so pushing in a loop is linear but pushing twice onto one version copies it.
### String.pushLast
It costs O(1) on JavaScript; natively and on the BEAM it writes in place onto a string that is the latest grown at its end and otherwise copies the string once, so pushing in a loop is linear but pushing twice onto one version copies it.
### String.popFirst
It costs O(1), except that the first pop off a string built by appends flattens it once, O(n), on JavaScript (a rope) and on the BEAM (a string grown at its front), so walking along a string by `popFirst` costs O(n) in all on every target.
### String.popLast
It costs O(1), except that the first pop off a string built by appends flattens it once, O(n), on JavaScript (a rope) and on the BEAM (a string grown at its front), so walking back along a string by `popLast` costs O(n) in all on every target.
### String.toArray
It costs O(n).
### String.fromArray
It costs O(n) in the length of the array.
### String.toUpper
It costs O(n), one table lookup a character.
### String.toLower
It costs O(n), one table lookup a character.
### String.pad
It costs O(n) in the length of the string plus the padding, and counts the string first (at once on JavaScript for a string whose characters are all below U+0100).
### String.padLeft
It costs O(n) in the length of the string plus the padding, and counts the string first (at once on JavaScript for a string whose characters are all below U+0100).
### String.padRight
It costs O(n) in the length of the string plus the padding, and counts the string first (at once on JavaScript for a string whose characters are all below U+0100).
### String.trim
It costs O(w) in the w characters of whitespace it removes, one [`popFirst`](#popFirst) or [`popLast`](#popLast) each, plus the one-time flattening those cost on a string built by appends.
### String.trimLeft
It costs O(w) in the w characters of whitespace it removes, one [`popFirst`](#popFirst) each, plus the one-time flattening that costs on a string built by appends.
### String.trimRight
It costs O(w) in the w characters of whitespace it removes, one [`popLast`](#popLast) each, plus the one-time flattening that costs on a string built by appends.
### String.map
It costs O(n), one call of the function a character.
### String.keepIf
It costs O(n), one call of the test a character.
### String.foldl
It costs O(n), one call of the function a character.
### String.foldr
It costs O(n), one call of the function a character; on the BEAM it first makes a list of every character.
### String.any
It costs O(k), k being the number of characters up to the first that passes the test, so O(n) when none does.
### String.all
It costs O(k), k being the number of characters up to the first that fails the test, so O(n) when every one passes.
### String.graphemes
It costs O(n), one segmentation step a code point.
### String.graphemeLength
It costs O(n), one segmentation step a code point.
### String.foldlGraphemes
It costs O(n), one segmentation step a code point and one call of the function a cluster.

## Module: Char
### header
A `Char` is its code point on every target: a number on JavaScript, a 32-bit integer natively and an integer on the BEAM. Nothing in this module reads memory beyond its argument, and every function costs O(1) per call. The predicates test ASCII ranges only. The Unicode properties are used by `String.trim`, `String.toUpper`, `String.toLower` and `inspect`, which read `core`'s tables with one fixed-size binary search a character.
### Char.isUpper
It costs O(1).
### Char.isLower
It costs O(1).
### Char.isAlpha
It costs O(1).
### Char.isAlphaNum
It costs O(1).
### Char.isDigit
It costs O(1).
### Char.isOctDigit
It costs O(1).
### Char.isHexDigit
It costs O(1).
### Char.toCode
It costs O(1), being the identity on every target.
### Char.fromCode
It costs O(1).
### Char.replacementChar
It costs O(1).

## Module: Unicode
### header
This module exposes one value, the version of the Unicode Character Database that `core`'s tables were generated from. The tables are compiled into `core`, are the same on every target, and are read with a binary search of fixed size, so each function that uses them costs a constant a character. Those functions are `String.toUpper`, `toLower`, `trim`, `words` and the grapheme functions, and `inspect`'s escaping. Costs are per call.
### Unicode.version
It costs O(1).

## Module: String.Parser
### header
A parser reads an `Array Char` that [`run`](#run) makes of the whole source once, in O(n). Reading a character is then an `Array.get`, O(1) on every target (on the BEAM the array is a tuple), and an offset is a code-point index. A combinator costs O(1) beyond the parsers it runs, a chomper costs the characters it reads, and a parser that answers a string copies the characters it cut. The sentences below give each function's cost per run of the parser it builds, not counting the parsers and functions it is given.
### String.Parser.run
It costs O(n) in the length of the source, which it turns into an `Array Char` before parsing, plus what the parser costs, plus the dead ends it collects on a failure.
### String.Parser.int
It costs O(k) in the k digits it reads, which it chomps, copies into a string and converts.
### String.Parser.keyword
It costs O(m) in the length m of the keyword, which it compares character by character with the source, plus one Unicode table lookup for the character after it.
### String.Parser.variable
It costs O(k) in the k characters of the name, one call of `start` or `inner` each, and copies the name into a new string.
### String.Parser.end
It costs O(1).
### String.Parser.succeed
It costs O(1).
### String.Parser.keep
It costs O(1) beyond the two parsers it runs.
### String.Parser.skip
It costs O(1) beyond the two parsers it runs.
### String.Parser.lazy
It costs O(1) beyond the parser, and calls the function to build that parser each time it runs.
### String.Parser.andThen
It costs O(1) beyond the parser and the function, which builds the next parser each time it runs.
### String.Parser.problem
It costs O(1).
### String.Parser.oneOf
It costs the alternatives it tries, in order, until one succeeds or one fails after chomping; on the BEAM each step to the next alternative copies the rest of an array shorter than 64.
### String.Parser.map
It costs O(1) beyond the parser and one call of the function.
### String.Parser.backtrackable
It costs O(1) beyond the parser.
### String.Parser.commit
It costs O(1).
### String.Parser.token
It costs O(m) in the length m of the token, which it compares character by character with the source.
### String.Parser.sequence
It costs O(1) per item and separator beyond the parsers it runs, collecting the items in an `Array.Builder`, so a sequence of k items is linear in k.
### String.Parser.loop
It costs O(1) a step beyond the parser the function builds for that step, so a loop costs the sum of its steps.
### String.Parser.many
It costs O(1) per item beyond the item parser, and collects the items in an `Array.Builder`, so n items take time linear in n.
### String.Parser.spaces
It costs O(k) in the k characters it chomps.
### String.Parser.lineComment
It costs O(k) in the k characters of the comment, the token and then the rest of the line.
### String.Parser.multiComment
It costs O(k·m) at worst, k being the comment's length and m the closing token's, because it tries the closing token at each character and stops at the first difference; a `Nestable` comment also goes one call deeper for each character it meets that starts the opening or the closing token.
### String.Parser.getChompedString
It costs O(k) beyond its parser, k being the number of characters that parser chomped, which it copies into a new string.
### String.Parser.chompIf
It costs O(1) and one call of the test.
### String.Parser.chompChar
It costs O(1).
### String.Parser.chompWhile
It costs O(k) in the k characters it chomps, one call of the test each and one more for the character that stops it.
### String.Parser.chompUntil
It costs O(k·m) at worst, k being the number of characters it passes and m the length of the string it looks for, because it tries that string at each character and stops at the first difference.
### String.Parser.chompUntilEndOr
It costs O(k·m) at worst, k being the number of characters it passes and m the length of the string it looks for, because it tries that string at each character and stops at the first difference.
### String.Parser.mapChompedString
It costs O(k) beyond its parser and one call of the function, k being the number of characters that parser chomped, which it copies into a new string.
### String.Parser.deadEndsToString
It costs O(n + d²) in the length n of the source and the number d of dead ends: it splits the source into lines and groups the dead ends by position, scanning the rest of them for each group.
### String.Parser.getPosition
It costs O(1).
### String.Parser.getRow
It costs O(1).
### String.Parser.getCol
It costs O(1).
### String.Parser.getOffset
It costs O(1).
### String.Parser.getSource
It costs O(1); passing what it answers to `String.slice` costs the length of the whole source at every call, where [`getChompedString`](#getChompedString) costs only what it cuts.

## Module: String.Parser.Advanced
### header
A parser reads an `Array Char` that [`run`](#run) makes of the whole source once, in O(n). Reading a character is then an `Array.get`, O(1) on every target (on the BEAM the array is a tuple), and an offset is a code-point index. A combinator costs O(1) beyond the parsers it runs, a chomper costs the characters it reads, and a parser that answers a string copies the characters it cut. The payload is carried in the parser's state and costs nothing until it is read or changed. The sentences below give each function's cost per run of the parser it builds, not counting the parsers and functions it is given.
### String.Parser.Advanced.run
It costs O(n) in the length of the source, which it turns into an `Array Char` before parsing, plus what the parser costs, plus the dead ends it collects on a failure.
### String.Parser.Advanced.getPayload
It costs O(1).
### String.Parser.Advanced.setPayload
It costs O(1) beyond the parser.
### String.Parser.Advanced.updatePayload
It costs O(1) beyond the parser and one call of the function.
### String.Parser.Advanced.scopedUpdatePayload
It costs O(1) beyond the parser and one call of each of its three functions, plus one more call of `update` when the parser succeeds.
### String.Parser.Advanced.int
It costs O(k) in the k digits it reads, which it chomps, copies into a string and converts.
### String.Parser.Advanced.token
It costs O(m) in the length m of the token, which it compares character by character with the source.
### String.Parser.Advanced.keyword
It costs O(m) in the length m of the keyword, which it compares character by character with the source, plus one Unicode table lookup for the character after it.
### String.Parser.Advanced.variable
It costs O(k) in the k characters of the name, one call of `start` or `inner` each, and copies the name into a new string.
### String.Parser.Advanced.end
It costs O(1).
### String.Parser.Advanced.succeed
It costs O(1).
### String.Parser.Advanced.keep
It costs O(1) beyond the two parsers it runs.
### String.Parser.Advanced.skip
It costs O(1) beyond the two parsers it runs.
### String.Parser.Advanced.lazy
It costs O(1) beyond the parser, and calls the function to build that parser each time it runs.
### String.Parser.Advanced.andThen
It costs O(1) beyond the parser and the function, which builds the next parser each time it runs.
### String.Parser.Advanced.problem
It costs O(1).
### String.Parser.Advanced.oneOf
It costs the alternatives it tries, in order, until one succeeds or one fails after chomping; on the BEAM each step to the next alternative copies the rest of an array shorter than 64.
### String.Parser.Advanced.map
It costs O(1) beyond the parser and one call of the function.
### String.Parser.Advanced.mapError
It costs O(1) beyond the parser when that parser succeeds, and when it fails, one call of the function for each dead end it collected.
### String.Parser.Advanced.backtrackable
It costs O(1) beyond the parser.
### String.Parser.Advanced.commit
It costs O(1).
### String.Parser.Advanced.sequence
It costs O(1) per item and separator beyond the parsers it runs, collecting the items in an `Array.Builder`, so a sequence of k items is linear in k.
### String.Parser.Advanced.loop
It costs O(1) a step beyond the parser the function builds for that step, so a loop costs the sum of its steps.
### String.Parser.Advanced.many
It costs O(1) per item beyond the item parser, and collects the items in an `Array.Builder`, so n items take time linear in n.
### String.Parser.Advanced.spaces
It costs O(k) in the k characters it chomps.
### String.Parser.Advanced.lineComment
It costs O(k) in the k characters of the comment, the token and then the rest of the line.
### String.Parser.Advanced.multiComment
It costs O(k·m) at worst, k being the comment's length and m the closing token's, because it tries the closing token at each character and stops at the first difference; a `Nestable` comment also goes one call deeper for each character it meets that starts the opening or the closing token.
### String.Parser.Advanced.getChompedString
It costs O(k) beyond its parser, k being the number of characters that parser chomped, which it copies into a new string.
### String.Parser.Advanced.chompIf
It costs O(1) and one call of the test.
### String.Parser.Advanced.chompChar
It costs O(1).
### String.Parser.Advanced.chompWhile
It costs O(k) in the k characters it chomps, one call of the test each and one more for the character that stops it.
### String.Parser.Advanced.chompUntil
It costs O(k·m) at worst, k being the number of characters it passes and m the length of the string it looks for, because it tries that string at each character and stops at the first difference.
### String.Parser.Advanced.chompUntilEndOr
It costs O(k·m) at worst, k being the number of characters it passes and m the length of the string it looks for, because it tries that string at each character and stops at the first difference.
### String.Parser.Advanced.mapChompedString
It costs O(k) beyond its parser and one call of the function, k being the number of characters that parser chomped, which it copies into a new string.
### String.Parser.Advanced.getPosition
It costs O(1).
### String.Parser.Advanced.getRow
It costs O(1).
### String.Parser.Advanced.getCol
It costs O(1).
### String.Parser.Advanced.getOffset
It costs O(1).
### String.Parser.Advanced.getSource
It costs O(1); passing what it answers to `String.slice` costs the length of the whole source at every call, where [`getChompedString`](#getChompedString) costs only what it cuts.
### String.Parser.Advanced.renderDeadEnds
It costs O(n + d²) in the length n of the source and the number d of dead ends: it splits the source into lines and groups the dead ends by position, scanning the rest of them for each group.

## Module: Json.Encode
### header
A `Value` is a tree. An array is an `Array`, and an object is an `Array` of its members in their order, not a `Dict`. Building a value costs its elements, and [`object`](#object) and [`dict`](#dict) also look for a repeated key. [`encode`](#encode) writes the text in one pass, appending each piece onto one string that grows as it goes: natively and on the BEAM the append writes in place, and on JavaScript it makes a rope. Costs are per call, not counting the functions given.
### Json.Encode.encode
It costs O(n) in the length of the text it writes, indentation included.
### Json.Encode.string
It costs O(1).
### Json.Encode.int
It costs O(1).
### Json.Encode.float
It costs O(1).
### Json.Encode.bool
It costs O(1).
### Json.Encode.null
It costs O(1).
### Json.Encode.array
It costs O(k) in the array's k elements, one call of the function each.
### Json.Encode.set
It costs O(k) in the set's k elements, which it turns into an array and then maps.
### Json.Encode.object
It costs O(k log k) for k members past eight, which it puts in a `Dict` to find a repeated key, and at most 28 key comparisons for eight members or fewer.
### Json.Encode.dict
It costs O(k log k) in the dictionary's k entries: one pass to make the members and, past eight entries, a `Dict` to find any key that `toKey` repeats.

## Module: Json.Decode
### header
A `Decoder` is a function over a `Value` tree, and [`decodeString`](#decodeString) parses the whole text into that tree before it decodes. On JavaScript the parse is `JSON.parse` and a walk over its answer. Elsewhere it is one pass of `core`'s parser, which does not recurse once per level of nesting. An object's members are an `Array` in source order, not a `Dict`, so [`field`](#field) finds a name by a linear scan. Costs are per run of the decoder, not counting the decoders and functions it is given.
### Json.Decode.string
It costs O(1).
### Json.Decode.bool
It costs O(1).
### Json.Decode.int
It costs O(1).
### Json.Decode.float
It costs O(1).
### Json.Decode.nullable
It costs O(1) beyond `decoder`, which it runs unless the value is null.
### Json.Decode.array
It costs O(k) in the array's k elements, beyond the decoder run on each, and collects the results in a builder sized in advance.
### Json.Decode.dict
It costs O(k log k) in the object's k members, beyond the decoder run on each value, which it puts in a `Dict`.
### Json.Decode.keyValuePairs
It costs O(k) in the object's k members, beyond the decoder run on each value.
### Json.Decode.oneOrMore
It costs what [`array`](#array) costs, plus O(1) on JavaScript and natively, where the rest of the array is a view, and O(k) on the BEAM, where it is copied.
### Json.Decode.field
It costs O(k) in the object's k members, comparing the name with each key until it finds it, so a decoder that reads many fields of a wide object costs their product; to read most of an object's fields, decode it once with [`dict`](#dict) or [`keyValuePairs`](#keyValuePairs) and look the members up in that.
### Json.Decode.at
It costs one [`field`](#field) a name, each O(k) in the members of the object at that level.
### Json.Decode.index
It costs O(1) beyond the decoder (on the BEAM, O(log₃₂ k) for an array held as a tree).
### Json.Decode.maybe
It costs O(1) beyond `decoder`.
### Json.Decode.oneOf
It costs the decoders it tries, in order, until one succeeds, and it keeps each failure's error.
### Json.Decode.decodeString
It costs O(n) in the length of the text to parse it into a `Value` and then what the decoder costs; outside JavaScript the parse also spends O(k log k) on an object of k members, past eight, whose keys share a bit of its 32-bit filter and so must be checked for a repeat.
### Json.Decode.decodeValue
It costs what the decoder costs.
### Json.Decode.errorToString
It costs O(n) in the length n of the message it writes, which is mostly the failing value encoded with an indent of 4, and for a `OneOf` each alternative's message.
### Json.Decode.map
It costs O(1) beyond the decoder and one call of the function.
### Json.Decode.map2
It costs O(1) beyond the decoders it runs and one call of the function.
### Json.Decode.map3
It costs O(1) beyond the decoders it runs and one call of the function.
### Json.Decode.map4
It costs O(1) beyond the decoders it runs and one call of the function.
### Json.Decode.map5
It costs O(1) beyond the decoders it runs and one call of the function.
### Json.Decode.map6
It costs O(1) beyond the decoders it runs and one call of the function.
### Json.Decode.map7
It costs O(1) beyond the decoders it runs and one call of the function.
### Json.Decode.map8
It costs O(1) beyond the decoders it runs and one call of the function.
### Json.Decode.lazy
It costs O(1) beyond the decoder, and calls the function to build that decoder each time it runs.
### Json.Decode.value
It costs O(1).
### Json.Decode.null
It costs O(1).
### Json.Decode.succeed
It costs O(1).
### Json.Decode.fail
It costs O(1).
### Json.Decode.andThen
It costs O(1) beyond the decoder and the function, which builds the next decoder each time it runs.
### Json.Decode.andMap
It costs O(1) beyond the two decoders it runs.

## Module: Inspect
### header
`inspect` builds its text with `++` and `String.join`, so it costs what `String`'s appends cost. On JavaScript an append is O(1) and makes a rope; natively and on the BEAM it writes in place into the room beside the latest string grown from a buffer. A derived instance renders each constructor's arguments and then asks [`arg`](#arg) whether each one needs parentheses, which walks the argument's rendering by `String.popFirst` up to its first space outside brackets and quotes. Costs are per call, n being the length of what is written.
### Inspect.Inspect
For `core`'s instances `inspect` costs O(n) in the length n of the rendering it writes, a `String`'s escaping each character, and a derived instance also walks each constructor argument's rendering up to its first space outside brackets and quotes ([`arg`](#arg)), so a value that nests constructors inside arrays or records d deep costs O(n·d).
### Inspect.ctor
It costs O(n) in the length of what it writes.
### Inspect.record
It costs O(n) in the length of what it writes.
### Inspect.arg
It costs O(k), k being the characters of the rendering before its first space outside brackets and quotes, so the whole rendering when there is none (a record, an array, a string), plus O(n) to wrap it in parentheses when there is.
### Inspect.none
It costs O(1).

## Doubts

- **V8 flattening a rope (JavaScript).** That `String.prototype.slice` and `codePointAt` on a concatenation flatten it, O(n) once, comes from what I know of V8 (`String::Flatten` in `SubString` and in char access). Nothing in this repository shows it. The JavaScript halves of `popFirst`, `popLast`, `trim*` and the String header's "flattens, O(n) once" sentence rest on it.
- **V8's instant answer on one-byte strings.** `_Str_length` and `_Str_offsetToIndex` lean on `m1b-str.md` §T15.2's measurement that V8 answers `/[\uD800-\uDBFF][\uDC00-\uDFFF]/g` without reading a one-byte string. `count`, `slice`, `firstIndexOfFrom` and `pad*` say "at once below U+0100" because of it. `String.String`'s `compare` sentence assumes `_Str_cmp`'s `_Str_surrogate` test (`Prim.hs`:440-447) behaves the same way, which nobody has measured.
- **`_Str_offsetToIndex` on two-byte text (JavaScript).** I read `_Str_pairsBefore` to scan from 0 until the first pair past the offset, or to the end of the string when no such pair exists. That makes `firstIndexOf`'s count on Greek or CJK text O(n) even for a match at offset 0. This is read, not measured on its own; §CO4's `firstIndexOf-loop` mixes it with the slice.
- **`Inspect.arg` on the BEAM and on JavaScript.** On a string grown at its front, the BEAM's first `popFirst` slices across the split and copies the whole rendering (`str_slice`'s straddling case, `geng_prim.erl`:912-927). On JavaScript the first `popFirst` flattens a rope. So each level of a derived `inspect` may cost the length of the rendering under it, which would make a value nested d deep O(n·d) on those two targets even with no arrays or records in between. That fits §CO10's `inspect-nested` stepping ×10 on the BEAM from 256,000, which is registered and was not looked into, but I have not traced it. Node measured linear up to depth 2,560. The `Inspect.Inspect` and `Inspect.arg` sentences describe what the code does; on these two targets they may understate the cost.
- **Erlang's binary `=:=` and in-place append.** The claims that `=:=` on two binaries compares their sizes first, and that OTP extends the latest binary in place, come from the VM and from `geng_prim.erl`'s comments (803-830, 867-876). I did not check them further.
- **Host search algorithms.** JavaScript's `indexOf` and `lastIndexOf`, and the BEAM's `binary:match` and `binary:split`, are taken as O(n). I did not check their worst cases. Only native's naive O(n·m) loop is stated.
- **Unicode lookups as O(1).** `Unicode.Lookup`'s header says "one binary search" over fixed tables. I treat that as a constant a character and did not read each table's size.
- **`multiComment` with `Nestable`.** That it nests a call through `andThen` for each relevant character is read from `nestableHelp` (`Advanced.geng`:1315-1328), not measured. Its O(k·m) rests on the alternatives each trying a token of length m.
- **Existing cost text.** `String.Parser.loop` and `many` already state a cost in their doc comments (§CO5), so the sentences given here should replace that text or be merged with it rather than added beside it. `loop`'s paragraph on growing an array is still right.
- **`getOffset` documentation (not a cost).** `String.Parser.getOffset`'s doc says the offset counts UTF-16 units, but it is a code-point index (§CO3). The examples in `getChompedString`, `mapChompedString` and `getSource` build it from `getOffset` and `String.slice`, which costs the whole source at every call natively and on the BEAM. The `getSource` sentence says so. The examples themselves may want fixing when the sentences land.
- **Types left out.** The exposed types with no values (`Parser`, `DeadEnd`, `Problem`, `Step`, `Trailing`, `Nestable`, `Token`, `Output`, `Extract`, `Expected`, `Decoder`, `Value`, `Error`, `Proxy`, `Char`) have no section. `String.String` has one because `==` and `compare` on strings cost something worth saying. The `Inspect` class is covered under `Inspect.Inspect`.
