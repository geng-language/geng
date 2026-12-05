exit 0
## Shapes.above  (github.com/geng-language/doc-shapes 1.0.0)

Builds for every target.

```geng
above : Int -> Int -> Int
```

How far a number is above a floor it is known not to be under.

- refinement: argument 1 is `floor`
- refinement: argument 2 `x`: floor <= x
