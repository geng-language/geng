"""m4-visiterm.md §VA43: an input that moves rows the way an editor does,
for the flat screen (H4), where a moved row is its cells, not a pointer.

The alternate screen with a region of rows 1-49 (a status line below it),
then 200,000 edits, each one of: a line inserted (CSI L) or deleted (CSI M)
at a random row with a line of text written there, a reverse index at the
region's top with a line written there (scrolling back), a scroll of the
region up or down by 1-3 (CSI S / CSI T), or a line typed at the cursor;
every 50 edits the status line is redrawn. No input of D902's thirteen moves
a row this way.

python3 -I gen-editing.py OUT"""
import random, sys

r = random.Random(43)
words = [b"let", b"in", b"case", b"of", b"when", b"is", b"x", b"y", b"count", b"+", b"->", b"=", b"Builder.set", b"row"]

def text():
    out = b"    " * r.randint(0, 4)
    while len(out) < r.randint(20, 100):
        out += r.choice(words) + b" "
    return out[:150]

out = bytearray(b"\x1b[?1049h\x1b[1;49r")
for k in range(200000):
    e = r.random()
    row = r.randint(1, 49)
    if e < 0.30:
        out += b"\x1b[%d;1H\x1b[%dL" % (row, r.randint(1, 3)) + text()
    elif e < 0.60:
        out += b"\x1b[%d;1H\x1b[%dM" % (row, r.randint(1, 3))
        out += b"\x1b[49;1H" + text()
    elif e < 0.75:
        out += b"\x1b[1;1H\x1bM" + text()
    elif e < 0.85:
        out += b"\x1b[%d%c" % (r.randint(1, 3), r.choice(b"ST"))
    else:
        out += b"\x1b[%d;%dH" % (row, r.randint(1, 40)) + text()
    if k % 50 == 0:
        out += b"\x1b[50;1H\x1b[2K" + b"-- INSERT -- line %d" % k
open(sys.argv[1], "wb").write(out)
