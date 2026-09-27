# Two unannotated local functions that call each other fix the enclosing function's type variable

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-26-mutual-let-generalization`
**Filed:** 2026-09-26 as
[compiler#389](https://github.com/gren-lang/compiler/issues/389). The same
defect is open in Elm as
[elm/compiler#1766](https://github.com/elm/compiler/issues/1766).

`pick` is annotated `a -> a -> Int -> a`, and its body is two local functions
that call each other and return `x` or `y`. The compiler then refuses
`pick "x" "y" 3` in another definition, saying `pick` needs its first argument
to be `a`: the pair has fixed `a` where `pick`'s annotation says any type.

| `pick`'s body | `pick "x" "y" 3` |
|---|---|
| two local functions calling each other, neither annotated | **rejected**: "`pick` needs the 1st argument to be: `a`" |
| the same, with `first : Int -> a` | compiles, prints `y` |
| one local function calling itself | compiles, prints `y` |
| the pair moved to the top level, `x` and `y` passed along | compiles, prints `y` |

## Reproduction

```gren
pick : a -> a -> Int -> a
pick x y n =
    let
        first k =
            if k <= 0 then
                x

            else
                second (k - 1)

        second k =
            if k <= 0 then
                y

            else
                first (k - 1)
    in
    first n
```

called as `pick "x" "y" 3`:

```
-- TYPE MISMATCH --------------------------------------------------- src/Main.gren

The 1st argument to `pick` is not what I expect:

32|             (Stream.writeLineAsBytes (pick "x" "y" 3) env.stdout
                                               ^^^
This argument is a string of type:

    String

But `pick` needs the 1st argument to be:

    a
```

Elm#1766 has a mutually recursive pair in a `let` and the same workaround,
annotating one of them.
