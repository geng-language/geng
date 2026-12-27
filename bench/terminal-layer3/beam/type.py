import os, pty, sys, time, select, termios, struct, fcntl, subprocess
send = bytes.fromhex(sys.argv[1]); argv = sys.argv[2:]
m, s = pty.openpty()
fcntl.ioctl(m, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
def child():
    os.setsid(); fcntl.ioctl(0, termios.TIOCSCTTY, 0)
p = subprocess.Popen(argv, stdin=s, stdout=s, stderr=s, preexec_fn=child)
out = b""; t0 = time.time(); typed = False
while time.time() - t0 < 6 and p.poll() is None:
    r, _, _ = select.select([m], [], [], 0.1)
    if r: out += os.read(m, 4096)
    if not typed and b"ready" in out:
        time.sleep(0.3); os.write(m, send); typed = True
time.sleep(0.3)
while select.select([m], [], [], 0.1)[0]: out += os.read(m, 4096)
if p.poll() is None: p.kill(); st = "killed"
else: st = p.returncode
a = termios.tcgetattr(s)
print(repr(out), "status", st, "after:", "icanon" if a[3] & termios.ICANON else "-icanon", "echo" if a[3] & termios.ECHO else "-echo")
