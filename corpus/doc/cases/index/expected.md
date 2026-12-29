exit 0
## github.com/geng-language/doc-clock 1.0.0  (direct)

A clock only JavaScript implements, and modules over it

- Clock [js, wasm]: The host's clock, which only JavaScript implements here.
- Pad: A module that names nothing with an extern, so it builds for every target although its package does not.
- Stamp [js, wasm]: A module with no extern of its own that names one that has: a program that uses it builds where `Clock` does.

## github.com/geng-language/doc-outer 1.0.0  (direct)

A package that depends on doc-inner

- Outer: A module over doc-inner's.

## ansi 0.2.0  (standard)

What a program writes to a terminal and reads from it, typed

- Ansi.Cursor: Where the cursor is and how it looks.
- Ansi.Decode: Read what a terminal sends a program: bytes in, `Ansi.Event`s out.
- Ansi.Edit: Changing what is on the screen without writing over it: erasing, inserting and deleting characters and lines, and scr...
- Ansi.Event: What a terminal sends a program: keys, the mouse, pastes and focus, as `Ansi.Decode` reads them from the bytes.
- Ansi.Mode: The terminal's modes, set and reset: DEC's private modes (DECSET and DECRST), the keypad's, and the two ways of askin...
- Ansi.Osc: Operating System Commands: the window's title, links, the clipboard and notifications.
- Ansi.Probe: Asking the terminal what it has.
- Ansi.Style: How text looks: SGR, Select Graphic Rendition.

## argparse 0.2.0  (standard)

Declarative command-line argument parsing, on any platform

- Argparse.Parser: A module for parsing arguments from the command line.
- Argparse.PrettyPrinter: This module lets you define how text should be formatted before printing it to the terminal.

## argparse-node 0.2.0  (standard)

Argparse.Program for node: parse the command line, run it, set the exit status

- Argparse.Program [js, wasm]: A convenience wrapper that turns a Argparse.Parser.App into a ready-to-run Node program, a `main : Task Never {}`, ha...

## civil-time 0.2.0  (standard)

Calendar dates and clock times, with or without an offset from UTC

- Civil.Date: A date on the Gregorian calendar, with no time of day and no time zone.
- Civil.DateTime: A date and a time of day, with or without an offset from UTC.
- Civil.Offset: A fixed offset from UTC, as written in a date-time.
- Civil.Time: A time of day, with no date and no time zone.

## compiler 0.2.0  (standard)

The Geng compiler's parser, syntax tree, names and versions, on any platform

- Compiler.Ast.Source: The Abstract Syntax Tree (AST) of Geng.
- Compiler.Dependencies: Minimal version selection: which version of each package a project is built with.
- Compiler.License: A module for working with OSI approved licenses, and `UNLICENSED`.
- Compiler.ModuleName: A module for working with Geng module names.
- Compiler.PackageName: Functions for working with package identifiers.
- Compiler.Parse.Context: This module defines the data which can be inferred from a Geng source file during parsing, but which won't end up in the resulting AST.
- Compiler.Parse.Declaration: This module provides parsers for Geng declarations (values, types, etc.).
- Compiler.Parse.Expression: This module provides parsers for Geng expressions.
- Compiler.Parse.Module: This will let you parse entire modules of Geng code.
- Compiler.Parse.Number: This module provides parsers for Geng numeric literals.
- Compiler.Parse.Operator: This module provides parsers for Geng operators.
- Compiler.Parse.Pattern: This module provides parsers for Geng patterns.
- Compiler.Parse.Space: This module provides parsers for whitespace and comments in Geng code.
- Compiler.Parse.String: This module provides parsers for Geng string and character literals.
- Compiler.Parse.Type: This module provides parsers for Geng type expressions.
- Compiler.Parse.Variable: This module provides parsers for Geng variables and identifiers.
- Compiler.Platform: Functions for working with a project's target platform.
- Compiler.Runtime: The runtimes a package can declare, from the most general to the most particular.
- Compiler.SourcePosition: Functions for working with `SourcePosition`s.
- SemanticVersion: Semantic versions consist of three numbers, each having a specific meaning.
- SemanticVersionRange: A module for working with ranges of semantic versions, like `1.0.0 <= v < 2.0.0`, or `1.0.0 <= v` for a range with no...
- String.EditDistance: Functions for working with Levenshtein distance on `String`s.

## compiler-node 0.2.0  (standard)

Node specific functionality of the Geng compiler

- Compiler.Lock [js, wasm]: `geng.lock`: the versions a project was built with, and where each came from.
- Compiler.Outline [js, wasm]: Module for working with `geng.toml` files.
- Compiler.Package [js, wasm]: A module for loading the outline and source code of packages (projects whose `geng.toml` has a `[package]` table).
- Compiler.Paths [js, wasm]: Paths commonly used by the compiler.

## compression 0.2.0  (standard)

gzip, zlib and deflate: bytes made smaller, and made whole again

- Compression: Bytes made smaller, and made whole again, in the three forms the web and most file formats use.

## crypto 0.2.0  (standard)

Keys, encryption, signatures, key derivation and digests over WebCrypto

- Crypto [js, wasm]: This module gives access to various cryptographic functions provided by the Web Crypto API.

## format 0.2.0  (standard)

The Geng formatter library

- Formatter: The Formatter package takes a parsed Geng source file and produces a canonically formatted string.

## log 0.2.0  (standard)

Logging everywhere: OTP's logger on the BEAM, standard error elsewhere

- Log: Diagnostics about a program, for whoever runs it.

## node 0.2.0  (standard)

Run Geng on Node.js

- ChildProcess [js, wasm]: A running program is a process.
- FileSystem [js, wasm]: This module provides access to the file system.
- FileSystem.FileHandle [js, wasm]: This module provides access to files through FileHandles.
- FileSystem.Path [js, wasm]: A path represents the location of a file or directory in a filesystem.
- HttpClient [js, wasm]: A module for communicating over HTTP.
- HttpServer [js, wasm]: Create a server that can respond to HTTP requests.
- HttpServer.Response [js, wasm]: Build up a response and send it.
- Node [js, wasm]: What a program running on NodeJS can learn about where it runs, how it ends, and the signals it can listen for.
- Terminal [js, wasm]: This lets you interact with the user's terminal, if an interactive terminal is connected to this application.
- WebSocketServer [js, wasm]: Create a WebSocket server that can accept connections and exchange messages.
- WebSocketServer.Connection [js, wasm]: Read from, send to, and close WebSocket connections.

## protobuf 0.2.0  (standard)

The protobuf runtime that code from geng generate protobuf is written against

- Protobuf.Decode: Reading protobuf's binary format.
- Protobuf.Encode: Writing protobuf's binary format.
- Protobuf.Rule: Why a decode failed.
- Protobuf.Unknown: The fields a message holds that its schema does not name.

## simulation 0.2.0  (standard)

Task programs on a simulated clock, every path and by seed: geng simulate

- Simulation [js, wasm]: Tasks run on a simulated clock, for `geng simulate`.

## termui 0.2.0  (standard)

Terminal programs with a view the runtime lays out, hit-tests and focuses

- TermUi: Terminal programs in `Browser.element`'s shape: a model, an `update` that answers the next model and a `Command`, and...
- TermUi.Loop: The loop a platform's `element` runs, the same on every platform.
- TermUi.Runtime: The runtime as a pure function: what a loop calls to draw a view and to turn what the terminal sent into the program's messages.

## termui-node 0.2.0  (standard)

TermUi for node: run a TermUi program on node's terminal

- TermUi.Node [js, wasm]: Run a `TermUi` program on node's terminal.

## termui-screen 0.2.0  (standard)

A terminal screen as cells, laid out, and redrawn in the fewest bytes

- TermUi.Screen.Buffer: A screen's cells: what a frame is drawn into before it is written.
- TermUi.Screen.Layout: A rectangle split into parts, side by side or one above another.
- TermUi.Screen.Rect: A rectangle of cells.
- TermUi.Screen.Render: The bytes that turn the frame on the screen into the next.

## test 0.2.0  (standard)

Write unit and fuzz tests for Geng code.

- Expect: A library to create `Expectation`s, which describe a claim to be tested.
- Fuzz: This is a library of _fuzzers_ you can use to supply values to your fuzz tests.
- Test: Suites of tests: unit tests, tests that are tasks, and fuzz tests.
- Test.Distribution: Requirements on how a fuzzer's values are distributed, and the report of how they were.
- Test.Run: What a test runner is made of.
- Test.Runner: This is an "experts only" module, for a test of a test framework: running a test's expectations without a runner, and fuzzers outside a fuzz test.
- Test.Runner.Failure: The reason a test failed.
- Test.Scaling: Hold a function to how its work grows: linear, n log n or quadratic.

## test-runner-node 0.2.0  (standard)

For running geng-language/test suites on Node

- Test.Runner.Node [js, wasm]: Run test suites on Node and write the results to the terminal.

## toml 0.2.0  (standard)

A TOML 1.1 parser that preserves comments and formatting

- Toml: Reading and writing TOML without losing anything on the way through.
- Toml.Ast: The syntax of a TOML document, with every character of it kept.
- Toml.Decode: Reading a TOML file into your own types.
- Toml.Edit: Changing a TOML file and leaving the rest of it alone.
- Toml.Encode: Writing a TOML file from scratch.
- Toml.Literal: Writing a value that was not read from a file.
- Toml.Table: The other layer: a TOML document as the data it describes.

## unicode 0.2.0  (standard)

Unicode beyond core: categories, scripts, normalization, folding, widths

- Unicode.Case: Comparing text without its case, from the Unicode Character Database at `Geng.unicodeVersion`.
- Unicode.Category: What kind of character a character is: its general category, from the Unicode Character Database at `Geng.unicodeVers...
- Unicode.Normalize: The four normalization forms of UAX #15, from the Unicode Character Database at `Geng.unicodeVersion`.
- Unicode.Script: The script a character belongs to, from the Unicode Character Database at `Geng.unicodeVersion` (UAX #24).
- Unicode.Width: How many cells of a terminal text takes.

## url 0.2.0  (standard)

Create and parse URLs.

- Url: A URL taken apart into its protocol, host, port, path, query and fragment, and put back together; and percent-encoding.
- Url.Builder: Building a URL's path and query as a string, percent-encoding each part.
- Url.Parser: Parsing a URL's path, and its query and fragment, into your own types.
- Url.Parser.Query: Parsing a URL's query, its `?name=value` pairs, for `Url.Parser`.

## web-streams 0.2.0  (standard)

Web Streams: readable, writable and transforming streams of values

- WebStream [js, wasm]: When moving a lot of data out and into memory, it's rare for the entire chunk of data to be moved in a single piece.
- WebStream.Log [js, wasm]: The functions in this module let you send data to streams on a best effort basis.

## github.com/geng-language/doc-inner 1.0.0  (indirect)

A package another depends on

- Inner: A module an application reaches only through another package.
