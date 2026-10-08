#!/usr/bin/env python3
"""A Python host for docs/m3-embed.md's prototypes (§EM14), through ctypes.

    pyhost.py DIR check         every export and status, callbacks into
                                Python, the heap afterwards
    pyhost.py DIR crashes N     N stacks exhausted while allocating
    pyhost.py DIR threads T N   T Python threads making N calls each
    pyhost.py DIR fork          multiprocessing's fork and spawn
    pyhost.py DIR faulthandler  Python's own SIGSEGV handler still runs
    pyhost.py DIR time          a call, a callback, and ctypes' own cost
    pyhost.py DIR two           libprobe and libprobe2 in one process

DIR holds libprobe.so (and for `two`, libprobe2.so), built by `embed.py` with
a glibc this Python's is at least as new as. It exits 1 on the first failure.
Run it with any interpreter: the survey ran the system's 3.12 and a 3.14.
"""

import ctypes
import gc
import os
import subprocess
import sys
import threading
import time
from ctypes import POINTER, byref, c_char_p, c_int, c_int32, c_size_t, c_uint64, c_void_p

OK, CRASH, INVALID_HANDLE, TYPE_ERROR, NOT_INITIALIZED, REENTRANT, BAD_UTF8, UNUSABLE = range(8)

CALLBACK = ctypes.CFUNCTYPE(c_int, c_void_p, c_int32, POINTER(c_int32))

failures = 0


def check(ok: bool, what: str) -> None:
    global failures
    if not ok:
        print("FAIL " + what)
        failures += 1


def load(path: str, prefix: str = "probe"):
    lib = ctypes.CDLL(path)

    def f(name, *args):
        fn = getattr(lib, f"{prefix}_{name}")
        fn.argtypes = list(args)
        fn.restype = c_int
        return fn

    i32p, hp = POINTER(c_int32), POINTER(c_uint64)
    p = type("Probe", (), {})()
    p.init = f("init")
    p.last_error = f("last_error", POINTER(c_char_p), POINTER(c_size_t))
    p.release = f("release", c_uint64)
    p.string_from_utf8 = f("string_from_utf8", c_char_p, c_size_t, hp)
    p.string_to_utf8 = f("string_to_utf8", c_uint64, POINTER(ctypes.POINTER(ctypes.c_uint8)), POINTER(c_size_t))
    p.collect = f("collect")
    for name in ["add1", "fib", "churn", "check", "deep", "deepAlloc", "fromTable"]:
        setattr(p, name, f(name, c_int32, i32p))
    p.build = f("build", c_int32, hp)
    p.lookup = f("lookup", c_uint64, c_int32, i32p)
    p.greet = f("greet", c_uint64, hp)
    p.fn_of_i32_i32 = f("fn_of_i32_i32", CALLBACK, c_void_p, hp)
    p.applyTwice = f("applyTwice", c_uint64, c_int32, i32p)
    return p


def call(fn, *args):
    """A call whose last argument is an out-parameter: (status, value)."""
    out = c_int32() if fn.argtypes[-1] is POINTER(c_int32) else c_uint64()
    status = fn(*args, byref(out))
    return status, out.value


def last_error(p) -> str:
    m, n = c_char_p(), c_size_t()
    p.last_error(byref(m), byref(n))
    return ctypes.string_at(m, n.value).decode()


def to_str(p, h) -> str:
    data, n = ctypes.POINTER(ctypes.c_uint8)(), c_size_t()
    if p.string_to_utf8(h, byref(data), byref(n)) != OK:
        return "<not a string>"
    return ctypes.string_at(data, n.value).decode()


def from_str(p, text: bytes):
    h = c_uint64()
    return p.string_from_utf8(text, len(text), byref(h)), h.value


def heap_ok(p, kept, after: str) -> None:
    check(call(p.lookup, kept, 777) == (OK, 1554), f"after {after}: lookup on the kept handle")
    check(call(p.fromTable, 500) == (OK, 1000), f"after {after}: fromTable")
    check(call(p.churn, 20000) == (OK, 4096), f"after {after}: churn")


def make_fn(p, py):
    """A Python function as a Geng closure, kept alive with its handle."""
    cb = CALLBACK(py)
    status, h = call(p.fn_of_i32_i32, cb, None)
    check(status == OK, "fn_of_i32_i32")
    make_fn.alive.append(cb)
    return h


make_fn.alive = []


def run_check(p) -> None:
    check(call(p.add1, 1)[0] == NOT_INITIALIZED, "a call before init")
    check(p.init() == OK, "init")
    check(call(p.add1, 41) == (OK, 42), "add1")
    check(call(p.fib, 25) == (OK, 75025), "fib")
    status, kept = call(p.build, 100000)
    check(status == OK, "build")
    check(p.collect() == OK, "collect")
    heap_ok(p, kept, "a collection")

    status, name = from_str(p, "Gilbert".encode())
    status, g = call(p.greet, name)
    check(status == OK and to_str(p, g) == "hello, Gilbert (7)", f"greet: {to_str(p, g)}")
    status, k = from_str(p, "길버트".encode())
    status, kg = call(p.greet, k)
    check(status == OK and to_str(p, kg).endswith(" (3)"), f"greet counts characters: {to_str(p, kg)}")
    check(from_str(p, b"\xc3\x28")[0] == BAD_UTF8, "a String that is not UTF-8")
    check(call(p.lookup, g, 1)[0] == TYPE_ERROR, "a String where a Dict is asked for")
    check(p.release(g) == OK and p.release(g) == INVALID_HANDLE, "release, twice")

    check(call(p.check, -1)[0] == CRASH and "check: a negative number" in last_error(p), "Debug.todo")
    check(call(p.check, 5) == (OK, 5), "a call after Debug.todo")
    check(call(p.deep, 2000000000)[0] == CRASH and "stack exhausted" in last_error(p), "the stack exhausted")
    check(call(p.deep, 100000)[0] == OK, "a deep call after it")
    check(call(p.deepAlloc, 100000000)[0] == CRASH, "the stack exhausted while allocating")
    heap_ok(p, kept, "the crashes")

    # Callbacks into Python, which run on the calling thread and its stack.
    caller = threading.get_ident()
    seen = []

    def triple(ctx, arg, out):
        seen.append(threading.get_ident())
        gc.collect()
        out[0] = arg * 3
        return OK

    check(call(p.applyTwice, make_fn(p, triple), 2) == (OK, 18), "applyTwice with a Python function")
    check(seen == [caller, caller], f"the callbacks ran on the caller's thread: {seen} against {caller}")

    def recursing(ctx, arg, out):
        def down(n):
            return 0 if n == 0 else 1 + down(n - 1)

        out[0] = down(900) + arg
        return OK

    check(call(p.applyTwice, make_fn(p, recursing), 0) == (OK, 1800), "a callback that recurses 900 deep in Python")
    check(call(p.applyTwice, make_fn(p, lambda ctx, arg, out: CRASH), 2)[0] == CRASH, "a callback that fails")

    inner = []

    def reentering(ctx, arg, out):
        inner.append(call(p.add1, arg)[0])
        out[0] = arg
        return OK

    check(call(p.applyTwice, make_fn(p, reentering), 2)[0] == OK and inner == [REENTRANT, REENTRANT], f"a call from a callback: {inner}")

    # A Python exception in a callback: ctypes prints it and returns 0,
    # which is GENG_OK, with the answer never written (§EM14).
    def raising(ctx, arg, out):
        raise ValueError("raised in a callback")

    raised = call(p.applyTwice, make_fn(p, raising), 2)
    print(f"check: a callback that raises answers {raised}")
    heap_ok(p, kept, "the callbacks")
    print(f"check: {'FAIL' if failures else 'ok'}, {failures} failed")


def run_crashes(p, n: int) -> None:
    p.init()
    _, kept = call(p.build, 100000)
    for i in range(n):
        status = call(p.deepAlloc, 100000000 + i * 997)[0]
        check(status == CRASH, f"round {i}: status {status} ({last_error(p)})")
        heap_ok(p, kept, f"round {i}")
        if failures:
            break
    print(f"crashes: {'FAIL' if failures else 'ok'}, {n} rounds, {failures} failed")


def run_threads(p, t: int, n: int) -> None:
    p.init()
    _, kept = call(p.build, 100000)
    triple = make_fn(p, lambda ctx, arg, out: (out.__setitem__(0, arg * 3), OK)[1])
    bad = [0] * t

    def work(k):
        for i in range(n):
            if call(p.add1, i) != (OK, i + 1):
                bad[k] += 1
            if i % 100 == 0 and call(p.lookup, kept, k + 1) != (OK, 2 * (k + 1)):
                bad[k] += 1
            if i % 100 == 0 and call(p.applyTwice, triple, i) != (OK, 9 * i):
                bad[k] += 1
            if i % 1000 == 0 and call(p.churn, 5000) != (OK, 4096):
                bad[k] += 1

    start = time.monotonic()
    threads = [threading.Thread(target=work, args=(k,)) for k in range(t)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    took = time.monotonic() - start
    heap_ok(p, kept, "the threads")
    check(sum(bad) == 0, f"{sum(bad)} bad answers")
    print(f"threads: {'FAIL' if failures else 'ok'}, {t} threads x {n} calls, {sum(bad)} bad, {took:.3f} s")


def child_work(directory: str) -> int:
    p = load(os.path.join(directory, "libprobe.so"))
    p.init()
    return call(p.churn, 100000)[1]


def run_fork(p, directory: str) -> None:
    import multiprocessing

    p.init()
    _, kept = call(p.build, 1000)
    for method in ["fork", "spawn"]:
        ctx = multiprocessing.get_context(method)
        with ctx.Pool(2) as pool:
            result = pool.map_async(child_work, [directory] * 4)
            try:
                answers = result.get(timeout=20)
                print(f"fork: {method}: the children answered {answers}")
                check(answers == [4096] * 4, f"{method}: the children's answers")
            except multiprocessing.TimeoutError:
                print(f"fork: {method}: the children never answered")
                check(False, f"{method}: the children never answered")
    check(call(p.lookup, kept, 7) == (OK, 14), "the parent after its children")


def run_faulthandler(directory: str) -> None:
    """A fault in Python's own code, after init: Python's faulthandler,
    which the library's handler hands it to, still reports it."""
    code = (
        "import ctypes, sys; sys.path.insert(0, %r); import pyhost; "
        "p = pyhost.load(%r); p.init(); ctypes.string_at(0)"
    ) % (os.path.dirname(os.path.abspath(__file__)), os.path.join(directory, "libprobe.so"))
    done = subprocess.run([sys.executable, "-X", "faulthandler", "-c", code], capture_output=True, text=True, timeout=60)
    reported = "Fatal Python error: Segmentation fault" in done.stderr
    print(f"faulthandler: exit {done.returncode}, Python's report {'printed' if reported else 'missing'}")
    check(reported and done.returncode == -11, "faulthandler after init")


def run_time(p) -> None:
    p.init()
    libc = ctypes.CDLL(None)
    labs = libc.labs
    labs.argtypes, labs.restype = [ctypes.c_long], ctypes.c_long
    n = 1000000
    start = time.perf_counter()
    for i in range(n):
        labs(i)
    base = (time.perf_counter() - start) / n * 1e9
    out = c_int32()
    add1 = p.add1
    start = time.perf_counter()
    for i in range(n):
        add1(i, byref(out))
    each = (time.perf_counter() - start) / n * 1e9
    print(f"time: ctypes calling libc's labs {base:.0f} ns, add1 {each:.0f} ns a call")
    f = make_fn(p, lambda ctx, arg, out: (out.__setitem__(0, arg * 3), OK)[1])
    n = 200000
    applyTwice = p.applyTwice
    start = time.perf_counter()
    for i in range(n):
        applyTwice(f, 1, byref(out))
    print(f"time: applyTwice with a Python function {(time.perf_counter() - start) / n * 1e9:.0f} ns a call")


def run_two(directory: str) -> None:
    one = load(os.path.join(directory, "libprobe.so"))
    two = load(os.path.join(directory, "libprobe2.so"), "probe2")
    one.init()
    two.init()
    bad = []

    def work(p):
        _, kept = call(p.build, 50000)
        n = 0
        for i in range(2000):
            n += call(p.add1, i) != (OK, i + 1)
            if i % 50 == 0:
                n += call(p.churn, 20000) != (OK, 4096)
                n += call(p.deepAlloc, 100000000)[0] != CRASH
            n += call(p.lookup, kept, 7) != (OK, 14)
        bad.append(n)

    threads = [threading.Thread(target=work, args=(p,)) for p in [one, two] * 3]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    check(sum(bad) == 0, f"{sum(bad)} bad answers")
    print(f"two libraries: {'FAIL' if failures else 'ok'}, {sum(bad)} bad")


def main() -> None:
    directory, cmd = sys.argv[1], sys.argv[2]
    print(f"python {sys.version.split()[0]}")
    if cmd == "faulthandler":
        run_faulthandler(directory)
    elif cmd == "two":
        run_two(directory)
    else:
        p = load(os.path.join(directory, "libprobe.so"))
        if cmd == "check":
            run_check(p)
        elif cmd == "crashes":
            run_crashes(p, int(sys.argv[3]))
        elif cmd == "threads":
            run_threads(p, int(sys.argv[3]), int(sys.argv[4]))
        elif cmd == "fork":
            run_fork(p, directory)
        elif cmd == "time":
            run_time(p)
        else:
            sys.exit(__doc__)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
