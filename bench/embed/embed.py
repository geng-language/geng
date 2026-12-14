#!/usr/bin/env python3
"""The prototypes of docs/m3-embed.md: a native Geng program's C, kept by
`geng make`, compiled again as a shared library a host loads.

    ./embed.py build               lib/ built natively, its C kept, in
                                   .harness-work/embed/lib
    ./embed.py so MODE [FLAG...]   the library, host.c and gohost/ against it,
                                   in .harness-work/embed/MODE[-FLAGS]/
    ./embed.py two MODE [FLAG...]  two libraries, libprobe and libprobe2, and
                                   host2.c against both (§EM8)
    ./embed.py generated [system]  generated/'s module built by `geng make` as
                                   the library `gen`, with nothing written by
                                   hand, and generated/host.c and
                                   generated/gohost/ against its header, in
                                   .harness-work/embed/generated[-system]
                                   (§EM17)

MODE is `thread` (each call handed to a thread the library owns), `switch`
(each call run on a stack the library owns, on the caller's thread) or
`direct` (no boundary but the lock and the jump: the cost floor), §EM4; or
`runtime`, which is none of the prototypes: internal/c-backend/runtime's own
boundary (geng_embed.c, built with GENG_LIBRARY) and internal/c-backend/boehm's
Boehm, with geng.c unedited (§EM16). Of the FLAGs it takes `system`,
`noreserve`, which builds it with GENG_EMBED_RESERVE=0, and `stress`, with
GENG_GC_STRESS=1000 as run.py's geng-c-gc builds a program.
FLAGs are runtime choices the survey measures one against another:

    asm         `switch` by fifteen instructions of x86-64, not ucontext
    spin        `thread`'s handoff spins before it sleeps
    privategc   Boehm built single-threaded into the library (§EM10)
    system      the system's compiler and glibc, not devbox's, so that the
                system's Python can load it; needs `privategc` (§EM14)
    nostatics   the nursery's statics as `geng.c` finds them, the first ELF
                object's, which in a library is the host's (§EM3)
    noreserve   no stack kept back for the runtime's slow path (§EM6)
    default     every symbol visible, as `geng.c` is compiled for an
                executable (§EM8)

The library is lib/'s program with its `main` renamed, `exports.c`
compiled into the same unit, and `geng.c` copied with the edits `edit` makes,
each one a change the embedding runtime needs and the survey names.

GENG_EMBED_STACK sets the library's stack in bytes, 1 GiB unless it is set:
the crash tests run at 16 MiB, since a recursion that allocates on every frame
takes minutes to fill 1 GiB (§EM6)."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
sys.path.insert(0, str(REPO / "bench" / "sweep"))
import run  # noqa: E402
import sweep  # noqa: E402

WORK = REPO / ".harness-work" / "embed"
LIB = WORK / "lib"
RUNTIME = REPO / "internal" / "c-backend" / "runtime"


def sh(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    capped = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=6G", "-p", "MemorySwapMax=0", "--"]
    done = subprocess.run(capped + cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"{' '.join(cmd[:3])}... failed:\n{done.stdout}{done.stderr}")


def build() -> None:
    shutil.rmtree(LIB, ignore_errors=True)
    LIB.mkdir(parents=True)
    shutil.copytree(HERE / "lib" / "src", LIB / "src")
    name, text = run.TARGETS["geng-c"].manifest()
    (LIB / name).write_text(text)
    sh(run.TARGETS["geng-c"].gren() + ["make", "Main", "--output=program", "--debug-info"], LIB, sweep.native_env(LIB / "cc.log"))


# Each edit is (the flag that leaves it out, what geng.c says, what the
# embedding runtime says instead). `embed_rt.c` is included before the
# runtime's own code, and declares what it uses of it.
EDITS: list[tuple[str | None, str, str]] = [
    (None, "#include <unistd.h>\n", "#include <unistd.h>\n\n#include \"embed_rt.c\"\n"),
    # §EM3: the nursery scans the writable segments of the object holding the
    # runtime, not of the first object, which is the host executable.
    (
        "nostatics",
        "static int program_statics(struct dl_phdr_info *info, size_t size, void *data) {\n    (void) size, (void) data;\n",
        "static int program_statics(struct dl_phdr_info *info, size_t size, void *data) {\n    (void) size;\n"
        "    int ours = 0;\n"
        "    for (int i = 0; i < info->dlpi_phnum; i++) {\n"
        "        const ElfW(Phdr) *ph = &info->dlpi_phdr[i];\n"
        "        uintptr_t low = info->dlpi_addr + ph->p_vaddr;\n"
        "        if (ph->p_type == PT_LOAD && (uintptr_t) data >= low && (uintptr_t) data < low + ph->p_memsz) ours = 1;\n"
        "    }\n"
        "    if (!ours) return 0;\n",
    ),
    ("nostatics", "dl_iterate_phdr(program_statics, NULL);", "dl_iterate_phdr(program_statics, (void *) &geng_nursery_next);"),
    # §EM5: the handle table is a root of both collections.
    (
        None,
        "    N.remembered_next.count = 0;\n    for (size_t i = 0; i < N.remembered.count; i++) {",
        "    embed_minor_roots();\n    N.remembered_next.count = 0;\n    for (size_t i = 0; i < N.remembered.count; i++) {",
    ),
    (None, "    if (pushed_before) pushed_before();\n", "    if (pushed_before) pushed_before();\n    embed_push_roots();\n"),
    # §EM6: the runtime's slow path, where both collections start, is marked,
    # so that a crash inside it is known to have left the heap half done, and
    # is not begun with too little stack left to finish.
    (
        None,
        "void *geng_alloc_slow(size_t bytes, geng_header header, int atomic) {\n#ifdef GENG_GC_STRESS",
        "static void *alloc_slow(size_t bytes, geng_header header, int atomic);\n"
        "void *geng_alloc_slow(size_t bytes, geng_header header, int atomic) {\n"
        "    embed_reserve_check();\n"
        "    embed_in_runtime++;\n"
        "    void *it = alloc_slow(bytes, header, atomic);\n"
        "    embed_in_runtime--;\n"
        "    return it;\n"
        "}\n"
        "static void *alloc_slow(size_t bytes, geng_header header, int atomic) {\n#ifdef GENG_GC_STRESS",
    ),
    # D21: a crash goes back to the boundary.
    (None, "_Noreturn void geng_crash(const char *message) {\n", "_Noreturn void geng_crash(const char *message) {\n    embed_crash(\"\", message, (int) strlen(message));\n"),
    (
        None,
        "    geng_bytes *text = message;\n    fflush(stdout);\n    fprintf(stderr, \"Error: %s\\n\\n%.*s\\n\", where, (int) text->length, text->data);",
        "    geng_bytes *text = message;\n    embed_crash(where, (const char *) text->data, (int) text->length);\n"
        "    fflush(stdout);\n    fprintf(stderr, \"Error: %s\\n\\n%.*s\\n\", where, (int) text->length, text->data);",
    ),
]


# §EM10: Boehm built single-threaded into the library, where `geng.c` asks
# the shared, threaded one for its program thread.
PRIVATE_GC_EDITS = [
    ("#define GC_THREADS\n", ""),
    ("GC_pthread_create(", "pthread_create("),
    ("GC_pthread_join(", "pthread_join("),
    ("    GC_set_markers_count(1);\n", ""),
]

BOEHM_URL = "https://github.com/ivmai/bdwgc/releases/download/v8.2.12/gc-8.2.12.tar.gz"
BOEHM_SHA256 = "42e5194ad06ab6ffb806c83eb99c03462b495d979cda782f3c72c08af833cd4e"
BOEHM = WORK / "boehm" / "gc-8.2.12"


def boehm_source() -> None:
    """The release devbox's Boehm is built from, fetched once and checked."""
    if (BOEHM / "extra" / "gc.c").exists():
        return
    import hashlib
    import tarfile
    import urllib.request

    (WORK / "boehm").mkdir(parents=True, exist_ok=True)
    archive = WORK / "boehm" / "gc-8.2.12.tar.gz"
    urllib.request.urlretrieve(BOEHM_URL, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != BOEHM_SHA256:
        sys.exit(f"{archive} is not the release it should be")
    with tarfile.open(archive) as t:
        t.extractall(WORK / "boehm", filter="data")


SYSTEM_CC = os.environ.get("GENG_EMBED_SYSTEM_CC", "/usr/bin/gcc")


def toolchain(flags: set[str]) -> tuple[str, dict[str, str]]:
    """The C compiler and its environment: devbox's clang, whose glibc is
    2.42, or with `system` the system's compiler and glibc, which a host
    built the ordinary way can load (§EM9, §EM14)."""
    if "system" in flags:
        return SYSTEM_CC, dict(os.environ)
    return str(run.devbox_bin() / "clang"), {**os.environ, **run.c_env()}


def private_gc(out: Path, flags: set[str]) -> Path:
    """Boehm 8.2.12's one-file build, single-threaded, every symbol hidden."""
    boehm_source()
    cc, env = toolchain(flags)
    sh([cc, "-c", "-O2", "-fPIC", "-fvisibility=hidden", "-I", str(BOEHM / "include"), "-o", "gc.o", str(BOEHM / "extra" / "gc.c")], out, env)
    return out / "gc.o"


def boehm_includes() -> Path:
    """The release's headers as `<gc/...>`, which is how the runtime names
    them, where the release keeps them in `include/` itself."""
    boehm_source()
    inc = WORK / "boehm" / "inc"
    inc.mkdir(exist_ok=True)
    if not (inc / "gc").exists():
        (inc / "gc").symlink_to(BOEHM / "include")
    return inc


def edit(source: str, flags: set[str]) -> str:
    if "privategc" in flags:
        for old, new in PRIVATE_GC_EDITS:
            if source.count(old) != 1:
                sys.exit(f"geng.c no longer says, once: {old!r}")
            source = source.replace(old, new)
    for flag, old, new in EDITS:
        if flag in flags:
            continue
        if source.count(old) != 1:
            sys.exit(f"geng.c no longer says, once: {old[:60]!r}")
        source = source.replace(old, new)
    return source


BOEHM_VENDORED = REPO / "internal" / "c-backend" / "boehm"


def vendored_gc(out: Path, flags: set[str]) -> Path:
    """internal/c-backend/boehm's one unit, as `geng make` will build it."""
    cc, env = toolchain(flags)
    sh([cc, "-c", "-O2", "-fPIC", "-fvisibility=hidden", "-I", str(BOEHM_VENDORED / "include" / "gc"), "-o", "gc.o", str(BOEHM_VENDORED / "geng_gc.c")], out, env)
    return out / "gc.o"


def runtime_so(flags: set[str]) -> Path:
    """The library from the runtime as it is, with no edit: geng_embed.c's
    boundary, under the prefix `probe` or `probe2`."""
    if flags - {"system", "noreserve", "stress", "probe2"}:
        sys.exit("`runtime` takes `system`, `noreserve` and `stress`")
    name = "-".join(["runtime", *sorted(flags - {"probe2"})]) + ("-probe2" if "probe2" in flags else "")
    out = WORK / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    shutil.copy(LIB / "program.native-build" / "program.c", out / "program.c")
    for f in ["geng.h", "geng_prim.h", "geng.c", "geng_rt.c", "geng_embed.h", "geng_embed.c"]:
        shutil.copy(RUNTIME / f, out / f)
    for f in ["exports.c", "probe.h"]:
        shutil.copy(HERE / f, out / f)
    # lib/ is an `os` program whose `main` calls geng_main, which a library's
    # runtime has not got: a host build has no `main` (D622).
    (out / "unit.c").write_text(
        '#define main geng_program_main\n#include "program.c"\n#undef main\n#include "exports.c"\n'
        "int geng_main(int argc, char **argv, int (*entry)(int argc, char **argv)) { (void) argc, (void) argv, (void) entry; return 1; }\n"
    )
    prefix = "probe2" if "probe2" in flags else "probe"
    cc, env = toolchain(flags)
    args = (LIB / "cc.log").read_text().split("\0")[:-1]
    # The build's own flags and its packages' externs, less its runtime, its
    # output and its Boehm, which was nix's.
    keep = []
    skip = False
    for a in args:
        if skip:
            skip = False
            continue
        if a in ("-o", "-I"):
            skip = True
            continue
        if a.startswith("program.native-build") or a == "-lgc" or "/nix/store/" in a or a.startswith("-ffile-prefix-map"):
            continue
        keep.append(a)
    gc = vendored_gc(out, flags)
    library = f"lib{prefix}.so"
    sh([cc, *keep, "-fPIC", "-shared", "-fvisibility=hidden", "-Wl,-z,nodelete", f"-DGENG_LIBRARY={prefix}", "-DGENG_EMBED_PROBES", *(["-DGENG_EMBED_RESERVE=0"] if "noreserve" in flags else []),
        *(["-DGENG_GC_STRESS=1000"] if "stress" in flags else []),
        "-I", ".", "-I", str(BOEHM_VENDORED / "include" / "gc"), "-I", str(BOEHM_VENDORED / "include"),
        "-o", library, "unit.c", "geng.c", "geng_rt.c", "geng_embed.c", str(gc)], out, env)
    return out / library


def so(mode: str, flags: set[str]) -> Path:
    if mode == "runtime":
        return runtime_so(flags)
    name = "-".join([mode, *sorted(flags)])
    out = WORK / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    built = LIB / "program.native-build"
    for f in ["geng.h", "geng_prim.h", "geng_rt.c", "program.c"]:
        shutil.copy(built / f, out / f)
    (out / "geng.c").write_text(edit((built / "geng.c").read_text(), flags))
    for f in ["embed_rt.c", "exports.c", "geng_embed.h", "probe.h"]:
        shutil.copy(HERE / f, out / f)
    (out / "unit.c").write_text('#define main geng_program_main\n#include "program.c"\n#undef main\n#include "exports.c"\n')
    args = (LIB / "cc.log").read_text().split("\0")[:-1]
    cc, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a == "-o":
            skip = True
            continue
        if a == "program.native-build/program.c":
            a = "unit.c"
        elif a.startswith("program.native-build/"):
            a = a[len("program.native-build/") :]
        elif a == "program.native-build":
            a = "."
        cc.append(a)
    if "system" in flags:
        if "privategc" not in flags:
            sys.exit("`system` needs `privategc`: there is no Boehm for the system's glibc")
        # Nothing of nix's: its Boehm's headers, library and rpath.
        cc = [a for a in cc if "/nix/store/" not in a]
    if "privategc" in flags:
        cc = [a for a in cc if a != "-lgc"] + ["-I", str(boehm_includes()), "-I", str(BOEHM / "include"), str(private_gc(out, flags))]
    defines = [f"-DEMBED_MODE_{mode.upper()}"] + [f"-DEMBED_{f.upper()}" for f in sorted(flags - {"probe2", "system"})]
    library = "libprobe.so"
    if "probe2" in flags:
        defines.append("-DEMBED_PREFIX=probe2")
        library = "libprobe2.so"
    visibility = [] if "default" in flags else ["-fvisibility=hidden"]
    compiler, env = toolchain(flags)
    sh([compiler, "-fPIC", "-shared", *visibility, *defines, "-o", library, *cc], out, env)
    return out / library


def host(where: Path, flags: set[str]) -> None:
    """host.c against the library in `where`, by the library's compiler, so
    that both are against one glibc (§EM9)."""
    cc, env = toolchain(flags)
    sh([cc, "-O2", "-I", str(HERE), "-o", "host", str(HERE / "host.c"), "-L.", "-lprobe", "-Wl,-rpath,$ORIGIN", "-lpthread"], where, env)


def gohost(where: Path, flags: set[str]) -> None:
    """gohost/ against the library in `where`, cgo through the library's
    compiler for host()'s reason."""
    cc, env = toolchain(flags)
    env = {
        **env,
        "CC": cc,
        "CGO_LDFLAGS": f"-L{where} -Wl,-rpath,{where}",
        "GOFLAGS": "-mod=mod",
    }
    sh(["go", "build", "-o", str(where / "gohost"), "."], HERE / "gohost", env)


def generated(flags: set[str]) -> Path:
    """generated/src/Lib.geng as a `host` library, built by `geng make` with
    the compiler `toolchain` names, and the C and Go hosts against the header
    it writes."""
    if flags - {"system"}:
        sys.exit("`generated` takes `system`")
    out = WORK / "-".join(["generated", *sorted(flags)])
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(HERE / "generated" / "src", out / "src")
    target = run.TARGETS["geng-c"]
    name, text = target.manifest(application={"target": "native", "runtime": "host"})
    (out / name).write_text(text)
    cc, env = toolchain(flags)
    # No GENG_CFLAGS: run.c_env()'s are UBSan's, and a library carries its own
    # Boehm, so it needs no flags to find one.
    env = {**env, **target.env(), "GENG_CC": cc, "GENG_CFLAGS": ""}
    env.pop("GENG_MONO_STRICT", None)
    sh(target.gren() + ["make", "Lib", "--output=libgen.so"], out, env)
    sh([cc, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I.", "-o", "host", str(HERE / "generated" / "host.c"), "-L.", "-lgen", "-Wl,-rpath,$ORIGIN"], out, env)
    goenv = {**env, "CC": cc, "CGO_CFLAGS": f"-I{out}", "CGO_LDFLAGS": f"-L{out} -Wl,-rpath,{out}", "GOFLAGS": "-mod=mod"}
    sh(["go", "build", "-o", str(out / "gohost"), "."], HERE / "generated" / "gohost", goenv)
    return out


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "build":
        build()
    elif cmd == "so":
        flags = set(sys.argv[3:])
        built = so(sys.argv[2], flags)
        if "probe2" not in flags:
            host(built.parent, flags)
            gohost(built.parent, flags)
        print(built.parent)
    elif cmd == "two":
        # Both libraries of one mode and flags, and host2.c against them.
        mode, flags = sys.argv[2], set(sys.argv[3:])
        one, two = so(mode, flags), so(mode, flags | {"probe2"})
        out = WORK / ("two-" + "-".join([mode, *sorted(flags)]))
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        shutil.copy(one, out)
        shutil.copy(two, out)
        cc, env = toolchain(flags)
        sh([cc, "-O2", "-I", str(HERE), "-o", "host2", str(HERE / "host2.c"), "-L.", "-lprobe", "-lprobe2", "-Wl,-rpath,$ORIGIN", "-lpthread"], out, env)
        print(out)
    elif cmd == "generated":
        print(generated(set(sys.argv[2:])))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
