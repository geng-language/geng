# `Bytes.Builder.pushLast`, measured in puritty's inflate (m4-memory-proofs.md §MP21)

puritty's `Vt.Inflate` (copied in from a puritty checkout by `build.sh`,
with `Vt.Cell.byteAt` stubbed) inflating one PixelGUI-sized frame a number
of times: 1,836,000 bytes of RGBA from 12,104 of zlib (`frame.py`). Each
output byte is one `Bytes.Builder.pushLast`, which is what §MP21 measured.

    sh build.sh [--debug-info]
    systemd-run --user --scope -q -p MemoryMax=4G ./inflate frame.z 100
    perf stat -e instructions,cycles ./inflate frame.z 100

It prints the bytes inflated, 183,600,000 for 100.
