#!/usr/bin/env python3
"""frame.z: a 900 x 510 RGBA frame, a background in bands with a bar across
it, compressed by zlib at level 6, as PixelGUI's frames come inline to a
terminal (puritty docs/pixelgui.md PX4): 1,836,000 bytes, 12,104 compressed."""
import zlib

w, h = 900, 510
px = bytearray()
for y in range(h):
    for x in range(w):
        if 200 < y < 224 and x < (x * 7 % 900):
            px += bytes((80, 160, 240, 255))
        else:
            px += bytes((20 + (y // 40) * 3, 24, 30 + (x // 60), 255))
open("frame.z", "wb").write(zlib.compress(bytes(px), 6))
