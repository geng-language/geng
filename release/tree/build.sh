#!/bin/sh
# Builds the Geng toolchain from this source tarball (README.md).
#
#   ./build.sh                  build the backend and the front end
#   ./build.sh install PREFIX   install into PREFIX (PREFIX/bin/geng)
#   ./build.sh check PREFIX     build and run examples/hello with the install
#   ./build.sh dist OUTDIR      an install as OUTDIR/geng-VERSION-linux-ARCH.tar.xz
#
# Needs GHC 9.10, cabal 3.12, Node 22 or later, and a C compiler (clang, gcc or
# cc on PATH, or GENG_CC) for native programs. Nothing is downloaded: the Haskell
# packages are in hackage/, and the front end's first build is
# compiler/bootstrap.js's.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
version=$(cat "$here/VERSION")
C=$here/compiler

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
    say "the front end, with Node $(node --version)"
    # A source tarball holds no stage 0, so the front end's first build is
    # bootstrap.js's (geng-lang m4-self-host.md §SH11, Dnene185).
    GENG_STAGE0=none ./build_front_end.sh
    say "the front end built itself, and agrees with its first build byte for byte"
}

# The standard library as a user's build reads it: each package's manifest and
# sources, with its license and notes, and none of its tests, examples,
# benchmarks or tools (releasing.md §RL22.3).
std_files() { # from, to
    for pkg in "$1"/std/*/; do
        name=$(basename "$pkg")
        mkdir -p "$2/std/$name"
        cp "$pkg/geng.toml" "$2/std/$name/"
        cp -R "$pkg/src" "$2/std/$name/src"
        for f in LICENSE README.md CHANGELOG.md; do
            if [ -f "$pkg/$f" ]; then cp "$pkg/$f" "$2/std/$name/"; fi
        done
    done
}

install() {
    prefix=${1:?install needs a PREFIX}
    [ -x "$C/geng" ] && [ -f "$C/app" ] || fail "nothing built yet: run ./build.sh first"
    mkdir -p "$prefix/bin" "$prefix/lib/geng/bin"
    prefix=$(cd "$prefix" && pwd)
    L=$prefix/lib/geng
    cp "$C/geng" "$L/bin/geng-backend"
    # the symbols are a quarter of the backend, and no user reads them
    if command -v strip >/dev/null; then strip "$L/bin/geng-backend"; fi
    # The fingerprint of the core harness/refine.py proved, which the backend
    # reads beside itself: without it every build checks core's goals again,
    # 1.85 s for a warm build of a two-module application against 0.50 s
    # (releasing.md §RL22.33, Dnene181).
    cp "$C/core-proved" "$L/bin/core-proved"
    cp "$C/app" "$L/bin/geng.js"
    cp "$here/VERSION" "$here/SOURCES" "$here/LICENSE" "$here/THIRD-PARTY-NOTICES.md" "$here/CHANGELOG.md" "$L/"
    # Vim's and a TextMate grammar's files for .geng, where an editor is told
    # to look (releasing.md §RL22.34, Dnene183)
    rm -rf "$prefix/share/geng/editors"
    mkdir -p "$prefix/share/geng/editors"
    cp -R "$here/tools/vim" "$here/tools/textmate" "$prefix/share/geng/editors/"
    # what Geng is built from, and their licences (releasing.md §RL22.25)
    rm -rf "$L/LICENSES"
    cp -R "$here/LICENSES" "$L/LICENSES"
    # the pages `geng help` reads (geng-lang geng-doc.md §DC19, Dgmk57)
    rm -rf "$L/help" "$L/std"
    cp -R "$C/help" "$L/help"
    std_files "$here" "$L"
    # The wrapper finds the install from where it is, through any link to it,
    # so a prefix may be moved or unpacked anywhere.
    cat >"$prefix/bin/geng" <<'EOF'
#!/bin/sh
# Geng: lib/geng/VERSION says which, and lib/geng/SOURCES what it was built from.
L=$(dirname "$(dirname "$(readlink -f "$0")")")/lib/geng
GENG_BIN=${GENG_BIN:-$L/bin/geng-backend}
GENG_STD=${GENG_STD:-$L/std}
GENG_HELP=${GENG_HELP:-$L/help}
export GENG_BIN GENG_STD GENG_HELP
exec node "$L/bin/geng.js" "$@"
EOF
    chmod +x "$prefix/bin/geng"
    say "installed $prefix/bin/geng, with $(ls "$L/std" | wc -l) standard packages"
}

# The binary tarball (releasing.md §RL22.3): an install in geng-VERSION/,
# checked where it was made, as OUTDIR/geng-VERSION-linux-ARCH.tar.xz.
dist() {
    out=${1:?dist needs an OUTDIR}
    mkdir -p "$out"
    out=$(cd "$out" && pwd)
    stage=$(mktemp -d)
    install "$stage/geng-$version"
    (check "$stage/geng-$version")
    case $(uname -m) in
        x86_64) arch=x64 ;;
        aarch64) arch=arm64 ;;
        *) arch=$(uname -m) ;;
    esac
    name=geng-$version-linux-$arch.tar.xz
    tar -C "$stage" --owner=0 --group=0 --numeric-owner -cJf "$out/$name" "geng-$version"
    rm -rf "$stage"
    say "made $out/$name, $(du -h "$out/$name" | cut -f1)"
}

check() {
    prefix=$(cd "${1:?check needs a PREFIX}" && pwd)
    L=$prefix/lib/geng
    geng=$prefix/bin/geng
    want="Hello from Geng, 42"
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    failed=0

    # The standard packages come with the toolchain (releasing.md §RL15), so a
    # manifest names none of them: a runtime is all it needs to say.
    project() { # runtime, more application keys
        dir=$work/$1-$(date +%s%N)
        mkdir -p "$dir"
        cp -R "$here/examples/hello/src" "$dir/"
        {
            echo "[application]"
            echo 'geng = "0.1.0 <= v"'
            echo "runtime = \"$1\""
            [ -n "$2" ] && echo "$2"
            echo
            echo "[dependencies]"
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

    # the notices and every licence they name travel with the install (§RL22.25)
    if [ -f "$L/THIRD-PARTY-NOTICES.md" ] && [ -f "$L/LICENSES/Boehm-GC.txt" ] &&
        [ -f "$L/LICENSES/haskell/base.txt" ] && [ -f "$L/std/core/LICENSE" ]; then
        say "ok    the notices: $(find "$L/LICENSES" -name '*.txt' | wc -l) licences"
    else
        say "FAIL  the notices: THIRD-PARTY-NOTICES.md or LICENSES/ is not in $L"
        failed=1
    fi

    # core is not proved again in every build: the record of the core the
    # harness proved is beside the backend (§RL22.33, Dnene181)
    if [ -f "$L/bin/core-proved" ] && cmp -s "$C/core-proved" "$L/bin/core-proved"; then
        say "ok    core-proved beside the backend"
    else
        say "FAIL  core-proved: $L/bin/core-proved is not the tree's compiler/core-proved"
        failed=1
    fi

    # the changelog and the editor files travel with the install (§RL22.34)
    if [ -f "$L/CHANGELOG.md" ] && [ -f "$prefix/share/geng/editors/vim/syntax/geng.vim" ] &&
        [ -f "$prefix/share/geng/editors/vim/ftdetect/geng.vim" ] &&
        [ -f "$prefix/share/geng/editors/textmate/geng.tmLanguage.json" ]; then
        say "ok    the changelog and the editor files"
    else
        say "FAIL  the changelog or the editor files are not in $prefix"
        failed=1
    fi

    # `geng help` reads its pages from the install, wherever it is run
    if (cd "$work" && "$geng" help hint imports 2>&1 | head -n 1 | grep -qx "# Imports"); then
        say "ok    geng help"
    else
        say "FAIL  geng help: $(cd "$work" && "$geng" help hint imports 2>&1 | head -n 5)"
        failed=1
    fi

    dir=$(project node "")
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
        dir=$(project os 'target = "native"')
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
    dist) dist "${2:-}" ;;
    *) fail "unknown step $1: build, install PREFIX, check PREFIX or dist OUTDIR" ;;
esac
