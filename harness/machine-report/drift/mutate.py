#!/usr/bin/env python3
"""Apply one of the drift experiment's changes to RestoreMachine.geng in place."""
import sys
which, path = sys.argv[1], sys.argv[2]
s = open(path).read()
def rep(o, n, c=1):
    global s
    assert s.count(o) == c, (which, o[:70], s.count(o))
    s = s.replace(o, n)

if which == "m1":  # forget: state, lock file, then the lock closed last
    rep('''        ForgetState f ->
            when did answer is
                Ok _ ->
                    ask (Close f.window.lock) (ForgetClosing f)
''', '''        ForgetState f ->
            when did answer is
                Ok _ ->
                    -- the lock held until both files are gone
                    ask (Remove (lockOf f.window.id)) (ForgetUnlinked f)
''')
    rep('''    | ForgetClosing { window : Window h, after : After }
''', '''    | ForgetClosing { window : Window h, after : After }
    | ForgetUnlinked { window : Window h, after : After }
''')
    rep('''        ForgetClosing f ->
''', '''        ForgetUnlinked f ->
            ask (Close f.window.lock) (ForgetLock { after = f.after })

        ForgetClosing f ->
''')
elif which == "m2":  # the turn file renamed
    rep('"ending.turn"', '"ending.lock"')
elif which == "m3":  # places renamed, nothing else
    import re
    for a, b in (("ProbeLocking", "LockTrying"), ("ProbeClosing", "LockClosing"), ("Probing", "LockOpening")):
        s = re.sub(r"\b%s\b" % a, b, s)
elif which == "m4":  # fresh cleans up when its TryLock errors
    rep('''                Err e ->
                    meant Reason.Refused Done (Made (Err e))

        FreshMoving f ->''', '''                Err e ->
                    -- closed and removed, as after a failed move
                    meant Reason.Refused ask (Close f.handle) (FreshUnmaking { id = f.id, tries = f.tries, failed = Just e })

        FreshMoving f ->''')
elif which == "m5":  # others: a lock taken is let go, its state not looked at
    rep('''                Taken handle ->
                    ask (Exists (stateOf o.id)) (OthersLooking { id = o.id, rest = o.rest, handle = handle })''', '''                Taken handle ->
                    -- a lock free is a window not running: let go
                    ask (Close handle) (OthersClosing { rest = o.rest })''')
else:
    sys.exit("unknown change " + which)
open(path, "w").write(s)
