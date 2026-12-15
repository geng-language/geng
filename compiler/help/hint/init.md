# Starting a project

`geng init` makes a `geng.toml`, a `src/` directory and, for an
application, `src/Main.geng`, a program that says hello, then says how to
build and run it.

```
geng init --platform=node
geng run Main
```

It asks before writing anything. `--platform` says what the project runs on:
`browser` (the default), `node`, `os` (a native program) or `beam`.
A `beam` application is also given a `name`, the directory's made an Erlang
atom (`my-app` is `my_app`), and `version = "0.1.0"`, which `geng release`
needs; change either before the first release.
`--package` starts a package instead, at version 0.1.0, whose `--platform`
is `common` unless you name one. A `src/` already there is kept, with what is
in it, and so is a `src/Main.geng`.

## `geng.toml`

The manifest says what the project is and what it depends on:

```
[application]
geng = "0.1.0 <= v"
runtime = "node"
source-directories = ["src"]

[dependencies]
```

- `runtime` is where the program runs: `browser`, `node`, `beam` or `os`.
- `target` is what it is built to: `js`, `beam`, `native` or `wasm`; without
  it, `js`.
- `name` and `version`, in a `beam` application, name the OTP application
  and its release.
- `[dependencies]` lists packages by name with the versions you accept. The
  standard packages, `node` and `browser` among them, come with `geng` and are
  never listed.
  `geng package install NAME` adds one; `geng.lock`, which `geng` writes, holds
  the versions chosen, and is committed with an application.
- `[sources]` takes a package from a path, for one you are working on beside
  your project.
- `source-directories` lists the directories, relative to `geng.toml`, that
  an application's modules are found in; without it, `["src"]`. A second one
  lets a project share modules with another, as a test project for an
  application's pure modules does with `["src", "../../src"]`. A package's
  modules are always in `src/`.

## `src/`

Your modules go here, one file each, named as the module is: `Main` is
`src/Main.geng` and `Json.Pretty` is `src/Json/Pretty.geng`.
A link, to a file or a directory, is followed as if what it points at
stood there; one that leads nowhere or loops back is an error that names it.

## Building

```
geng make Main
```

builds the module `Main` and what it imports. `geng run Main` builds and runs
it, and `geng run Main -- a b` passes it the arguments after `--`, each as
written. `geng help language` shows what goes in the files.
