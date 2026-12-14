# Geng's test framework

Write unit tests, tests that are tasks, and fuzz tests for Geng code.

Tests come in suites. A suite has a name, fixtures that are set up and torn
down around it and around each of its tests, and its tests, which may be
grouped. `geng test` runs the suites of every module in a project that
exposes `suites : Array Suite`; a program runs them itself with the runner
for its platform, `test-runner-node`, `test-runner-os` or `test-runner-beam`.

The fuzzing engine, `Expect` and `Fuzz` are a port of
[elm-explorations/test](https://github.com/elm-explorations/test); the suites
and the runners' reports are those of
[gren-unit-node](https://github.com/gilramir/gren-unit-node).

## Quick start

```gren
module Strings exposing (suites)

import Expect
import Fuzz
import Task
import Test exposing (Suite)


suites : Array Suite
suites =
    [ Test.suite
        { name = "String"
        , setUpSuite = Test.noSuiteFixture
        , tearDownSuite = Test.noTearDown
        , setUp = Test.noFixture
        , tearDown = Test.noTearDown
        , tests =
            [ Test.group "reverse"
                [ Test.pure "has no effect on a palindrome" <| \_ ->
                    Expect.equal "hannah" (String.reverse "hannah")

                -- fuzz runs the test 100 times with randomly generated inputs.
                , Test.fuzz Fuzz.string "restores the original string if you run it again" <| \s ->
                    s
                        |> String.reverse
                        |> String.reverse
                        |> Expect.equal s
                ]

            -- A test that is a task: it fails if the task does.
            , Test.test "a task's answer" <| \_ ->
                Task.succeed "GFEDCBA"
                    |> Task.map (Expect.equal (String.reverse "ABCDEFG"))
            ]
        }
    ]
```

* `Test.suite` makes a suite. Its `setUpSuite` runs once before its tests and
  gives them its value; `setUp` runs before each test and makes the value the
  test is given. `noSuiteFixture`, `noFixture` and `noTearDown` are for a
  suite without them.
* `Test.pure` is a test whose body is an `Expectation`; `Test.test` one whose
  body is a task, which fails if it has not finished in 60 seconds
  (`Test.testWith` takes another deadline).
* `Test.group` names an array of tests. A test's qualified name is its
  suite's, its groups' and its own: `String / reverse / has no effect on a
  palindrome`. Two tests with one qualified name, or a blank name, are the
  suite's error.
* `Test.fuzz`, `fuzz2`, `fuzz3` and `fuzzWith` try a pure body with generated
  inputs and, when one fails, simplify it to the smallest that still does.

## Running a selection

```sh
geng test "String / reverse / *"
geng test --list
geng test --seed 1224954760 --fuzz 1000
```

A pattern is a glob over a test's qualified name and each name above it, so
`String` selects the whole suite. A run says which fuzz seed it used; give it
back with `--seed` to try a failing fuzz test with the same inputs.
`--junit-xml PATH` writes JUnit XML, and `--json` writes one event a line, as
`go test -json` does.
