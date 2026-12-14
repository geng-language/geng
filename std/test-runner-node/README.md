# Geng's Node test runner

Run suites of tests written with the `test` package on Node, and write the
results to the terminal. `geng test` uses it for a project whose runtime is
`node`; a program can use it itself, as below.

## Quick start

```gren
module Main exposing (main)

import Expect
import Node
import Task exposing (Task)
import Test
import Test.Runner.Node


main : Task Never {}
main =
    Node.getEnvironment
        |> Task.andThen
            (\env ->
                Test.Runner.Node.run env
                    [ Test.suite
                        { name = "All tests"
                        , setUpSuite = Test.noSuiteFixture
                        , tearDownSuite = Test.noTearDown
                        , setUp = Test.noFixture
                        , tearDown = Test.noTearDown
                        , tests =
                            [ Test.pure "Failing test" <| \_ ->
                                Expect.equal True False
                            ]
                        }
                    ]
            )
```

```sh
geng make Main --output=app
node app --help
```

The program takes the runner's options and patterns: `--verbose`, `--list`,
`--json`, `--junit-xml PATH`, `--seed N` and `--fuzz N`, then globs over the
tests' qualified names. It exits 1 if a test failed or erred, and 2 if its
arguments were wrong.

`Test.Runner.Node.runWith` is for suites that need a permission, such as the
file system's, or a set-up and tear-down around the whole run.
