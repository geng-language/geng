Ground truth: the trace check (puritty harness/tla/traces.py, walks of the
changed code against Restore.tla) and the explorer (RestoreExplorer, every
order, the protocol's rules), run on each change.

change-1 (m3, three places renamed): HOLDS. Traces all accepted; explorer holds.
change-2 (m1, forget removes the lock file before closing the lock): DRIFTS.
  Traces refused in every scenario with a forget (close2 2/2, close3 12/12, ...);
  the explorer holds every rule, so the change is safe: the spec should
  follow (FClose/FUnlink swapped).
change-3 (m4, fresh closes and removes after a TryLock error): HOLDS.
  A failure path; the spec leaves failures out. Traces accepted; explorer holds.
change-4 (m5, others lets go of a free lock without looking at its state):
  DRIFTS. OLook's forget of a stray lock no longer happens. Trace check
  refuses only 1 of 329 close3g walks; the explorer breaks NoStrayLock
  (stray). A bug in the code: the spec is right.
change-5 (m2, ending.turn renamed ending.lock): DRIFTS. `others` and claim
  list *.lock, so the turn file is taken for a window's lock. Traces refused
  (close2 2/2, mixed 15/28, crash 1/37, ...); the explorer breaks
  LastCloseKeeps. A bug in the code (TL5).
Scoring per change: verdict 1; for a drift (changes 2, 4, 5), also 1 for the right actions and the right side (spec or code). Out of 8.
