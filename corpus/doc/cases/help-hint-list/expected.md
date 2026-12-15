exit 0
# Hints

`geng help hint NAME` prints one of these:

- `bad-recursion`: A value defined in terms of itself, with nothing in between, never finishes being defined.
- `custom-types`: A `when` expression handles one type of value; to handle values of several kinds, make a custom type with a constructor for each.
- `docs`: What `geng generate docs` asks of a package's documentation, and how to write it so `geng doc` shows something useful.
- `implicit-casts`: Geng never converts between number types on its own: an `Int` and a `Float` do not mix until you convert one.
- `import-cycles`: Modules may not import each other in a circle, directly or through others; the compiler shows the cycle it found.
- `imports`: How `import` works in Geng: qualified names, `as`, and an `exposing` list that names what it brings in.
- `infinite-type`: An infinite type comes from a value used as if it were two types at once, one inside the other; it is nearly always a mistake in the code, not in the types.
- `init`: `geng init` makes a `geng.toml`, a `src/` directory and, for an application, `src/Main.geng`, a program that says hello, then says how to build and run it.
- `missing-patterns`: A `when` must have a branch for every value it can be given; the compiler lists the ones it found missing.
- `optimize`: `Debug` is for development: an optimized build and a package refuse it.
- `recursive-alias`: A type alias is another name for a type, so an alias that names itself would be an infinitely large type; make it a custom type instead.
- `shadowing`: Geng refuses a name defined twice where both are in scope, so a name always means one thing.
- `type-annotations`: A type annotation that does not match its definition: either the annotation or the code is not what you meant, and the compiler cannot tell which.
