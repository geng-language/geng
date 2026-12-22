import os, pty, sys, time, select, termios, struct, fcntl, subprocess, signal
action = sys.argv[1]; argv = sys.argv[2:]
m, s = pty.openpty()
fcntl.ioctl(m, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
def child():
    os.setsid(); fcntl.ioctl(0, termios.TIOCSCTTY, 0)
p = subprocess.Popen(argv, stdin=s, stdout=s, stderr=s, preexec_fn=child)
out = b""; t0 = time.time(); done = False; during = ""
while time.time() - t0 < 6 and p.poll() is None:
    r, _, _ = select.select([m], [], [], 0.1)
    if r: out += os.read(m, 4096)
    if not done and b"ready" in out:
        time.sleep(0.3)
        a = termios.tcgetattr(s)
        during = " ".join(n if a[3] & getattr(termios, n.upper()) else "-"+n for n in ["icanon","echo","isig","iexten"]) + (" opost" if a[1] & termios.OPOST else " -opost")
        if action == "resize": fcntl.ioctl(m, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 100, 0, 0)); os.kill(p.pid, signal.SIGWINCH); time.sleep(0.5); os.write(m, b"x")
        elif action.startswith("sig"): os.kill(p.pid, getattr(signal, action[3:]))
        done = True
time.sleep(0.3)
while select.select([m], [], [], 0.1)[0]: out += os.read(m, 4096)
st = p.poll()
if st is None: p.kill(); p.wait(); time.sleep(1.0); st = "killed"
a = termios.tcgetattr(s)
print("during:", during, "|", repr(out[-160:]), "status", st, "after:", "icanon" if a[3] & termios.ICANON else "-icanon", "echo" if a[3] & termios.ECHO else "-echo")
