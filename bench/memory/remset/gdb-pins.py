"""gdb commands for the old runtime's pins (m3-remset.md §RS13), sourced into
gdb over a `count` build of the formatter driver, stopped in `minor_scan`:

    findpins     each object the remembered slots point at, how many slots
                 do, and every stack word pointing into it, with the frame
                 it falls in and its offset from that frame's rsp
    frameword    the word at rsp+48 of each `insertCommentIntoLevel` and
                 `makeLogicalPrintingTree` frame on the stack: the spill slot
                 whose stale pointer pins the copies at 16,000
    arm OFF      a hardware watchpoint on the word OFF bytes below the
                 program thread's stack top, recording every write to it
                 (the minor, the pc, the value) and never stopping
    dumphits F   the recorded writes to F, one a line, with the function and
                 source line of each pc

    gdb -batch -ex "source gdb-pins.py" -ex "handle SIGPWR nostop noprint pass" \
        -ex "handle SIGXCPU nostop noprint pass" -ex "handle SIGSEGV nostop noprint pass" \
        -ex "break minor_scan if N.minors == 1" -ex run -ex "delete 1" -ex "arm 6992" \
        -ex continue -ex "dumphits hits.txt" --args program INPUT

Boehm stops the world with SIGPWR and SIGXCPU, and D618's guard uses
SIGSEGV, so all three are passed through. Run it in a capped scope: under
gdb's environment the stack moves, and a size that does not pile up may.
"""

import gdb


def u64(a: int) -> int:
    return int(gdb.parse_and_eval(f"*(unsigned long *){a}"))


def frames() -> list[tuple[int, str, int]]:
    out = []
    f = gdb.newest_frame()
    while f is not None:
        try:
            sp = int(f.read_register("rsp"))
        except gdb.error:
            sp = 0
        out.append((sp, f.name() or "?", f.find_sal().line))
        f = f.older()
    return out


class FindPins(gdb.Command):
    def __init__(self):
        super().__init__("findpins", gdb.COMMAND_USER)

    def invoke(self, arg, tty):
        top = int(gdb.parse_and_eval("(unsigned long) N.stack_high"))
        n = int(gdb.parse_and_eval("N.slots.count"))
        targets: dict[int, int] = {}
        for i in range(n):
            s = int(gdb.parse_and_eval(f"(unsigned long) N.slots.items[{i}].slot"))
            if s & 1:
                continue
            t = u64(s)
            targets[t] = targets.get(t, 0) + 1
        print("slots", n, "targets", len(targets))
        fs = frames()
        for t, c in sorted(targets.items(), key=lambda x: -x[1])[:30]:
            where = []
            a = fs[0][0] & ~7
            while a < top:
                w = u64(a)
                if t - 8 <= w < t + 64:
                    fr = None
                    for fsp, name, line in fs:
                        if fsp <= a:
                            fr = (name, line, a - fsp)
                    where.append(f"stack top-{top - a} {fr}")
                a += 8
            print(f"target {t:#x} h {u64(t - 8):#x} slots {c}: " + "; ".join(where))


class FrameWord(gdb.Command):
    def __init__(self):
        super().__init__("frameword", gdb.COMMAND_USER)

    def invoke(self, arg, tty):
        base = int(gdb.parse_and_eval("geng_nursery_base"))
        top = int(gdb.parse_and_eval("(unsigned long) N.stack_high"))
        for depth, (sp, name, line) in enumerate(frames()):
            if "insertCommentIntoLevel" in name or "makeLogicalPrintingTree" in name:
                w = u64(sp + 48)
                h = hex(u64(w - 8)) if (w & 7) == 0 and w > 4096 else None
                print(f"#{depth} {name[-40:]} line {line} top-{top - sp - 48} word {w:#x} nursery={w >= base} header={h}")


HITS: list[tuple[int, int, int]] = []
ADDR = 0


class Write(gdb.Breakpoint):
    def stop(self):
        HITS.append((int(gdb.parse_and_eval("N.minors")), int(gdb.parse_and_eval("$pc")), u64(ADDR)))
        return False


class Arm(gdb.Command):
    def __init__(self):
        super().__init__("arm", gdb.COMMAND_USER)

    def invoke(self, arg, tty):
        global ADDR
        ADDR = int(gdb.parse_and_eval("(unsigned long) N.stack_high")) - int(arg)
        Write(f"*(unsigned long *){ADDR:#x}", gdb.BP_WATCHPOINT)
        print("armed", hex(ADDR))


class DumpHits(gdb.Command):
    def __init__(self):
        super().__init__("dumphits", gdb.COMMAND_USER)

    def invoke(self, arg, tty):
        names: dict[int, str] = {}
        with open(arg, "w") as f:
            for m, pc, v in HITS:
                if pc not in names:
                    fn = gdb.block_for_pc(pc)
                    while fn is not None and fn.function is None:
                        fn = fn.superblock
                    line = gdb.execute(f"info line *{pc:#x}", to_string=True).strip().replace("\n", " ")
                    names[pc] = (fn.function.name if fn is not None else "?") + " | " + line[:90]
                f.write(f"{m} {pc:#x} {v:#x} {names[pc]}\n")


FindPins()
FrameWord()
Arm()
DumpHits()
