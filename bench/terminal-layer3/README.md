# Layer 3 probes for the BEAM and Windows (`docs/m4-terminal.md` §TU16)

`beam/drive.py ACTION ERL ARGS...` runs an Erlang program on a pseudo-terminal
of 80 by 24 as its controlling terminal. When the program writes `ready`, it
prints the program's termios, then does ACTION:

- `none`: nothing;
- `sigSIGTERM` and the like: sends that signal;
- `resize`: resizes the terminal to 100 by 30, sends SIGWINCH and types `x`.

It then prints the output, the exit status and the modes left on the
terminal. If the program is still running after 6 s, it is killed, and the
modes are read a second after that. `beam/type.py HEX ERL ARGS...` instead
types the bytes HEX at `ready`.

`windows/` is a ConPTY pair for a real Windows machine. Cross-compile it with
the harness's mingw (`x86_64-w64-mingw32-gcc -O1 -static`, with
`-L<mcfgthread>/lib`, and `-municode` for `host.c`). Copy the three `.exe`
files and `run.ps1` to `%USERPROFILE%\geng-terminal-probe`, and run
`powershell -ExecutionPolicy Bypass -File run.ps1` there.

- `host.exe` opens an 80 by 24 pseudo console. In it, it runs `child.exe`
  directly, or under `cmd /c` or `powershell -Command`. Once the child is
  ready, it types, resizes or closes the console, and afterwards runs
  `mode.exe` on the same console.
- `child.exe` makes the console raw, logs what `ReadConsoleInputW` gives it,
  and ends by restoring, by not restoring, by crashing, or by
  `TerminateProcess`.
- `mode.exe` logs the console's modes.

Everything is logged to `PROBE_LOG`, not the console, so the pseudo console's
rendering of the screen cannot garble it.
