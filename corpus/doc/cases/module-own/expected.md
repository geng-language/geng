exit 0
## Shapes  (github.com/geng-language/doc-shapes 1.0.0)

Builds for every target.

Every way an instance comes to be, and a class.

```geng
class Area a where
    area : a -> Float
    perUnit : a -> Int
    perimeter : a -> Float
```

Things with an area.

- method area: How much room it covers, in square units.
- method perUnit: How many of it fit in a unit square,
rounded down.
- instance: Area Circle (Pi times the radius squared.)

```geng
type Circle
```

A circle, by its radius.

- instance: Eq Circle (Circles are equal when their radii are.)
- instance: Area Circle (Pi times the radius squared.)

```geng
circle : Float -> Circle
```

A circle of this radius.

```geng
type Shape
    = Square Float
    | Round Float
```

A square or a circle, by their sizes.

- implicit instances: Eq Shape, Ord Shape, Inspect Shape

```geng
type Id
```

A number that names a shape.

Ordering: smaller numbers are less.

- derived: Eq Id
- derived: Ord Id (Ordering: smaller numbers are less.)
- derived: Inspect Id

```geng
id : Int -> Id
```

The id with this number.

```geng
largest : Ord a => Array a -> Maybe a
```

The largest element, if there is one.

```geng
above : Int -> Int -> Int
```

How far a number is above a floor it is known not to be under.

- refinement: argument 1 is `floor`
- refinement: argument 2 `x`: floor <= x
