# Arithmetic that overflows: `geng report overflow`

`Int` is 32 bits, and a result past 2,147,483,647 wraps round to a negative
number. `geng report overflow` lists the arithmetic in your program that does
that with values of ordinary size.

```
geng report overflow Main
```

It goes through your own code, as `geng report proofs` does: the application,
and each package your `geng.toml` takes from a path inside the same
repository. It builds nothing, and it never fails a build.

## What it lists

```geng
type alias Pane =
    { id : Int, tab : Int }


sorted : Array Pane -> Array Pane
sorted panes =
    Array.sortBy (\p -> p.tab * 1000000 + p.id) panes
```

```
geng report overflow: demo

  1 result does not fit with every value between -32768 and 32768

Main
  sorted:9     the product p.tab * 1000000 overflows Int when p.tab = 2148
```

Each line is a `+`, `-`, `*` or negation, with values that overflow it. Every
value in it, a call's answer too, was held between -32768 and 32768, together
with what the compiler knows there: a refinement, a test the code is under, a
`clamp`.

That limit is what makes the list short enough to read. Without it nearly
every sum could be listed, since `i + 1` overflows when `i` is the largest
`Int`.

## What to do with a line

- **Do not pack two numbers into one to sort by.** An `Array` compares item
  by item: `Array.sortBy (\p -> [ p.tab, p.id ]) panes` puts the
  panes in the same order, and nothing can overflow.
- **Say the range where the value comes from.** When a setting is never more
  than 1024, `(mb : Int where 0 <= mb && mb <= 1024)` says so, the compiler
  holds every caller to it, and the line goes away.
- **Use `Int64`** when the number really is that large, such as a count of
  bytes or of microseconds.
- **Leave it**, when you know the value stays small. A line is a question, not
  an error.

## What it does not say

An empty list does not mean that nothing overflows. These are not listed:

- a sum that overflows only from values past 32768, such as a counter that
  has run for months;
- a product of two values when the compiler cannot decide it;
- arithmetic in a generic function, `Num a => a -> a`, which has no one type
  to overflow. A function in a `let` without an annotation is often generic;
  write `Int -> Int` above it to have it looked at;
- `UInt8`, `Int8`, `UInt16`, `Int16`, `UInt32` and `UInt64`, whose arithmetic
  often passes the end of the type on purpose. `BigInt` never overflows.

To have the compiler prove that a sum fits, give the result a refinement:
`-> (r : Int where 0 <= r)`. The build then refuses a sum that may wrap. See
`geng help refinements`.

`--json FILE` writes the list as JSON too.
