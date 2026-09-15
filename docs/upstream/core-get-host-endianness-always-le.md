# `Bytes.getHostEndianness` answers `LE` on every host

**Repository:** `gren-lang/core`
**Found against:** `gren-lang/core` 7.4.2, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports,
`2026-09-15-host-endianness`; `./run.sh` prints the table below.
**Filed:** not yet filed.

## Summary

The kernel decides the host's byte order like this
(`src/Gren/Kernel/Bytes.js`):

```js
new Uint8Array(new Uint32Array([1]))[0] === 1 ? le : be
```

The test means to write the 32-bit integer 1 and look at its first byte in
memory. It does not look at memory. Constructing a `Uint8Array` from another
typed array copies its **elements**, converting each value to the new element
type (ECMAScript, `InitializeTypedArrayFromTypedArray`, when the two element
types differ). The one element is 1, and 1 as a byte is 1, so the comparison is
true on a big-endian host as well, and `getHostEndianness` answers `LE` there.

## Reproduction

| expression | on this host |
|---|---|
| `new Uint8Array(new Uint32Array([0x11223344]))` | `[68]` |
| `new Uint8Array(new Uint32Array([0x11223344]).buffer)` | `[68,51,34,17]` |
| `new Uint8Array(new Uint32Array([1]))[0]` | `1` |
| `new Uint8Array(new Uint32Array([1]).buffer)[0]` | `1` |

The first row is one element, `0x44`, the value's low eight bits, and not four
bytes: the copy read no byte order. The second row is a view of the same memory,
and reads the host's order: `44 33 22 11` here, and `11 22 33 44` on a
big-endian machine. On a little-endian host the last two rows agree, which is
why this has gone unnoticed; on a big-endian one the third is still `1` and the
fourth is `0`.

No big-endian host was available to run it on; the claim about one rests on the
specification's copy, which the first row shows is by element.

## The fix

```js
new Uint8Array(new Uint32Array([1]).buffer)[0] === 1 ? le : be
```

`elm/bytes` has the same line.
