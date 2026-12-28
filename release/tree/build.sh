#!/bin/sh
# Builds the Geng toolchain from this source tarball (README.md).
#
#   ./build.sh                  build the compiler
#   ./build.sh install PREFIX   install into PREFIX (PREFIX/bin/geng)
#   ./build.sh check PREFIX     build and run examples/hello with the install
#   ./build.sh dist OUTDIR      an install as OUTDIR/geng-VERSION-linux-ARCH.tar.xz
#
# Needs a C compiler: clang, gcc or cc on PATH, or GENG_CC. Nothing is
# downloaded, and no Geng is needed: compiler/c/ is the compiler's own C, as
# the compiler writes it for the sources here.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
version=$(cat "$here/VERSION")
C=$here/compiler

say() { printf 'build.sh: %s\n' "$*"; }
fail() { printf 'build.sh: %s\n' "$*" >&2; exit 1; }

build() {
    cc=${GENG_CC:-$(command -v clang || command -v gcc || command -v cc || true)}
    [ -n "$cc" ] || fail "no C compiler: clang, gcc or cc on PATH, or GENG_CC, is needed"
    cd "$C"
    rm -f app app.first app.new
    say "the compiler from its C, with $cc"
    GENG_CC=$cc sh c/compile.sh "$C/app.first"
    # The C is this compiler's own output for the sources here, so the program
    # it makes has to make itself from them, byte for byte (geng-lang
    # m4-self-host.md §SH90, Dnene233).
    say "the compiler again, from its sources, with itself"
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    (
        cd native
        for v in GENG_BIN GENG_HELP GENG_C_PARTS GENG_CFLAGS GENG_LDFLAGS; do unset "$v"; done
        GENG_CC=$cc GENG_STD=$here/std GENG_HOME=$work/home ../app.first make Main --output=../app.new
    ) || fail "the compiler made from compiler/c cannot build itself"
    cmp app.first app.new || fail "compiler/c is not the C of the sources here"
    rm app.first
    mv app.new app
    say "the compiler built itself, and is the same byte for byte"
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
    [ -x "$C/app" ] || fail "nothing built yet: run ./build.sh first"
    mkdir -p "$prefix/bin" "$prefix/lib/geng/bin"
    prefix=$(cd "$prefix" && pwd)
    L=$prefix/lib/geng
    # an install from before §SH90 had these in its place
    rm -f "$L/bin/geng-backend" "$L/bin/geng.js"
    cp "$C/app" "$L/bin/geng"
    # the symbols are a quarter of the program, and no user reads them
    if command -v strip >/dev/null; then strip "$L/bin/geng"; fi
    # The fingerprint of the core harness/refine.py proved, which geng
    # reads beside itself: without it every build checks core's goals again,
    # 1.85 s for a warm build of a two-module application against 0.50 s
    # (releasing.md §RL22.33, Dnene181).
    cp "$C/core-proved" "$L/bin/core-proved"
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
GENG_STD=${GENG_STD:-$L/std}
GENG_HELP=${GENG_HELP:-$L/help}
export GENG_STD GENG_HELP
exec "$L/bin/geng" "$@"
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
    # harness proved is beside the program (§RL22.33, Dnene181)
    if [ -f "$L/bin/core-proved" ] && cmp -s "$C/core-proved" "$L/bin/core-proved"; then
        say "ok    core-proved beside the program"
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
    if ! command -v node >/dev/null; then
        say "skip  node runtime: no node on PATH"
    elif (cd "$dir" && "$geng" make Main --output=hello >build.log 2>&1); then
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
