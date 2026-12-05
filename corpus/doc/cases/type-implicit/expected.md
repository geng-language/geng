exit 0
## Shapes.Shape  (github.com/geng-language/doc-shapes 1.0.0)

Builds for every target.

```geng
type Shape
    = Square Float
    | Round Float
```

A square or a circle, by their sizes.

- implicit instances: Eq Shape, Ord Shape, Inspect Shape
