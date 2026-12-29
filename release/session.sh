#!/bin/sh
# A user's session with an installed Geng (docs/releasing.md §RL22.4, Dgmk85):
# the commands a user runs, each held to what it should do. A step that fails
# is reported and the rest still run; the exit status is 1 if any failed.
#
#   release/session.sh GENG [VERSION]
#
# GENG is the command, `geng` from an unpacked binary tarball for the release
# gate, or `node compiler/app` with GENG_BIN set for a check of this tree. It
# runs in a new directory under $TMPDIR and needs nothing from this tree: its
# test module is the one `geng help testing` shows. A runtime whose tools the
# machine lacks (a C compiler, erl, valgrind) is skipped, and says so.
set -u
G=$1
version=${2:-}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
failed=0
passed=0

say() { printf '%s\n' "$*"; }

# The warning policy, harness/warning_policy.py's three patterns, which run.py
# holds these lines to (docs/m4-test-gaps.md §TG6.4): a warning from a build
# (erlc, the C compiler, the backend) or from Node.js is a defect, never noise,
# but those an engine gives that WARN_ALLOWED names (§TG6.9).
WARN_BUILD='[Ww]arning: '
WARN_RUN='^\(node:[0-9]+\) '
WARN_ALLOWED='^\(node:[0-9]+\) ExperimentalWarning: The Ed25519 Web Crypto API algorithm is an experimental feature'

# expect LABEL STATUS TEXT CMD...: CMD exits STATUS, and its output (both
# streams) contains TEXT, if TEXT is not empty, and no warning.
expect() {
    label=$1 want=$2 text=$3
    shift 3
    out=$("$@" 2>&1)
    got=$?
    warned=$(printf '%s\n' "$out" | grep -E -v -e "$WARN_ALLOWED" | grep -E -e "$WARN_BUILD" -e "$WARN_RUN" | head -n 1)
    if [ "$got" = "$want" ] && [ -z "$warned" ] && { [ -z "$text" ] || printf '%s' "$out" | grep -qF -- "$text"; }; then
        say "ok    $label"
        passed=$((passed + 1))
    else
        say "FAIL  $label: exit $got, wanted $want${text:+ and \"$text\"}${warned:+; it warns: $warned}"
        printf '%s\n' "$out" | head -n 15 | sed 's/^/        /'
        failed=$((failed + 1))
    fi
}

skip() { say "skip  $1"; }

# `command`, since GENG may be `geng` itself, which this function would shadow
geng() { command $G "$@"; }
init() { printf 'y\n' | command $G init "$@"; }

# --- the install ------------------------------------------------------------
cd "$work"
if [ -n "$version" ]; then
    expect "geng --version is $version" 0 "$version" geng --version
fi
expect "geng help" 0 "geng help TOPIC" geng help
for topic in $(geng help | sed -n 's/^- `\([a-z]*\)`.*/\1/p'); do
    expect "geng help $topic" 0 "#" geng help "$topic"
done
expect "geng help --llm" 0 "" geng help --llm
expect "geng doc Array.map, outside a project" 0 "map : (a -> b) -> Array a -> Array b" geng doc Array.map

# the test module `geng help testing` shows, as a reader would copy it
geng help testing | awk '/^```geng$/ { n++; on = (n == 1); next } /^```$/ { on = 0 } on' >"$work/Strings.geng"

# --- an application on each runtime -----------------------------------------
cc_found=
for cc in clang gcc cc; do command -v "$cc" >/dev/null && { cc_found=$cc; break; }; done

for runtime in node browser os beam; do
    case $runtime in
        os) [ -n "$cc_found" ] || { skip "$runtime: no C compiler"; continue; } ;;
        beam) command -v erl >/dev/null || { skip "$runtime: no erl"; continue; } ;;
    esac
    dir=$work/$runtime-app
    mkdir "$dir" && cd "$dir" || exit 2
    expect "$runtime: geng init --platform=$runtime" 0 "I made geng.toml" init --platform="$runtime"
    expect "$runtime: the module init wrote" 0 "module Main exposing (main)" cat src/Main.geng
    expect "$runtime: geng fmt --check on it" 0 "already formatted" geng fmt --check
    case $runtime in
        node)
            expect "node: geng make Main --output=hello, ./hello" 0 "Hello from Geng" \
                sh -c "$G make Main --output=hello >/dev/null && ./hello"
            # a .js is a module, and make says how to start it (Dgmk90)
            expect "node: geng make Main --output=hello.js says it is a module" 0 "hello.js is a module" \
                geng make Main --output=hello.js
            expect "node: hello.js started as the note says" 0 "Hello from Geng" \
                node -e 'require("./hello.js").Geng.Main.init({})'
            expect "node: geng run Main" 0 "Hello from Geng" geng run Main
            ;;
        browser)
            expect "browser: geng make Main --output=index.html" 0 "index.html" geng make Main --output=index.html
            expect "browser: the page holds the program" 0 "Hello from Geng" cat index.html
            ;;
        os)
            expect "os: geng make Main --output=hello, ./hello (with $cc_found, GENG_CC unset)" 0 "Hello from Geng" \
                sh -c "unset GENG_CC; $G make Main --output=hello >/dev/null && ./hello"
            expect "os: geng run Main" 0 "Hello from Geng" geng run Main
            # a program's arguments reach it, and its status reaches the shell
            cat >src/Args.geng <<'GENG'
module Args exposing (main)

import Console
import Os.Env
import Task exposing (Task)


main : Task Never {}
main =
    Os.Env.getEnvironment
        |> Task.andThen (\env -> Console.write (String.join "|" env.args ++ "\n") |> Task.map (\_ -> Array.length env.args))
        |> Task.andThen
            (\n ->
                if n == 2 then
                    Os.Env.setExitCode 3

                else
                    Os.Env.setExitCode 4
            )
GENG
            expect "os: geng run Args -- a \"b c\" passes both, and status 3 back" 3 "a|b c" geng run Args -- a "b c"
            rm src/Args.geng
            if command -v valgrind >/dev/null; then
                expect "os: geng profile Main" 0 "" geng profile Main
            else
                skip "os: geng profile: no valgrind"
            fi
            ;;
        beam)
            expect "beam: geng make Main --output=hello, ./hello" 0 "Hello from Geng" \
                sh -c "$G make Main --output=hello >/dev/null && ./hello"
            expect "beam: geng run Main" 0 "Hello from Geng" geng run Main
            # init names the application after its directory, an Erlang atom,
            # at 0.1.0, which a release needs (Dgmk91)
            expect "beam: init named the application beam_app" 0 'name = "beam_app"' cat geng.toml
            expect "beam: geng release Main, straight after init" 0 "" geng release Main
            expect "beam: the release started, release/bin/beam_app foreground" 0 "Hello from Geng" \
                release/bin/beam_app foreground
            ;;
    esac
    if [ "$runtime" != browser ]; then
        cp "$work/Strings.geng" src/Strings.geng
        expect "$runtime: geng test, with geng help testing's example" 0 "3 passed" geng test
        rm src/Strings.geng
    fi
    printf 'module Bad exposing (x)\n\n\nx : Int\nx =\n    "no"\n' >src/Bad.geng
    expect "$runtime: geng make Bad, a type error" 1 "TYPE MISMATCH" geng make Bad
    rm src/Bad.geng
    expect "$runtime: geng init again is refused" 1 "EXISTING PROJECT" init --platform="$runtime"
done

# --- the formatter, the docs and the paths, in a node project -----------------
cd "$work/node-app" || exit 2
printf 'module Main exposing (main)\nimport Console\nimport Task exposing (Task)\nmain : Task Never {}\nmain = Console.write "x\\n"\n' >src/Main.geng
expect "geng fmt --check, unformatted" 1 "src/Main.geng" geng fmt --check
expect "geng fmt" 0 "1 file reformatted" geng fmt
expect "geng fmt --check, after" 0 "already formatted" geng fmt --check
expect "geng doc Array.map" 0 "map : (a -> b) -> Array a -> Array b" geng doc Array.map
expect "geng doc Console" 0 "## Console" geng doc Console
expect "geng doc node" 0 "Node" geng doc node
expect "geng paths" 0 "backend:" geng paths

# --- a simulation, from the standard simulation package (Dgmk87) ---------------
# the lost update `geng help simulation` shows, which the search finds
dir=$work/simulation
mkdir "$dir" && cd "$dir" || exit 2
expect "simulation: geng init --platform=node" 0 "I made geng.toml" init --platform=node
geng help simulation | awk '/^```geng$/ { n++; on = (n == 1); next } /^```$/ { on = 0 } on' >src/Main.geng
expect "simulation: geng simulate Main finds the lost update" 1 "SIMULATION FAILED: two bumps count two" \
    geng simulate Main --budget=4

# --- a package ----------------------------------------------------------------
dir=$work/package
mkdir "$dir" && cd "$dir" || exit 2
expect "geng init --package" 0 "a package for any" init --package
expect "the package is 0.1.0" 0 'version = "0.1.0"' cat geng.toml
expect "geng package validate, nothing exposed" 1 "NO EXPOSED MODULES" geng package validate
printf 'module Greeting exposing (hello)\n\n{-| Greetings.\n\n@docs hello\n\n-}\n\n\n{-| Says hello. -}\nhello : String -> String\nhello name =\n    "Hello, " ++ name\n' >src/Greeting.geng
sed -i -e 's/^exposed = \[\]/exposed = ["Greeting"]/' -e 's/^summary = ""/summary = "Greetings"/' geng.toml
# validate's success needs the package's repository, which is the https://
# resolver gate's to reach (releasing.md §RL21.2 step 7). The images have no
# git, and validate says that is what is missing (§RL22.35, Dnene184).
expect "geng package validate, no git" 1 "GIT NOT FOUND" geng package validate
expect "geng generate docs" 0 "" geng generate docs
# a package's tests are the modules in its tests/, on node for runtime any
mkdir tests && cp "$work/Strings.geng" tests/Strings.geng
expect "geng test in a package, its tests/" 0 "3 passed" geng test

say ""
say "$passed passed, $failed failed"
[ "$failed" = 0 ]
