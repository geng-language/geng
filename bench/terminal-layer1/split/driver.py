import os, pty, sys, time, json, subprocess, random
host = sys.argv[1]
subprocess.run(['scp', '-q', 'reader.py', f'{host}:/tmp/esc-reader.py'], check=True)
pid, fd = pty.fork()
if pid == 0:
    os.execvp('ssh', ['ssh', '-tt', host, 'python3', '/tmp/esc-reader.py'])
time.sleep(3)
def w(b): os.write(fd, b)
# 1: 200 arrow keys, each one write, 20 ms apart
for i in range(200):
    w(b'\x1b[A'); time.sleep(0.02)
time.sleep(0.5)
# 2: a flood of SGR mouse motion reports, 20000 of them, written in 4 KiB writes
rep = b''.join(b'\x1b[<35;%d;%dM' % (random.randint(1,300), random.randint(1,80)) for _ in range(20000))
for i in range(0, len(rep), 4096):
    w(rep[i:i+4096])
time.sleep(1)
# 3: a big bracketed paste, 1 MiB, with escapes around it
w(b'\x1b[200~' + b'x' * (1 << 20) + b'\x1b[201~')
time.sleep(2)
w(b'QQQQ')
out = b''
end = time.time() + 20
while time.time() < end:
    try:
        d = os.read(fd, 65536)
        if not d: break
        out += d
    except OSError: break
os.waitpid(pid, 0)
subprocess.run(['scp', '-q', f'{host}:/tmp/esc-reader-log.json', f'log-{host}.json'], check=True)
subprocess.run(['ssh', host, 'rm -f /tmp/esc-reader.py /tmp/esc-reader-log.json'])
