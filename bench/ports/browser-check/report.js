// The page's own code, in the position a real page's would be: after the
// bundle's <script> tag.
//
// Three things are recorded, and together they are the whole claim:
//
//   1. what the window `error` handler caught while the bundle was being
//      evaluated — installed before the bundle, so a throw there is its throw
//      and not something this file did;
//   2. whether `window.Gren` exists afterwards, which is what the last line of
//      the bundle assigns and therefore what a failed evaluation loses;
//   3. what happens when the page tries to start the program, which is all a
//      real page ever does with a Gren bundle.
//
// This file running at all is itself worth noticing: a classic script's
// uncaught exception aborts *that* script and nothing else, so later <script>
// tags still execute. What the bug destroys is not the page, it is `Gren`.

(function () {
  var rows = [];

  function row(label, value, ok) {
    rows.push({ label: label, value: value, ok: ok });
  }

  var caught = window.__loadError;
  if (caught) {
    row(
      "error while evaluating the bundle",
      caught.message +
        (caught.filename
          ? "  (" + caught.filename.split("/").pop() + ":" + caught.lineno + ")"
          : ""),
      false
    );
  } else {
    row("error while evaluating the bundle", "none", true);
  }

  var hasGren = typeof window.Gren !== "undefined";
  row(
    "window.Gren after the bundle",
    hasGren ? "defined" : "undefined — the bundle never reached its last line",
    hasGren
  );

  var started;
  var startedOk = false;
  try {
    var app = window.Gren.Ordering.init({});
    started = "ok, ports: " + Object.keys(app.ports || {}).join(", ");
    startedOk = true;
  } catch (e) {
    started = e.name + ": " + e.message;
  }
  row("Gren.Ordering.init({})", started, startedOk);

  row(
    "this file ran",
    "yes — a throw in one <script> does not stop the next one",
    true
  );

  // Over `file://` a browser treats each file as its own origin and mutes a
  // script's error message to "Script error." with no line number. The other
  // three rows are unaffected, and they are the ones that carry the claim.
  if (window.location.protocol === "file:") {
    row(
      "note",
      "opened over file:// — the browser mutes the message above. Serve the " +
        "directory over HTTP (python3 -m http.server) for the real one.",
      true
    );
  }

  var verdict = startedOk
    ? { text: "The program started. The port's var ran after the kernel chunk.", ok: true }
    : {
        text:
          "The bundle threw while it was being evaluated. Nothing on this " +
          "page can use Gren, because Gren was never assigned.",
        ok: false,
      };

  var out = document.getElementById("out");
  out.className = verdict.ok ? "verdict ok" : "verdict bad";
  out.textContent = verdict.text;

  var table = document.getElementById("rows");
  rows.forEach(function (r) {
    var tr = document.createElement("tr");
    var th = document.createElement("th");
    th.textContent = r.label;
    var td = document.createElement("td");
    td.textContent = r.value;
    td.className = r.ok ? "ok" : "bad";
    tr.appendChild(th);
    tr.appendChild(td);
    table.appendChild(tr);
  });
})();
