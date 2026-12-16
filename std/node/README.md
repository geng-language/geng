# node

Geng programs that run on Node.js: files, processes, the terminal, HTTP
and WebSocket servers, and the other parts of Node a program needs.

`node` ships with the compiler, so a manifest never lists it. Programs
built for Node need Node.js 22 or later.

## A first program

In an empty directory, `geng init --platform=node` writes a `geng.toml`
and `src/Main.geng`:

```geng
module Main exposing (main)

import Console
import Task exposing (Task)

main : Task Never {}
main =
    Console.write "Hello, World!\n"
```

Build and run it with:

```
geng run Main
```

## Applications, sub-systems and permissions

This package is based around the idea of sub-systems. A sub-system provides access to functionality which interact with the outside world, like reading files or communicating with the terminal.

A sub-system must be initialized before it is used, and only the application may initialize one. The result of initializing a sub-system is a permission value which needs to be passed in to the functions that the sub-system provides.

Below is an example of initializing the `FileSystem` sub-system and using the permission it answers:

```geng
main : Task Never {}
main =
    FileSystem.initialize
        |> Task.andThen
            (\fsPermission ->
                FileSystem.readFile fsPermission (Path.fromPosixString "notes.txt")
                    |> Task.andThen (\bytes -> Console.write (Bytes.toString bytes |> Maybe.withDefault ""))
                    |> Task.onError (\error -> Console.writeErr (FileSystem.errorToString error ++ "\n"))
            )
```

Keep in mind that passing permissions to third-party code enables them to access these systems. Only give permissions to code you trust!
