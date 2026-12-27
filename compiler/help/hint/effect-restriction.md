# The effect restriction

A definition without arguments whose right side may write in place, or log,
has one type, so that what it does happens once.

```
import Array.Builder as Builder exposing (Builder)

step : (taken b : Builder Int) -> { n : Int, s : String, items : Builder Int }
step b =
    let
        next =
            { items = Builder.pushLast 1 b, none = Nothing }
    in
    { n = Maybe.withDefault 0 next.none
    , s = Maybe.withDefault "" next.none
    , items = next.items
    }
```

On its own, `next`'s type would be polymorphic: `{ items : Builder Int, none
: Maybe a }`, for any `a`, since `Nothing` is a `Maybe` of anything. Each
use could then choose its own `a`, here `Int` and then `String`. But the right
side pushes onto `b`, which the function was handed, and a polymorphic value
can be built once for each type it is used at: natively it is, since a
`Maybe Int` and a `Maybe String` are laid out differently. The push would
then happen twice. So `next` has one type, and its first use fixes it.

Define the part that writes on its own. A value that does not write or log
is still polymorphic, used at as many types as you like:

```geng
import Array.Builder as Builder exposing (Builder)

step : (taken b : Builder Int) -> { n : Int, s : String, items : Builder Int }
step b =
    let
        items =
            Builder.pushLast 1 b

        none =
            Nothing
    in
    { n = Maybe.withDefault 0 none
    , s = Maybe.withDefault "" none
    , items = items
    }
```

## What counts

The right side may write in place when it hands a value from outside it to
an argument a function marks `taken`, such as `Builder.pushLast`'s builder,
directly or through a function it calls. It may log when it uses
`Debug.log`; `Debug.todo` stops the program, so it cannot happen twice, and
does not count. And it may do either when it calls a function it was handed,
whose body the compiler cannot see from here.

A right side that only computes is not held: a `Task` built by `Task.map`, a
parser built by `chompWhile`, a record of a call's result and a `Nothing`,
and a partial application, which runs nothing until it is called.
Building it twice gives the same value twice. Nor is a write of a value the
right side makes itself from constants, such as `Builder.empty 4`. The
compiler cannot see that a call given a name from outside, `Builder.empty n`,
answers a new value, so a write of that answer is held.

## An annotation

An annotation cannot make such a definition polymorphic:

```
next : { items : Builder Int, none : Maybe a }
next =
    { items = Builder.pushLast 1 b, none = Nothing }
```

The compiler reports the annotation as too general. Write the type itself,
`Maybe String` here, or split the definition as above.

## Exposed from a module

A top-level value that writes or logs, which the module exposes and whose
type the module leaves undecided, is refused: another module would read it
as a value each of its uses could choose a type for. Give it an annotation
with the type itself, or make it a function, which runs each time it is
called.

## Where it comes from

ML's value restriction refuses to make any computed definition polymorphic.
Geng draws the line at what can change an answer instead, so that tasks and
parsers built by calls stay polymorphic.
