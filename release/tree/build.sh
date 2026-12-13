#!/bin/sh
# Builds the Geng toolchain from this source tarball (README.md).
#
#   ./build.sh                  build the backend and the front end
#   ./build.sh install PREFIX   install into PREFIX (PREFIX/bin/geng)
#   ./build.sh check PREFIX     build and run examples/hello with the install
#
# Needs GHC 9.10, cabal 3.12, Node 22 or later, and a C compiler (clang, or gcc
# with GENG_CC=gcc) for native programs. Nothing is downloaded: the Haskell
# packages are in hackage/, and the front end is built by the seed in
# vendor/gren-lang/compiler/app.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
version=$(cat "$here/VERSION")
C=$here/vendor/gren-lang/compiler

say() { printf 'build.sh: %s\n' "$*"; }
fail() { printf 'build.sh: %s\n' "$*" >&2; exit 1; }

prereqs() {
    command -v ghc >/dev/null || fail "no ghc: GHC 9.10 is needed (ghcup install ghc 9.10.3)"
    command -v cabal >/dev/null || fail "no cabal: cabal 3.12 is needed (ghcup install cabal 3.12.1.0)"
    command -v node >/dev/null || fail "no node: Node 22 or later is needed"
    case $(ghc --numeric-version) in
        9.10.*) ;;
        *) fail "ghc is $(ghc --numeric-version); GHC 9.10 is needed" ;;
    esac
    node_major=$(node -p 'process.versions.node.split(".")[0]')
    [ "$node_major" -ge 22 ] || fail "node is $(node --version); Node 22 or later is needed"
}

build() {
    prereqs
    cd "$C"
    # cabal's own config, naming only the packages in hackage/: the default
    # one it writes on a first run names Hackage, which it then fetches the
    # index of even when the project makes another repository the active one.
    {
        echo "repository geng-vendored"
        echo "  url: file+noindex://$here/hackage"
    } >"$here/hackage/cabal.config"
    CABAL_CONFIG=$here/hackage/cabal.config
    export CABAL_CONFIG
    {
        echo "packages: ."
        printf 'constraints: '
        sed 's/$/,/' "$here/hackage/constraints" | tr '\n' ' ' | sed 's/, *$//'
        echo
    } >cabal.project
    # The index of hackage/, made from the directory, with no network
    cabal update geng-vendored >/dev/null
    say "the backend, with GHC $(ghc --numeric-version)"
    ./build_bin.sh
    say "the front end, with Node $(node --version), from the seed"
    ./build_front_end.sh
    if cmp -s app app.prev; then
        say "the front end built itself, and is the seed byte for byte"
    else
        say "the front end built itself, and differs from the seed (app.prev)"
    fi
}

# The library: every package the tarball carries but the compiler, whose
# manifests are the ones a program's [sources] names.
library_manifests() {
    cd "$1"
    find packages vendor -name geng.toml \
        -not -path 'vendor/gren-lang/compiler/*' \
        -not -path '*/tests/*' -not -path '*/integration_tests/*' \
        -not -path '*/bigint_tests/*' -not -path '*/examples/*' \
        -not -path '*/example/*' -not -path '*/benchmarks/*' | sort
}

install() {
    prefix=${1:?install needs a PREFIX}
    [ -x "$C/geng" ] && [ -f "$C/app" ] || fail "nothing built yet: run ./build.sh first"
    mkdir -p "$prefix/bin" "$prefix/lib/geng/bin"
    prefix=$(cd "$prefix" && pwd)
    L=$prefix/lib/geng
    cp "$C/geng" "$L/bin/geng-backend"
    cp "$C/app" "$L/bin/geng.js"
    cp "$here/VERSION" "$here/SOURCES" "$here/LICENSE" "$L/"
    # the pages `geng help` reads (geng-lang geng-doc.md §DC19, Dgmk57)
    rm -rf "$L/help"
    cp -R "$C/help" "$L/help"
    (cd "$here" && tar -cf - --exclude=.gren --exclude=node_modules packages std vendor/gren-lang/core \
        vendor/gren-lang/node vendor/gren-lang/test vendor/gren-lang/test-runner-node \
        vendor/gren-lang/compiler-common vendor/gren-lang/compiler-node vendor/gilramir) |
        (cd "$L" && tar -xf -)
    library_manifests "$L" | while read -r m; do
        name=$(sed -n 's/^name = "\(.*\)"/\1/p' "$m" | head -n 1)
        # core comes with the compiler, and no manifest may say where it is
        [ -n "$name" ] && [ "$name" != core ] && printf '"%s" = { path = "%s" }\n' "$name" "$L/$(dirname "$m")"
    done >"$L/sources.toml"
    cat >"$prefix/bin/geng" <<EOF
#!/bin/sh
# Geng $version (lib/geng/SOURCES says what it was built from).
GENG_BIN=\${GENG_BIN:-$L/bin/geng-backend}
GENG_STD=\${GENG_STD:-$L/std}
GENG_HELP=\${GENG_HELP:-$L/help}
export GENG_BIN GENG_STD GENG_HELP
exec node "$L/bin/geng.js" "\$@"
EOF
    chmod +x "$prefix/bin/geng"
    say "installed $prefix/bin/geng; $(wc -l <"$L/sources.toml") library packages in $L/sources.toml"
}

range() {
    v=$(sed -n 's/^version = "\(.*\)"/\1/p' "$1" | head -n 1)
    major=${v%%.*}
    rest=${v#*.}
    minor=${rest%%.*}
    if [ "$major" = 0 ]; then
        echo "$v <= v < 0.$((minor + 1)).0"
    else
        echo "$v <= v < $((major + 1)).0.0"
    fi
}

check() {
    prefix=$(cd "${1:?check needs a PREFIX}" && pwd)
    L=$prefix/lib/geng
    geng=$prefix/bin/geng
    want="Hello from Geng, 42"
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    failed=0

    project() { # runtime, dependency, its manifest, more application keys
        dir=$work/$1-$(date +%s%N)
        mkdir -p "$dir"
        cp -R "$here/examples/hello/src" "$dir/"
        {
            echo "[application]"
            echo 'geng = "0.6.0 <= v < 0.7.0"'
            echo "runtime = \"$1\""
            [ -n "$4" ] && echo "$4"
            echo
            echo "[dependencies]"
            echo "\"$2\" = \"$(range "$3")\""
            echo
            echo "[sources]"
            cat "$L/sources.toml"
        } >"$dir/geng.toml"
        echo "$dir"
    }

    verdict() { # label, output
        if [ "$2" = "$want" ]; then
            say "ok    $1"
        else
            say "FAIL  $1: $2"
            failed=1
        fi
    }

    # `geng help` reads its pages from the install, wherever it is run
    if (cd "$work" && "$geng" help hint imports 2>&1 | head -n 1 | grep -qx "# Imports"); then
        say "ok    geng help"
    else
        say "FAIL  geng help: $(cd "$work" && "$geng" help hint imports 2>&1 | head -n 5)"
        failed=1
    fi

    dir=$(project node github.com/geng-language/node "$L/vendor/gren-lang/node/geng.toml" "")
    if (cd "$dir" && "$geng" make Main --output=hello >build.log 2>&1); then
        verdict "node runtime" "$(node "$dir/hello" 2>&1)"
    else
        verdict "node runtime" "build failed: $(tail -n 20 "$dir/build.log")"
    fi

    # examples/hello as it is shipped, its own geng.toml and all, as a reader
    # of README.md builds it (ffi.md §F9.8, Dgmk76)
    for cc in clang gcc; do
        command -v "$cc" >/dev/null || continue
        dir=$work/shipped
        cp -R "$here/examples/hello" "$dir"
        if (cd "$dir" && GENG_CC=$cc "$geng" make Main --output=hello >build.log 2>&1); then
            verdict "examples/hello as shipped, with $cc" "$("$dir/hello" 2>&1)"
        else
            verdict "examples/hello as shipped" "build failed: $(tail -n 20 "$dir/build.log")"
        fi
        break
    done

    for cc in clang gcc; do
        command -v "$cc" >/dev/null || { say "skip  native with $cc: none on PATH"; continue; }
        dir=$(project os github.com/geng-language/os "$L/packages/os/geng.toml" 'target = "native"')
        if (cd "$dir" && GENG_CC=$cc "$geng" make Main --output=hello >build.log 2>&1); then
            verdict "native with $cc ($($cc -dumpversion))" "$("$dir/hello" 2>&1)"
        else
            verdict "native with $cc" "build failed: $(tail -n 20 "$dir/build.log")"
        fi
    done
    [ "$failed" = 0 ] || exit 1
}

case ${1:-build} in
    build) build ;;
    install) install "${2:-}" ;;
    check) check "${2:-}" ;;
    *) fail "unknown step $1: build, install PREFIX or check PREFIX" ;;
esac
