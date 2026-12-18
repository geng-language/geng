# Geng

**Home page: [geng-lang.org](https://geng-lang.org/)**

Geng is a small, statically typed, pure functional language. It compiles to
JavaScript for the browser and Node.js, to the Erlang virtual machine (the
BEAM), and to native executables and shared libraries. WebAssembly and the
JVM come later. Geng is a fork of [Gren](https://gren-lang.org), which is
itself a descendant of Elm, and it keeps their defining property: **a Geng
program has no exceptions, no null, no mutation and no data races, and the
compiler checks all of that.**

The language, its guides and the standard library documentation are at
[geng-lang.org](https://geng-lang.org/).

## What that buys you

- **Errors are values.** A function that can fail says so in its type, and
  the caller handles both outcomes or the code does not compile. There is no
  `throw`, and no `unwrap()` to escape with.

  ```gren
  lookup : Dict CustomerId Customer -> CustomerId -> Result Error Customer
  lookup customers id =
      when Dict.get id customers is
          Just customer -> Ok customer
          Nothing -> Err (UnknownCustomer id)
  ```

- **Nothing is mutated**, so a value can go to another process or a callback
  with no lock and no copy.
- **Every `when` is exhaustive.** Add a variant and every match on it fails
  to compile until it is handled.
- **Effects are explicit.** Reading a file or the clock returns a `Task` and
  needs a permission passed in, so a signature says what a function can
  touch.
- **A small language.** No user-defined operators, macros, inheritance,
  higher-kinded types or `Monad` tower.

## One language, several runtimes

All of the backends read one typed intermediate representation, Core, and
every one of them must give the same output for every program in the
conformance corpus. Transcendental functions, float formatting and Unicode
case mapping are implemented in Geng itself, so `sin 1.0` gives the same bits
on V8, glibc and the BEAM. `Int` is exactly 32 bits everywhere, and `Int64`,
`UInt32`, `UInt64` and `Float32` are real types.

- **JavaScript**: web front ends and command-line tools, as one file with no
  runtime dependency.
- **Native**: executables for Linux and Windows, and shared libraries with a
  generated C header that C, Go and Python can call. An exported function
  never aborts its host.
- **The BEAM**: the runtime under Erlang and Elixir, built for systems that
  must stay up: millions of cheap processes, supervision, distribution. In
  Geng, processes and OTP are packages behind a typed foreign function
  interface rather than special syntax, and concurrency is structured, so no
  work is started and forgotten.

Refinement types, affine builders, `geng fmt`, `geng test`, coverage,
deterministic simulation and `geng generate protobuf` come with the
toolchain.

## Status

Geng is in development, and the first release, 0.1.0, will be an alpha.
The [puritty](https://github.com/gilramir/puritty) terminal emulator, a large
native program, is written in it. Two smaller examples are
[Oh No! Type!](https://ohnotype.hangil.app/)
([source](https://github.com/gilramir/ohnotype)), a touch-typing game for
many languages that runs in the browser, and the
[Story Point Saloon](https://github.com/gilramir/story-point-saloon), a simple
web application with its server on the BEAM and its front end in the
browser. Gren code does not compile unchanged.
[Status and roadmap](https://geng-lang.org/docs/status/) has more.

## This repository

| Path | What it holds |
|---|---|
| `compiler/` | the compiler: the Haskell backend and the front end, written in Geng |
| `std/` | the standard library, `core` among it |
| `internal/` | packages the toolchain is built from |
| `tools/` | the coverage tool and the standalone formatter |
| `corpus/` | the conformance corpus every backend must pass |
| `harness/` | the gates that run the corpus on every target; `harness/README.md` |
| `docs/` | the design documents and decision records, starting with `docs/DESIGN.md` |
| `bench/` | benchmarks and their records |
| `release/` | what makes the source and binary tarballs |

[INSTALL.md](INSTALL.md) says how to build the compiler from this checkout.

## License

BSD-3-Clause; see [LICENSE](LICENSE), and
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) for what Geng is built from.
