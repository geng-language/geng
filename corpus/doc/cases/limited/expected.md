exit 0
## Stamp  (github.com/geng-language/doc-clock 1.0.0)

Builds for js, wasm only, because it names Clock.

A module with no extern of its own that names one that has: a program
that uses it builds where `Clock` does.

```geng
stamped : String -> Task x String
```

A line, after the time it was made.
