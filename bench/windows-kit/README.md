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
- **`manifest`**: the ANSI code page and whether long plain paths are
  allowed, as a Geng program sees them, and copies of it named `setup.exe`
  and `update.exe` started (Dnene1);
- **`zone`**: the zone's name `Time.getZoneName` answers without `TZ`,
  beside Windows' own name for the zone and your country (Dnene3);
- **`stack`**: the 1 GiB stack exhausted and caught three times, then the
  crash (item 2);
- **start time**: five new `.exe` files, each run twice (item 6);
- **`strtod`**: mingw's and the UCRT's against Python's `float()` (item 1).

Long plain paths also need the machine's `LongPathsEnabled` setting, which
is off unless someone turned it on; the run's first lines say which. To turn
it on, in a PowerShell started with **Run as administrator**:

    New-ItemProperty -Path HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem -Name LongPathsEnabled -Value 1 -PropertyType DWORD -Force

Then open a new window to run the kit from. If the `manifest` probe still
says long plain paths are not allowed, restart Windows. `-Value 0` turns
the setting off again.

`python run.py -f os-` runs only the cases whose name holds `os-`, into
`results-os-.txt`, and no probes. A filter that starts with `-` is
written `--filter=-windows`. `--keep` keeps the folders the programs ran
in.

How to read a case's mark:

| mark | means |
|---|---|
| `ok` | the output and status the spec says |
| `div` | the output a `divergence.txt` records for `geng-c-windows` |
| `STALE` | the spec's output where a `divergence.txt` records Wine's. Windows does what Wine did not. `os-process-terminal-windows` (§WN20) and `os-terminal-windows` (`m4-terminal.md` §TU18) are the ones expected |
| `FAIL` | neither. The diff follows |

## The console probe, by hand (items 3 and 4)

`probes\console\app.exe` prints whether its output is a terminal and a line
of text outside ASCII, then waits for console events. It writes each event,
numbered, to the screen and to `console-events.txt` in the folder it was
run from. Run it three times from the kit's folder, and each time:

- check the line starting `text:`, which should read
  `café · 日本語 · Ωmega · 😀 · ─│┼`, and note any part shown as `?`,
  boxes or other characters (the old console's font has no colour emoji, so
  a plain box with a face in it there is right);
- when it says `now press Ctrl-C once, then paste`, press **Ctrl-C** once:
  nothing should show yet. Then paste `café 日本語 😀` (copy it from here;
  in the old console window right-click pastes, in Windows Terminal Ctrl-V)
  and press **Enter**. It should print `read: café 日本語 😀` and the bytes
  `63 61 66 c3 a9 20 e6 97 a5 e6 9c ac e8 aa 9e 20 f0 9f 98 80 0d 0a`, then
  `listening`, then `1: Interrupt` for the Ctrl-C you pressed;
- press **Ctrl-C**, then **Ctrl-Break** (on a laptop, Ctrl+Fn+B or
  Ctrl+Fn+Pause): each should print `Interrupt`, and the program should keep
  going;
- close the window or tab. The program ends a few seconds later, which is
  the time Windows gives it to end itself, and `Terminate` is added to
  `console-events.txt`.

Do not click inside the old console window: a click there starts a
selection, and Ctrl-C then copies it instead of reaching the program.

1. **The old console window**: `conhost.exe cmd` opens one. In it, run
   `probes\console\app.exe`. (`conhost.exe probes\console\app.exe` would start
   the probe with Ctrl-C switched off, §WN20.) Afterwards, in your first
   window, `move console-events.txt ce-conhost.txt`.
2. **The same with code page 65001**: `conhost.exe cmd`, and in it
   `chcp 65001`, then `probes\console\app.exe`. Afterwards
   `move console-events.txt ce-conhost-65001.txt`.
3. **Windows Terminal** (the Start menu's **Terminal**;
   `winget install --id Microsoft.WindowsTerminal -e` if it is not there):
   in a tab, change to the kit's folder and run `probes\console\app.exe`.
   Afterwards, in another window, `move console-events.txt ce-wt.txt`.

## What to send back

`results.txt`, the three `ce-*.txt` files, and for each console run how the
`text:` line looked and what the keys printed, or a screenshot.
