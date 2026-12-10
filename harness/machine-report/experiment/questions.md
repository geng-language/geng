Answer each question about `RestoreMachine.next` (and the helpers it calls)
as the code stands. "Operations" means the `Op` values the machine asks for.
Be brief: a list or a sentence each.

1. From which places (`Pc` constructors) can a step ask for `DrawId`?
2. At most how many ids does one `fresh` draw?
3. In `fresh`, which failures end it with `Made (Err _)` at once, even when tries remain?
4. A freshly opened lock file's `TryLock` answers `Ok False`, and tries remain. Which operations follow, in order, up to and including the next `DrawId`?
5. A probe's `TryLock` answers `Ok False` (during a claim), and every `Close` after it fails. Which operations does the probe ask for, and what does it conclude about that window?
6. A probe's `TryLock` answers an error, and the `Close` after it fails. How many `Close`s are asked for in all?
7. During a claim, reading a locked window's state file fails. Which operations follow, assuming each succeeds?
8. A window forgetting its own files (`forget`): the `Remove` of its state fails and `Exists` says the state is still there. Which operations follow? Is its lock closed? Is its lock file removed?
9. The same, but during `others` (forgetting a gone window it found): which operations follow, and is the lock file removed?
10. Which places end the machine (`Done`) on the step after them whatever the answer?
11. In `EndingTrying`, the lock is refused. What happens when tries are at most 1, and otherwise?
12. How many branches are marked `meant`, and with which reasons (count each)?
