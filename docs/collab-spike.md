# The collaboration site's first spike, from Geng's side

Status: **built and measured 2026-11-05.** D1066's application,
`~/prj/hangil-collab`, whose plan (`PLANNING.md` §3.17) starts with a spike:
a small model in Geng compiled to JavaScript and to the BEAM, an Erlang
shell, a WebSocket, PostgreSQL, a release and a deploy. It is in
`hangil-collab/spike/beam/`, with its own `FINDINGS.md` for the
application's side; this is Geng's.

Governing decisions: **D1066**, **D1092–D1102** (the browser package and
`Source.emit`), **D436** (a tree in Geng), **D437–D438** (`geng release` and
its upgrade), **D367** (the shapes that cross to Erlang), **D418**
(`erlang-libraries`). The application's own choices are its decision 21:
the server in Geng wherever it can be, JSON text for now, server-ordered
changes with a rebase in shared Geng code.

---

## CS1 · What was built

| part | what | size |
|---|---|---|
| `model/`, a package with `runtime = "any"` | `Collab.Board` (notes, changes, `apply`), `Collab.Protocol` (JSON both ways), `Collab.Sync` (a page's copy and its rebase) | 401 lines of Geng, compiled into both |
| `web/` | a `Browser.element`: notes added, dragged, retyped, deleted; `WebSocket` as a `Command.listen` listener; `Browser.Events` for the drag | 348 lines of Geng, 9 of JavaScript |
| `server/` | an OTP application whose tree is Geng (`Supervisor.dynamic "boards"` and a worker that starts cowboy); one `Beam.Server` per board, started by `Supervisor.startChild` when first opened, which reads its log, orders changes, writes each before sending it, and watches its subscribers with `monitorMessage` | 382 lines of Geng |
| `server/src/Ext/` | cowboy's WebSocket handler, which runs `Collab.Server.Socket`'s tasks with `geng_rt:run`, and epgsql | 100 lines of Erlang |

Every library and tool was used as it stands, with no change to geng-lang.

## CS2 · What was measured

- **Two browsers and the server agree**, in Chromium, Firefox and WebKit, 36
  checks, four runs in a row: the same Geng `Collab.Board.apply` on both
  ends, and `Collab.Sync`'s rebase converging, through two adds and two
  edits of one note at the same moment.
- **A board process killed** from outside: its WebSocket handlers see it
  end and close their pages (1011); the pages reconnect, the supervisor has
  started the board again, and it reads its log back. The server stopped
  and started: the same.
- **`geng release`** made a release with ERTS, cowboy, ranch, cowlib,
  epgsql and their closure, from `erlang-libraries` with no extra
  configuration. Deployed by copying the release directory, started with
  `bin/collab daemon`, then **upgraded twice on the running node**
  (0.1.0 → 0.1.1 → 0.1.2), `release_handler:which_releases()` showing
  0.1.2 permanent and both earlier ones old, each new version's behaviour
  live after it.

## CS3 · What it found that is Geng's

Not registered: for Gilbert to take into `open-items.md`, or not.

1. **No `priv/`.** An application's static files (here the page) have
   nowhere to go in a Geng build, which `m2-otp-app.md` already says ("`priv/`
   has no user"). This is its first user. The spike serves the page from a
   directory beside the release, named by an environment variable. Wanted:
   a manifest key that copies a directory into the application's `priv/`,
   found from Erlang with `code:priv_dir/1`. **Gilbert, 2026-11-05: later,
   and for the general case**: everything a web application serves (HTML,
   CSS, JavaScript, fonts, pictures), of which `priv/` is one answer.
2. **A dynamic child is an atom.** `Supervisor.startChild` registers the
   child under its id, an atom, so a process per board costs an atom per
   board for the node's life. Bounded for a pilot; not for a site. Wanted: a
   dynamic child with no registered name, and a registry keyed by string
   (over `Beam.Table` or `pg`), so a program can have a process per user,
   per board or per document. **Gilbert, 2026-11-05: the real program
   needs it**, so it comes before collab's step 1 (the walking skeleton).
   **Built 2026-11-07 as Dgmk2** (`m2-beam-toptier.md` §TT49):
   `Supervisor.registry`, `Supervisor.withRegistry`, `Beam.Registry`.
3. **An upgrade restarts every board.** D438's `restart_application` is
   the only upgrade, so every connection drops (the boards come back from
   their log, so nothing is lost). D458's migration is built for a server's
   state; an upgrade that keeps the boards running is what would use it, and
   is worth measuring when the application has real users.
4. **The tarball is not an installation.** `geng release`'s tarball has
   no start script, so a first deploy copies the release directory and only
   later ones copy the tarball. Correct, as relx's is; one line in the
   documentation would have saved the try.

Two that are not Geng's to change, but cost time: **`{}` reaches Erlang as
`#{}`** (D367: a record is a map, and the empty record an empty map), so glue
that matches `{ok, {}}` crashes, with a clear `badmatch`; and the browser
package's WebSocket being text only (§BR13) is what keeps the spike on JSON.

## CS4 · What it says about the targets

- **Geng on both ends works as designed.** The model was written once, and
  nothing in it knows where it runs. The only code that differs is what
  should: the page and the board process.
- **The BEAM side has what a server like this needs**: a tree, dynamic
  children, servers with casts, calls and monitors, typed calls, externs to
  any Erlang library with values checked as they cross, and a release with
  upgrades. Of `beam-production.md` §4's list, the one this spike would have
  used and did not find is a registry (CS3 item 2).
- **The browser side** carried a real page with drag, typing, a WebSocket and
  reconnects, on the package as step 5 left it.
