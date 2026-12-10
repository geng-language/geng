1. FreshMaking, FreshLooking, FreshOpening, FreshRemoving
2. 5 (tries 5, again needs tries > 1)
3. MakeDirs fails; DrawId fails; Exists errors; TryLock errors; Move fails (after Close, Remove). Not: Open fails, lock refused (those retry)
4. Close (handle), Remove (the .new file), DrawId  — the Remove's answer is ignored
5. Close, Close (once more, again=False), then the lock counts as held: the window is running/skipped; claim goes on to the next id
6. 1
7. Remove (state), Close (lock), Remove (lock file), then Open of the next lock file (or Done Claimed Nothing)
8. Exists, then Done Forgotten: no more operations; lock not closed; lock file not removed
9. Exists, Close (lock), then on to the rest (Open next / Done Running); lock file NOT removed
10. WaitingClosing, SaveMoving, EndingClosing, LettingGo
11. tries <= 1: Close the handle, then Done (Turn Nothing); else Sleep 20 then TryLock again with tries - 1
12. 22: Refused 16, FromOutside 3, NoMore 3
