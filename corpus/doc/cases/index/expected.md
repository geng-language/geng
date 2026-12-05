exit 0
## github.com/geng-language/doc-clock 1.0.0  (direct)

A clock only JavaScript implements, and modules over it

- Clock [js, wasm]: The host's clock, which only JavaScript implements here.
- Pad: A module that names nothing with an extern, so it builds for every target although its package does not.
- Stamp [js, wasm]: A module with no extern of its own that names one that has: a program that uses it builds where `Clock` does.

## github.com/geng-language/doc-outer 1.0.0  (direct)

A package that depends on doc-inner

- Outer: A module over doc-inner's.

## civil-time 1.0.0  (standard)

Calendar dates and clock times, with or without an offset from UTC

- Civil.Date: A date on the Gregorian calendar, with no time of day and no time zone.
- Civil.DateTime: A date and a time of day, with or without an offset from UTC.
- Civil.Offset: A fixed offset from UTC, as written in a date-time.
- Civil.Time: A time of day, with no date and no time zone.

## compiler-common 3.0.0  (standard)

Common functionality of the Gren compiler

- Compiler.Ast.Source: The Abstract Syntax Tree (AST) of Gren.
- Compiler.Dependencies: Minimal version selection: which version of each package a project is built with.
- Compiler.License: A module for working with OSI approved licenses.
- Compiler.ModuleName: A module for working with Gren module names.
- Compiler.PackageName: Functions for working with package identifiers.
- Compiler.Parse.Context: This module defines the data which can be inferred from a Gren source file during parsing, but which won't end up in the resulting AST.
- Compiler.Parse.Declaration: This module provides parsers for Gren declarations (values, types, etc.).
- Compiler.Parse.Expression: This module provides parsers for Gren expressions.
- Compiler.Parse.Module: This will let you parse entire modules of Gren code.
- Compiler.Parse.Number: This module provides parsers for Gren numeric literals.
- Compiler.Parse.Operator: This module provides parsers for Gren operators.
- Compiler.Parse.Pattern: This module provides parsers for Gren patterns.
- Compiler.Parse.Space: This module provides parsers for whitespace and comments in Gren code.
- Compiler.Parse.String: This module provides parsers for Gren string and character literals.
- Compiler.Parse.Type: This module provides parsers for Gren type expressions.
- Compiler.Parse.Variable: This module provides parsers for Gren variables and identifiers.
- Compiler.Platform: Functions for working with a project's target platform.
- Compiler.Runtime: The runtime axis, D24's hierarchy.
- Compiler.SourcePosition: Functions for working with `SourcePosition`s.
- SemanticVersion: Semantic versions consist of three numbers, each having a specific meaning.
- SemanticVersionRange: A module for working with ranges of semantic versions, like `1.0.0 <= v < 2.0.0`, or `1.0.0 <= v` for a range with no...
- String.EditDistance: Functions for working with [Levenshtein distance](https://en.wikipedia.org/wiki/Levenshtein_distance) on `String`s.

## compiler-node 5.0.0  (standard)

Node specific functionality of the Gren compiler

- Cli.Parser [js, wasm]: A module for parsing arguments from the command line.
- Cli.PrettyPrinter: This module lets you define how text should be formatted before printing it to the terminal.
- Cli.Report: This module is an abstraction on top of Cli.PrettyPrinter with a default layout and some standard options that we lik...
- Compiler.Backend [js, wasm]: Functions for working with the Haskell-based Gren compiler backend.
- Compiler.Lock [js, wasm]: `geng.lock`: the versions a project was built with, and where each came from (Geng's `packaging.md` K8 and K9).
- Compiler.Outline [js, wasm]: Module for working with `geng.toml` files.
- Compiler.Package [js, wasm]: A module for loading and saving the outline and source code of packages (projects whose `geng.toml` has a `[package]`...
- Compiler.Paths [js, wasm]: Paths commonly used by the compiler.
- FileSystem.Lock [js, wasm]: Lockfiles.

## crypto 0.1.0  (standard)

Keys, encryption, signatures, key derivation and digests over WebCrypto

- Crypto [js, wasm]: This module gives access to various cryptographic functions provided by the Web Crypto API.

## format 1.1.1  (standard)

The Gren Formatter Library

- Compiler.Ast.Compare: Position-independent AST comparison for two parsed Gren modules.
- Compiler.Ast.Source.Json: JSON encoding for the Gren source AST.
- Compiler.Parse.Context.Json: JSON encoding for the parse `Context`.
- Formatter: The Formatter package takes a parsed Gren source file and produces a canonically formatted string.
- Formatter.Audit.DecisionTrace: Which layout decisions the formatter made, and whether it makes the same ones again.
- Formatter.Audit.PredicateAgreement: A render-truth audit of the "will this break?" predicates in `Formatter.Render.NodeClassify`.
- Formatter.Logical: The logical stage's entry point: build the Logical Printing Tree from a parsed module.
- Formatter.Logical.LPTJson: Serialise the Logical Printing Tree to JSON for debugging.
- Formatter.Logical.LiteralFormat: Source-text handling of literals.
- Formatter.Render: Render a Logical Printing Tree to its final formatted source string.
- Formatter.RenderTree: The render tree: an `LPNode` with the source positions taken off it.
- Formatter.RenderTree.Json: Serialise the render tree to JSON for debugging.

## log 0.1.0  (standard)

Logging everywhere: OTP's logger on the BEAM, standard error elsewhere

- Log: Diagnostics about a program, for whoever runs it.

## node 6.1.3  (standard)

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

## protobuf 0.1.0  (standard)

The protobuf runtime that code from geng protobuf is written against

- Protobuf.Decode: Reading protobuf's binary format.
- Protobuf.Encode: Writing protobuf's binary format.
- Protobuf.Rule: Why a decode failed.
- Protobuf.Unknown: The fields a message holds that its schema does not name.

## stream 0.1.0  (standard)

Web Streams: readable, writable and transforming streams of values

- Stream [js, wasm]: When moving a lot of data out and into memory, it's rare for the entire chunk of data to be moved in a single piece.
- Stream.Log [js, wasm]: The functions in this module let's you send data to streams on a best effort basis.

## test 5.0.0  (standard)

Write unit and fuzz tests for Geng code.

- Expect: A library to create `Expectation`s, which describe a claim to be tested.
- Fuzz: This is a library of _fuzzers_ you can use to supply values to your fuzz tests.
- Test: A module containing functions for creating and managing tests.
- Test.Distribution: ## Distribution
- Test.Runner: This is an "experts only" module that exposes functions needed to run and display tests.
- Test.Runner.Failure: The reason a test failed.
- Test.Runner.String: String Runner
- Test.Scaling: Hold a function to how its work grows: linear, n log n or quadratic.

## test-runner-node 7.0.0  (standard)

For running geng-language/test suites on Node

- Test.Runner.Node [js, wasm]: Run your tests and write the results to the terminal.

## test-tasks 0.1.0  (standard)

Tests that await tasks, each reported as it ends

- Test.Task: Tests that await tasks.
- Test.Task.Runner: The walk every platform's runner of [`Test.Task`](Test-Task) tests makes: each `await`'s task run when the walk reach...

## test-tasks-node 0.1.0  (standard)

For running test-tasks tests on Node

- Test.Task.Node [js, wasm]: Run `test-tasks`' tests on Node, writing each failure as its test ends and ending with the summary `test-runner-node`...

## toml 1.1.0  (standard)

A TOML 1.1 parser that preserves comments and formatting

- Toml: Reading and writing TOML without losing anything on the way through.
- Toml.Ast: The syntax of a TOML document, with every character of it kept.
- Toml.Decode: Reading a TOML file into your own types.
- Toml.Edit: Changing a TOML file and leaving the rest of it alone.
- Toml.Encode: Writing a TOML file from scratch.
- Toml.Literal: Writing a value that was not read from a file.
- Toml.Table: The other layer: a TOML document as the data it describes.

## url 6.0.0  (standard)

Create and parse URLs.

- Url: # URLs @docs Url, Protocol, toString, fromString
- Url.Builder: In [the URI spec](https://tools.ietf.org/html/rfc3986), Tim Berners-Lee says a URL looks like this:
- Url.Parser: In [the URI spec](https://tools.ietf.org/html/rfc3986), Tim Berners-Lee says a URL looks like this:
- Url.Parser.Query: In [the URI spec](https://tools.ietf.org/html/rfc3986), Tim Berners-Lee says a URL looks like this:

## github.com/geng-language/doc-inner 1.0.0  (indirect)

A package another depends on

- Inner: A module an application reaches only through another package.
