"""The inbox on a pseudo-terminal, in a tmux of its own (geng-lang
docs/m4-terminal.md §TU26): both placements, Ctrl-C, Ctrl-Z and `fg`, a
resize, a paste, a click and a selection typed over, on each runner (§TU27).

    python3 pty.py BUILT [node] [os] [beam]

BUILT is a directory holding the three builds, `inbox-node` (node's
`make Main --output`), `inbox-os` and `inbox-beam`. tmux runs on a socket
in BUILT, with `$TMUX` taken out of its environment, and only that server is
ever stopped, so a tmux the person running this is in is not touched.
"""

import subprocess, time, os, sys
S=os.path.abspath(sys.argv[1])
SOCK=S+'/tmux.sock'
env={k:v for k,v in os.environ.items() if k not in ('TMUX','TMUX_PANE')}
def tm(*a, check=True):
    return subprocess.run(['tmux','-S',SOCK,*a],env=env,capture_output=True,text=True,check=check).stdout
def screen(): return tm('capture-pane','-p','-t','t')
def keys(*k): tm('send-keys','-t','t',*k); time.sleep(0.6)
def wait_for(text, secs=20):
    end=time.time()+secs
    while time.time()<end:
        s=screen()
        if text in s: return s
        time.sleep(0.2)
    raise AssertionError('never saw %r; screen:\n%s'%(text,screen()))
CMD={'node':['node',S+'/inbox-node'],'os':[S+'/inbox-os'],'beam':[S+'/inbox-beam']}
results=[]
def case(name, f):
    try:
        f(); results.append((name,'ok',''))
    except Exception as e:
        results.append((name,'FAIL',str(e)))
    finally:
        tm('kill-server',check=False)
def start(k, extra=[]):
    tm('kill-server',check=False)
    tm('-f','/dev/null','new-session','-d','-s','t','-x','100','-y','30','bash --norc --noprofile -i')
    time.sleep(0.5)
    tm('send-keys','-t','t',"PS1='$ '; clear",'Enter'); time.sleep(0.4)
    cmd=' '.join(CMD[k]+extra)+'; echo "status $?"'
    tm('send-keys','-t','t',cmd,'Enter')
def flow(k, extra):
    def f():
        start(k, extra)
        wait_for('Search')
        s=wait_for('of 40')
        assert 'Inbox' in s and 'Message' in s, s
        keys('l','u','n','c','h')       # typed into the search, which has focus first
        s=wait_for('6 of 40')
        keys('Tab')                      # to the list
        keys('Down')
        s=wait_for('lunch on Friday (9)')
        keys('d'); wait_for('Delete this message?')
        keys('y'); s=wait_for('5 of 39')
        if extra: assert 'deleted: lunch on Friday (9), from Dee' in s, s
        keys('Enter')
        s=wait_for('status 0')
        assert 'opened: lunch on Friday (' in s, s
        assert '\x1b' not in s
        last=[l for l in s.splitlines() if l.strip()]
        assert last[-1].startswith('$'), s   # the prompt is back
    return f
def ctrl_c(k):
    def f():
        start(k); wait_for('of 40')
        keys('C-c'); s=wait_for('status 130')
        assert 'Search' not in s, s     # the alternate screen was left
    return f
def ctrl_z(k):
    def f():
        start(k); wait_for('of 40')
        keys('Tab'); keys('Down')
        keys('C-z'); s=wait_for('Stopped')
        assert 'Search' not in s, s
        keys('f','g','Enter')
        s=wait_for('Inbox'); wait_for('(2)')
        keys('Escape'); s=wait_for('nothing opened')
        last=[l for l in s.splitlines() if l.strip()]
        assert last[-1].startswith('$'), s
    return f
def resize(k):
    def f():
        start(k, ['--inline']); wait_for('of 40')
        tm('resize-window','-t','t','-x','70','-y','24'); time.sleep(1.5)
        s=screen()
        assert max(len(l.rstrip()) for l in s.splitlines()) <= 70, s
        assert 'of 40' in s, s
        assert 'Search' in s and '┘' in s, s
        keys('Escape'); wait_for('status 0')
    return f
def paste(k):
    def f():
        start(k); wait_for('of 40')
        tm('set-buffer','-b','p','qui\nck'); tm('paste-buffer','-p','-b','p','-t','t'); time.sleep(0.8)
        s=screen()
        assert 'qui ck' in s, s           # pasted as text into the search, q not taken as quit
        keys('Escape'); wait_for('status 0')
    return f
def select(k):
    def f():
        start(k); s=wait_for('of 40')
        assert '\u2588' in s, s           # the list's scrollbar thumb: forty messages do not fit
        keys('z','z','z'); wait_for(' 0 of 40')
        keys('S-Left','S-Left','S-Left') # select what was typed
        keys('l','u','n','c','h')        # and type over it
        s=wait_for('6 of 40')
        assert 'zzz' not in s and 'lunch' in s, s
        keys('Escape'); wait_for('status 0')
    return f
def click(k):
    def f():
        start(k); wait_for('of 40')
        # a left press and release on the third message's row: the search is row 1,
        # the list's border row 2, so the third item is row 5 (SGR counts from 1)
        tm('send-keys','-t','t','-l','\x1b[<0;4;5M\x1b[<0;4;5m'); time.sleep(0.8)
        s=wait_for('from Chen')
        assert 'the release notes (3)' in s, s
        keys('Escape'); wait_for('status 0')
    return f
ks=sys.argv[2:] or ['node','os','beam']
for k in ks:
    case(k+' alternate', flow(k, []))
    case(k+' inline', flow(k, ['--inline']))
    case(k+' ctrl-c', ctrl_c(k))
    case(k+' ctrl-z', ctrl_z(k))
    case(k+' resize', resize(k))
    case(k+' paste', paste(k))
    case(k+' click', click(k))
    case(k+' select', select(k))
for r in results:
    print(r[0],'|',r[1])
    if r[2]: print(r[2])
sys.exit(1 if any(r[1]!='ok' for r in results) else 0)
