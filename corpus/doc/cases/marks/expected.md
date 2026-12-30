exit 0
## Times  (github.com/geng-language/doc-marks 1.0.0)

Builds for every target, and some of it for fewer.

A module of which one function and one constructor are for fewer targets
than the rest (geng-lang `m6-availability.md` §AV9).

```geng
type Source
    = Given Int
    | @targets(js, wasm) Host
```

Where a time comes from.

- implicit instances: Eq Source, Ord Source, Inspect Source

```geng
label : Source -> String
```

What a source is called.

```geng
now : Task x Int
```

The host's time, in milliseconds.

- targets: js, wasm only
