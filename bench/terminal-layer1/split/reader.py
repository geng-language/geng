import os, sys, termios, tty, time, json, select
fd = 0
old = termios.tcgetattr(fd)
tty.setraw(fd)
log = []
t0 = time.monotonic()
try:
    while True:
        r, _, _ = select.select([fd], [], [], 15)
        if not r: break
        b = os.read(fd, 65536)
        log.append([time.monotonic() - t0, b.hex()])
        if b.endswith(b'QQQQ'): break
finally:
    termios.tcsetattr(fd, termios.TCSADRAIN, old)
open('/tmp/esc-reader-log.json', 'w').write(json.dumps(log))
