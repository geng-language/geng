#!/usr/bin/env python3
"""A Python host for the generated library (docs/m3-embed.md §EM17, §EM18),
through ctypes, with its signatures read from the header `geng make` wrote,
as a binding generator would.

    pyhost.py DIR check          host.c's checks, from Python
    pyhost.py DIR raises         a callback that raises a Python exception,
                                 and the status it answers
    pyhost.py DIR answers        a callback answering a handle of the wrong
                                 type, a released one, or none
    pyhost.py DIR borrow T N     T threads: borrow a String's bytes, let the
                                 others call, then read them (D635)
    pyhost.py DIR hoard N WAY    N answers of greet, released, kept, or kept
                                 and their bytes lent (WAY: release, keep,
                                 lend)
    pyhost.py DIR finalizers N   handles released by __del__, from inside
                                 host functions and from other threads
    pyhost.py DIR forkthreads N  os.fork N times while other threads call, and
                                 once while a call waits in a host function

DIR holds libgen.so and gen.h from `embed.py generated system`. It exits 1 on
the first failure.
"""

import ctypes
import gc
import os
import re
import signal
import sys
import threading
import time
from ctypes import POINTER, byref, c_bool, c_char_p, c_double, c_float, c_int32, c_int64, c_size_t, c_uint8, c_uint32, c_uint64, c_void_p
from pathlib import Path

OK, CRASH, INVALID_HANDLE, TYPE_ERROR, NOT_INITIALIZED, REENTRANT, BAD_UTF8, UNUSABLE = range(8)
NAMES = ["OK", "CRASH", "INVALID_HANDLE", "TYPE_ERROR", "NOT_INITIALIZED", "REENTRANT", "BAD_UTF8", "UNUSABLE"]

C_TYPES = {
    "int32_t": c_int32, "uint32_t": c_uint32, "int64_t": c_int64, "uint64_t": c_uint64,
    "double": c_double, "float": c_float, "bool": c_bool, "geng_handle": c_uint64,
    "size_t": c_size_t, "char *": c_char_p, "void": None, "uint8_t": c_uint8,
}

failures = 0


def check(ok: bool, what: str) -> None:
    global failures
    if not ok:
        print("FAIL " + what, flush=True)
        failures += 1


def c_type(text: str, typedefs: dict):
    text = text.replace("const ", "").strip()
    stars = text.count("*")
    base = text.replace("*", "").strip()
    if base == "char":
        base, stars = "char *", stars - 1
    t = typedefs.get(base, C_TYPES.get(base, "?"))
    if t == "?":
        raise SystemExit(f"pyhost: no ctypes type for {text!r}")
    for _ in range(stars):
        t = c_void_p if t is None else POINTER(t)
    return t


def load(directory: str):
    """Every function gen.h declares, typed from its declaration."""
    header = (Path(directory) / "gen.h").read_text()
    lib = ctypes.CDLL(str(Path(directory) / "libgen.so"))
    typedefs = {}
    for name in re.findall(r"typedef int32_t (gen_\w+);", header):
        typedefs[name] = c_int32
    callbacks = {}
    for ret, name, params in re.findall(r"typedef (\w+) \(\*(gen_\w+)\)\(([^)]*)\);", header):
        args = [c_type(p, typedefs) for p in split_params(params)]
        callbacks[name] = ctypes.CFUNCTYPE(c_int32, *args)
        typedefs[name] = callbacks[name]
    g = type("Gen", (), {})()
    g.callbacks = callbacks
    for ret, name, params in re.findall(r"^(geng_status) (gen_\w+)\(([^)]*)\);", header, re.M):
        fn = getattr(lib, name)
        # Bytes handed in are a Python bytes; bytes lent out stay a pointer.
        fn.argtypes = [c_char_p if p == "const uint8_t *" else c_type(p, typedefs) for p in split_params(params)]
        fn.restype = c_int32
        setattr(g, name[len("gen_"):], fn)
    g.lib = lib
    return g


def split_params(params: str) -> list[str]:
    """The type of each parameter: `int32_t a0` is `int32_t`, `const uint8_t **bytes` is `uint8_t **`."""
    out = []
    for p in params.split(","):
        p = p.strip()
        if p in ("", "void"):
            continue
        m = re.match(r"(.*?)(\**)\s*(\w+)$", p)
        out.append((m.group(1).strip() + " " + m.group(2)).strip() if m else p)
    return out


def call(fn, *args):
    """(status, answer) for a function whose last parameter is its answer."""
    out_type = fn.argtypes[-1]._type_
    out = out_type()
    return fn(*args, byref(out)), out.value


def last_error(g) -> str:
    m, n = c_char_p(), c_size_t()
    g.last_error(byref(m), byref(n))
    return ctypes.string_at(m, n.value).decode(errors="replace")


def string(g, text: str) -> int:
    b = text.encode()
    status, h = call(g.string_from_utf8, b, len(b))
    check(status == OK, f"string_from_utf8 {text!r}: {NAMES[status]}")
    return h


def borrow(g, h):
    """The bytes string_to_utf8 lends: (status, pointer, length)."""
    data, n = POINTER(c_uint8)(), c_size_t()
    status = g.string_to_utf8(h, byref(data), byref(n))
    return status, data, n.value


def text_of(g, h):
    status, data, n = borrow(g, h)
    return ctypes.string_at(data, n).decode() if status == OK else NAMES[status]


alive = []


def fn(g, kind: str, py):
    """A Python function as a host function of type `kind`, kept alive."""
    cb = g.callbacks[f"gen_{kind}"](py)
    alive.append(cb)
    status, h = call(getattr(g, f"{kind}_new"), cb, None)
    check(status == OK, f"{kind}_new")
    return h


def run_check(g) -> None:
    check(call(g.add1, 1)[0] == NOT_INITIALIZED, "a call before init")
    check(g.init() == OK, "init")
    check(call(g.add1, 41) == (OK, 42), "add1")
    check(call(g.fib, 20) == (OK, 6765), "fib")
    check(call(g.plus, 2, 3) == (OK, 5), "plus")
    name = string(g, "Python")
    status, greeting = call(g.greet, name)
    check(status == OK and text_of(g, greeting) == "Hello, Python!", "greet")
    hangul = string(g, "한국어")
    check(text_of(g, call(g.greet, hangul)[1]) == "Hello, 한국어!", "greet in Hangul")
    check(call(g.string_from_utf8, b"\xff\xfe", 2)[0] == BAD_UTF8, "bytes that are not UTF-8")

    calls = []

    def times3(ctx, n, out):
        calls.append(threading.get_ident())
        out[0] = n * 3
        return OK

    f = fn(g, "fn1_Int_Int", times3)
    check(call(g.applyTwice, f, 5) == (OK, 45) and calls == [threading.get_ident()] * 2, "applyTwice, on the caller's thread")
    bad = fn(g, "fn1_Int_Int", lambda ctx, n, out: CRASH)
    check(call(g.applyTwice, bad, 5)[0] == CRASH, "a failing host function crashes the call")
    check("Int -> Int failed" in last_error(g), "last_error after a host function failed: " + last_error(g))

    def reenters(ctx, n, out):
        out[0] = -7 if call(g.add1, n)[0] == REENTRANT else -1
        return OK

    check(call(g.applyTwice, fn(g, "fn1_Int_Int", reenters), 5) == (OK, -7), "a call from a host function is REENTRANT")

    def collects(ctx, n, out):
        gc.collect()
        out[0] = n + 1
        return OK

    check(call(g.applyTwice, fn(g, "fn1_Int_Int", collects), 5) == (OK, 7), "gc.collect() inside a host function")

    status, table = call(g.table)
    check(status == OK, "table")
    status, answer = call(g.lookup, table, 31)
    check(status == OK and call(g.Maybe_Int_Just_0, answer) == (OK, 961), "lookup 31")
    check(g.release(answer) == OK and g.release(answer) == INVALID_HANDLE, "release, twice")
    check(call(g.lookup, name, 3)[0] == TYPE_ERROR, "a String where a Dict is asked for")
    check(call(g.applyTwice, table, 3)[0] == TYPE_ERROR, "a Dict where a function is asked for")
    check(call(g.isEven, 4) == (OK, True) and call(g.isEven, 5) == (OK, False), "isEven")
    check([call(g.compareInts, a, 2)[1] for a in (1, 2, 3)] == [0, 1, 2], "compareInts")
    check(call(g.widen, 4000000000, 1 << 40) == (OK, 4000000000.0 + 1099511627776.0), "widen")
    check(call(g.scale, 1.5, ord("x")) == (OK, 1.5), "scale")
    check(call(g.next, 2) == (OK, 0) and call(g.next, 3)[0] == TYPE_ERROR, "next")
    check(call(g.area, call(g.circle, 2.0)[1]) == (OK, 12.0), "circle")
    check(call(g.unitIn) == (OK, 7) and g.unitOut(3) == OK, "the empty record")
    check(call(g.countIf, fn(g, "fn1_Int_Bool", lambda ctx, n, out: (out.__setitem__(0, n % 2 == 1), OK)[1]), 9) == (OK, 5), "countIf")

    point = call(g.Point_new, 7, 1.5)[1]
    check(call(g.Point_x, point) == (OK, 7) and call(g.Point_y, point) == (OK, 1.5), "Point_new and its readers")
    pair = call(g.Pair_String_new, string(g, "one"), string(g, "two"))[1]
    check(text_of(g, call(g.Pair_String_first, call(g.swap, pair)[1])[1]) == "two", "swap")
    item = call(g.item, 4)[1]
    check(call(g.Item_tag, item) == (OK, 0) and text_of(g, call(g.Item_Named_label, item)[1]) == "item 4", "item 4 is Named")
    check(call(g.Item_Plain_0, item)[0] == TYPE_ERROR, "Plain's field of a Named")

    ops = call(g.ops, 5)[1]
    add = call(g.rec3_add_fn1_Int_Int_name_String_twice_Maybe_fn1_Int_Int_add, ops)[1]
    check(call(g.fn1_Int_Int_call, add, 10) == (OK, 15), "a record's function, called")
    calls.clear()
    check(call(g.fn1_Int_Int_call, f, 4) == (OK, 12) and len(calls) == 1, "a host function, called through the caller")

    counted = []

    def count_bytes(ctx, s, out):
        status, data, n = borrow(g, s)
        if status != OK or call(g.Point_new, 1, 2.0)[0] != REENTRANT:
            return CRASH
        # Read before the release, which ends the loan (ffi.md F5).
        counted.append(ctypes.string_at(data, n))
        if g.release(s) != OK:
            return CRASH
        out[0] = n
        return OK

    check(call(g.measure, fn(g, "fn1_String_Int", count_bytes), string(g, "four")) == (OK, 9), "measure: a host function reads its String")
    check(counted == [b"four!", b"four"], f"measure's Strings: {counted}")


def run_raises(g) -> None:
    """A callback that raised answers whatever libffi's return slot held,
    since ctypes writes no result (§EM20): written out, not judged."""
    g.init()

    def raises(ctx, n, out):
        raise ValueError("a host's bug")

    status, answer = call(g.applyTwice, fn(g, "fn1_Int_Int", raises), 5)
    print(f"applyTwice with a raising callback: {NAMES[status]}, answer {answer}")

    def raises_handle(ctx, s, out):
        raise ValueError("a host's bug")

    status, answer = call(g.retitle, fn(g, "fn1_String_String", raises_handle), string(g, "x"))
    print(f"retitle with a raising callback: {NAMES[status]}, answer {answer}")


def run_answers(g) -> None:
    """A host function answering something it should not."""
    g.init()
    table = call(g.table)[1]
    released = string(g, "gone")
    g.release(released)
    cases = {
        "a Dict where a String is asked for": table,
        "a released handle": released,
        "the handle 0": 0,
        "a handle never made": 0xDEADBEEF_00001234,
    }
    for what, h in cases.items():
        def answer(ctx, s, out, h=h):
            out[0] = h
            return OK

        status, result = call(g.retitle, fn(g, "fn1_String_String", answer), string(g, "x"))
        print(f"retitle answering {what}: {NAMES[status]}" + (f", {text_of(g, result)!r}" if status == OK else f", {last_error(g)}"))
        check(status == CRASH, f"retitle answering {what}: {NAMES[status]}")

    def no_answer(ctx, s, out):
        return OK

    status, result = call(g.retitle, fn(g, "fn1_String_String", no_answer), string(g, "x"))
    print(f"retitle answering nothing: {NAMES[status]}" + (f", {last_error(g)}" if status != OK else ""))
    check(call(g.add1, 1) == (OK, 2), "the library after a wrong answer")


def run_borrow(g, threads: int, rounds: int) -> None:
    """D635 from Python: the GIL is let go for each call, so another thread
    calls between a borrow and the read of what was lent."""
    g.init()
    stop = []

    def worker(k):
        name = string(g, f"thread {k} " + "x" * (k * 37))
        for r in range(rounds):
            status, greeting = call(g.greet, name)
            if status != OK:
                check(False, f"greet: {NAMES[status]}")
                return
            status, data, n = borrow(g, greeting)
            want = f"Hello, thread {k} " + "x" * (k * 37) + "!"
            for _ in range(3):
                call(g.build, 64)
                time.sleep(0)
            got = ctypes.string_at(data, n).decode(errors="replace")
            if got != want:
                check(False, f"thread {k} round {r}: borrowed bytes changed: {got[:40]!r}")
                stop.append(k)
                return
            g.release(greeting)
            if stop:
                return

    ts = [threading.Thread(target=worker, args=(k,)) for k in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    print(f"borrow: {threads} threads, {rounds} rounds")


def run_hoard(g, count: int, way: str) -> None:
    """`count` answers of greet, released, kept, or kept and lent: D635
    pinned a lent String at every minor collection until its release, and
    D639 copies a young one's bytes once instead."""
    g.init()
    kept, marks = [], []
    name = string(g, "n")
    start = time.perf_counter()
    for i in range(count):
        status, h = call(g.greet, name)
        if status != OK:
            check(False, f"greet {i}: {NAMES[status]} {last_error(g)}")
            return
        if way == "lend":
            kept.append(borrow(g, h))
        elif way == "keep":
            kept.append(h)
        else:
            g.release(h)
        if (i + 1) % max(1, count // 4) == 0:
            marks.append(f"{time.perf_counter() - start:.2f}")
    if way == "lend":
        changed = sum(ctypes.string_at(data, n) != b"Hello, n!" for _, data, n in kept)
        check(changed == 0, f"{changed} of {count} lent Strings changed")
    rss = int(open("/proc/self/statm").read().split()[1]) * os.sysconf("SC_PAGE_SIZE") // (1 << 20)
    print(f"hoard {count} {way}: {' '.join(marks)} s at each quarter, RSS {rss} MiB")


class Handle:
    """A handle released by its finalizer, as a binding would."""

    def __init__(self, g, h):
        self.g, self.h = g, h
        self.cycle = self  # only the cycle collector frees it

    def __del__(self):
        status = self.g.release(self.h)
        Handle.released[status] = Handle.released.get(status, 0) + 1


Handle.released = {}


def run_finalizers(g, rounds: int) -> None:
    g.init()

    def churns(ctx, n, out):
        # Other threads' garbage, whose finalizers release handles, collected
        # here, inside a call on this thread.
        gc.collect()
        out[0] = n + 1
        return OK

    f = fn(g, "fn1_Int_Int", churns)

    def maker():
        for r in range(rounds):
            for _ in range(20):
                status, h = call(g.greet, string(g, "y"))
                Handle(g, h)
            call(g.applyTwice, f, r)

    ts = [threading.Thread(target=maker) for _ in range(4)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    gc.collect()
    print("finalizers: releases", {NAMES[k]: v for k, v in Handle.released.items()})
    check(set(Handle.released) == {OK}, "a finalizer's release")
    check(call(g.add1, 1) == (OK, 2), "the library after the finalizers")


def run_forkthreads(g, forks: int) -> None:
    """os.fork while other threads are calling: the child inherits D20's lock
    in whatever state the parent's threads had it."""
    g.init()
    stop = threading.Event()

    def worker():
        while not stop.is_set():
            status, d = call(g.build, 500)
            g.release(d)

    ts = [threading.Thread(target=worker, daemon=True) for _ in range(4)]
    for t in ts:
        t.start()
    time.sleep(0.05)
    hung = crashed = 0
    for i in range(forks):
        pid = os.fork()
        if pid == 0:
            signal.alarm(5)
            status, n = call(g.add1, 41)
            status2, _ = call(g.build, 500)
            os._exit(0 if (status, n, status2) == (OK, 42, OK) else 3)
        _, raw = os.waitpid(pid, 0)
        if os.WIFSIGNALED(raw) and os.WTERMSIG(raw) == signal.SIGALRM:
            hung += 1
        elif not (os.WIFEXITED(raw) and os.WEXITSTATUS(raw) == 0):
            crashed += 1
            print(f"fork {i}: child ended {raw:#x}")
    stop.set()
    for t in ts:
        t.join()
    print(f"forkthreads: {forks} forks, {hung} children hung, {crashed} failed")
    check(hung == 0 and crashed == 0, "children forked while other threads call")

    # A fork while another thread's call waits in a Python host function: the
    # call is lost to the child, which answers GENG_UNUSABLE (D636).
    entered, let_go = threading.Event(), threading.Event()

    def waits(ctx, n, out):
        entered.set()
        let_go.wait()
        out[0] = n + 1
        return OK

    f = fn(g, "fn1_Int_Int", waits)
    answer = []
    t = threading.Thread(target=lambda: answer.append(call(g.applyTwice, f, 1)))
    t.start()
    entered.wait()
    pid = os.fork()
    if pid == 0:
        signal.alarm(5)
        status, _ = call(g.add1, 1)
        os._exit(0 if status == UNUSABLE and "forked" in last_error(g) else 1)
    _, raw = os.waitpid(pid, 0)
    check(os.WIFEXITED(raw) and os.WEXITSTATUS(raw) == 0, f"a child forked while a call waits in a host function: {raw:#x}")
    let_go.set()
    t.join()
    check(answer == [(OK, 3)], f"the parent's waiting call: {answer}")


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    g = load(sys.argv[1])
    cmd = sys.argv[2]
    rest = [int(a) for a in sys.argv[3:]] if cmd != "hoard" else []
    {
        "check": lambda: run_check(g),
        "raises": lambda: run_raises(g),
        "answers": lambda: run_answers(g),
        "borrow": lambda: run_borrow(g, *(rest or [8, 2000])),
        "hoard": lambda: run_hoard(g, int(sys.argv[3]) if len(sys.argv) > 3 else 100000, sys.argv[4] if len(sys.argv) > 4 else "lend"),
        "finalizers": lambda: run_finalizers(g, *(rest or [200])),
        "forkthreads": lambda: run_forkthreads(g, *(rest or [200])),
    }[cmd]()
    print("ok" if failures == 0 else f"{failures} failed")
    sys.exit(failures != 0)


if __name__ == "__main__":
    main()
