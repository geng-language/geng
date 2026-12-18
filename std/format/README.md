# format

The library behind `geng fmt`. Given the parser's output for a Geng source
file, it produces the formatted file: consistent spacing and indentation,
comments and blank lines kept where they belong, and the author's choice of
one line or several respected.

It ships with the compiler, so a manifest never lists it.

## Formatting API

To format Geng code you need one module and one function: **`Formatter`**
and its **`prettyPrint`**. Hand it the syntax tree and the parse context
that the standard `compiler` package's parser gives you for a file, and it gives back the
formatted source, or an error. The `Formatter` module's documentation shows
a complete example.
