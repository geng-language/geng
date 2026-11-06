# The Windows kit (`m4-windows.md` §WN11 step 5)

`bench/windows-kit/build.py` makes it on Linux, and it runs on a Windows
machine. On that machine you need:

- **Windows 10 1809 or later, or Windows 11, x64.** Pseudo consoles came in
  1809.
- **Python 3.11 or later.** The harness reads `tomllib`, which came in 3.11.
  `winget install Python.Python.3.13` installs it, or the installer from
  python.org with "Add python.exe to PATH" ticked.

Nothing else. Every `.exe` is linked statically and imports only
`KERNEL32.dll` and the UCRT, which every Windows 10 and 11 has (§WN2).

## Unpacking

A zip that came through a browser or mail is marked as from the internet, and
everything unpacked from it carries the mark. Before unpacking, run
`Unblock-File .\geng-windows-kit.zip` in PowerShell, or tick **Unblock** at
the foot of the zip's **Properties**, **General** tab. A zip copied over a
share, a USB stick, `scp` or WSL has no mark, and Properties then shows no
Unblock: there is nothing to do. Leave Defender on, since part of what the
kit measures is what its scan costs (§WN9 item 6).

## Run it

In a Command Prompt or PowerShell, in the unpacked `geng-windows-kit` folder:

    python run.py

It prints as it goes and writes everything to `results.txt`. That is:

- **every accept case `geng-c-windows` runs**, in a new folder each, judged
  by `harness/run.py`'s own code against `expected.txt` and `divergence.txt`,
  and timed;
- **`timer`**: the gaps `Time.every`, `Process.sleep` and `Time.monotonic` give
  (item 5);
- **`paths`**: `\\?\`, `\\localhost\C$`, a path longer than `MAX_PATH`, two
  names that differ only in case, and a name holding a lone surrogate (item 7);
- **`stack`**: the 1 GiB stack exhausted and caught three times, then the
  crash (item 2);
- **start time**: five new `.exe` files, each run twice (item 6);
- **`strtod`**: mingw's and the UCRT's against Python's `float()` (item 1).

`python run.py -f os-` runs only the cases whose name holds `os-`, into
`results-os-.txt`, and no probes. A filter that starts with `-` is
written `--filter=-windows`. `--keep` keeps the folders the programs ran
in.

How to read a case's mark:

| mark | means |
|---|---|
| `ok` | the output and status the spec says |
| `div` | the output a `divergence.txt` records for `geng-c-windows` |
| `STALE` | the spec's output where a `divergence.txt` records Wine's. Windows does what Wine did not. `os-process-terminal-windows`'s resize row is the one expected |
| `FAIL` | neither. The diff follows |

## The console probe, by hand (items 3 and 4)

`probes\console\app.exe` prints whether its output is a terminal and a line
of text outside ASCII, then waits for console events. It writes each event,
numbered, to the screen and to `console-events.txt` in the folder it was
run from. Run it three times from the kit's folder, and note what the screen
shows each time:

1. **In the old console window**, with the code page left as it is:
   `conhost.exe probes\console\app.exe`. Check that the text line reads as
   written. Press **Ctrl-C**, then **Ctrl-Break**: each should print
   `Interrupt`, and the program should keep going. Then close the window with
   its **X**, which should add `Terminate` to `console-events.txt`.
2. **The same after `chcp 65001`**, in a Command Prompt:
   `chcp 65001`, then `conhost.exe probes\console\app.exe`, and the same keys.
3. **In Windows Terminal**: open a tab, change to the kit's folder, and run
   `probes\console\app.exe`. Same keys, then close the tab.

Delete `console-events.txt` between runs, or note where each run's lines
start.

## What to send back

`results.txt`, `console-events.txt`, and for each console run a line saying
whether the text read as written and what the keys printed.
