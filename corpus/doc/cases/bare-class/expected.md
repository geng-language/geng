exit 0
## Shapes.Area  (github.com/geng-language/doc-shapes 1.0.0)

Builds for every target.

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
