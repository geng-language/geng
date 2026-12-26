"""`geng doc --browse` on a pseudo-terminal, in a tmux of its own (geng-lang
docs/m4-terminal.md §TU40, §TU41): the index, a search typed and opened, a
module opened by name at an entry, a link followed and back, a web link's
OSC 8 bytes and the notice Enter gives, a click on the index, vi's keys, the
index from a page and a platform chosen, q, Ctrl-C, and the answer when
standard output is not a terminal.

    python3 pty.py WORK

The front end is this checkout's `compiler/app`, run outside a project, so
the standard library is what it shows. tmux runs on a socket in WORK, with
`$TMUX` taken out of its environment, and only that server is ever stopped,
so a tmux the person running this is in is not touched.
"""

import os, re, shutil, subprocess, sys, time

S = os.path.abspath(sys.argv[1])
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(REPO, "compiler", "app")
OUTSIDE = os.path.join(S, "outside")
SOCK = os.path.join(S, "tmux.sock")
RAW = os.path.join(S, "raw.out")
os.makedirs(OUTSIDE, exist_ok=True)
env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "TMUX_PANE")}
NODE = shutil.which("node", path=env.get("PATH"))


def tm(*a, check=True):
    return subprocess.run(["tmux", "-S", SOCK, *a], env=env, capture_output=True, text=True, check=check).stdout


def screen():
    return tm("capture-pane", "-p", "-t", "t")


def keys(*k):
    tm("send-keys", "-t", "t", *k)
    time.sleep(0.6)


def wait_until(ok, what, secs=30):
    end = time.time() + secs
    while time.time() < end:
        s = screen()
        if ok(s):
            return s
        time.sleep(0.2)
    raise AssertionError("never saw %s; screen:\n%s" % (what, screen()))


def wait_for(text, secs=30):
    return wait_until(lambda s: text in s, repr(text), secs)


results = []


def case(name, f):
    try:
        f()
        results.append((name, "ok", ""))
    except Exception as e:
        results.append((name, "FAIL", str(e)))
    finally:
        tm("kill-server", check=False)


def start(args, raw=False):
    tm("kill-server", check=False)
    tm("-f", "/dev/null", "new-session", "-d", "-s", "t", "-x", "100", "-y", "30", "-c", OUTSIDE, "bash --norc --noprofile -i")
    time.sleep(0.5)
    tm("send-keys", "-t", "t", "PS1='$ '; clear", "Enter")
    time.sleep(0.4)
    if raw:
        if os.path.exists(RAW):
            os.remove(RAW)
        tm("pipe-pane", "-o", "-t", "t", "cat >> " + RAW)
    cmd = " ".join([NODE, APP, "doc", "--browse"] + args) + '; echo "status $?"'
    tm("send-keys", "-t", "t", cmd, "Enter")


def index():
    start([])
    # the first lookup outside a project documents every standard package
    s = wait_for("Geng documentation", 180)
    assert "Search:" in s and "Ansi.Cursor" in s, s
    keys("Escape")
    s = wait_for("status 0")
    assert "Geng documentation" not in s, s  # the alternate screen was left


def search_open():
    start([], raw=True)
    wait_for("Geng documentation", 180)
    keys("/", "b", "i", "t", "w", "i", "s", "e")
    s = wait_for("Bitwise")
    keys("Enter")
    s = wait_for("Bitwise · core")
    # the comment's first link, the web one, has focus: Enter tells where it goes
    keys("Enter")
    s = wait_for("A web page, https://en.wikipedia.org/wiki/Bitwise_operation")
    keys("q")
    wait_for("status 0")
    raw = open(RAW, "rb").read().decode("utf-8", "replace")
    assert re.search(r"\x1b\]8;id=[^;]*;https://en\.wikipedia\.org/wiki/Bitwise_operation\x1b\\", raw), "no OSC 8 link in what was written"


def follow_back():
    start(["BigInt"])
    s = wait_for("BigInt · core", 180)
    # the first link is Basics.BigInt, to Basics's BigInt
    keys("Enter")
    s = wait_for("Basics · core")
    assert "BigInt" in s, s
    keys("BSpace")
    wait_for("BigInt · core")
    keys("BSpace")
    s = wait_for("Geng documentation")
    keys("Escape")
    wait_for("status 0")


def entry():
    start(["Array.map"])
    s = wait_for("Array · core", 180)
    assert re.search(r"│ *map : ", s), s  # the entry is shown, its scroll moved to it
    keys("q")
    wait_for("status 0")


def click():
    start([])
    wait_for("Geng documentation", 180)
    # the block's border is row 1 (SGR counts from 1), the search row 2, a gap,
    # so the list's first module, the first of `ansi`, is row 4
    tm("send-keys", "-t", "t", "-l", "\x1b[<0;5;4M\x1b[<0;5;4m")
    wait_for("Ansi.Cursor · ansi")
    keys("q")
    wait_for("status 0")


def vi_keys():
    start(["Array"])
    first = wait_for("Array · core", 180)
    keys("j")
    moved = wait_until(lambda s: s != first, "the page scrolled by j")
    keys("k")
    wait_until(lambda s: s == first, "the page scrolled back by k")
    keys("i")
    s = wait_for("Geng documentation")
    assert "p platform: all" in s, s
    keys("p")
    s = wait_for("p platform: beam")
    assert re.search(r"beam: \d+ of \d+ modules", s), s
    keys("G")
    keys("/", "z", "z", "z")
    wait_for("No module matches.")
    # out of the search, then the search cleared, then the end
    keys("Escape")
    keys("Escape")
    s = wait_for("Ansi")
    keys("Escape")
    wait_for("status 0")


def ctrl_c():
    start([])
    wait_for("Geng documentation", 180)
    keys("C-c")
    s = wait_for("status 130")
    assert "Geng documentation" not in s, s


def no_terminal():
    p = subprocess.run([NODE, APP, "doc", "--browse"], cwd=OUTSIDE, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
    assert p.returncode == 1, (p.returncode, p.stdout, p.stderr)
    assert "standard input and output are not one" in p.stderr, p.stderr
    assert p.stdout == "", p.stdout


for name, f in [
    ("the index, and Escape", index),
    ("a search, opened, and a web link", search_open),
    ("a link followed, and back twice", follow_back),
    ("a module opened at an entry", entry),
    ("a click on the index", click),
    ("j and k, i, p and / with Escape", vi_keys),
    ("Ctrl-C", ctrl_c),
    ("not a terminal", no_terminal),
]:
    case(name, f)

for name, status, why in results:
    print("%s | %s" % (name, status))
    if why:
        print("    " + why.replace("\n", "\n    "))
sys.exit(0 if all(r[1] == "ok" for r in results) else 1)
