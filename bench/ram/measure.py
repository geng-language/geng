#!/usr/bin/env python3
# run build.sh, timestamp its output, sample every geng/node process's RSS
import subprocess, sys, time, threading, os
S=os.path.dirname(os.path.abspath(__file__)); tag=sys.argv[1]
env=dict(os.environ, GENG_UNCHECKED_REFINEMENTS="1")
t0=time.time()
p=subprocess.Popen(["systemd-run","--user","--scope","-q","-p","MemoryMax=28G",S+"/build.sh"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
samples=open(f"{S}/{tag}.rss","w"); done=False
def sample():
    while not done:
        out=subprocess.run(["ps","-eo","pid,rss,comm,args","--no-headers"],capture_output=True,text=True).stdout
        for l in out.splitlines():
            f=l.split(None,3)
            if len(f)>=3 and (f[2] in("geng","node","clang","clang-19","cc1")) and ("geng-lang" in l or f[2].startswith("clang")):
                samples.write(f"{time.time()-t0:.1f} {f[0]} {int(f[1])//1024} {f[2]}\n")
        samples.flush(); time.sleep(0.5)
th=threading.Thread(target=sample); th.start()
log=open(f"{S}/{tag}.log","w")
buf=b""
while True:
    c=p.stdout.read(1)
    if not c: break
    buf+=c
    if c in (b"\n",b"\r"):
        log.write(f"{time.time()-t0:.1f} {buf.decode(errors='replace').rstrip()}\n"); log.flush(); buf=b""
p.wait(); done=True; th.join()
log.write(f"{time.time()-t0:.1f} exit {p.returncode}\n")
