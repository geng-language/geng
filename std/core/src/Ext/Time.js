// Time's externs (m1b-extern.md §H8 step 6; timers, m1b-source.md §SO15).

// `Posix` holds an `Int64` since `int64-migration.md` M3, and D74 makes an
// `Int64` a `BigInt`. `Date.now()` is a Number, so the conversion is written
// down here, where the kernel wrote it too.
function now(build, succeed, fail) {
  succeed(build(BigInt(Date.now())));
}

// `performance.now()` is on node and in browsers, where `process.hrtime` is
// node's alone. It is a Number of milliseconds with a fraction, from when the
// program started, and never goes backwards; `Time.monotonic` counts whole ones.
function monotonic(build, succeed, fail) {
  succeed(build(BigInt(Math.floor(performance.now()))));
}

// The offset now and the zone's eras, as `Time.fromHost` reads them (geng-lang
// `docs/time-zones.md` TZ4): `Date` knows the zone's rules but has no way to
// list them, so the offset is asked for each week from 1900 to 2100, and where
// it changes the change is found by halving to the minute. A change and its
// undoing within a week, which no zone has had since 1970, would be missed.
function here(build, succeed, fail) {
  var minute = 60000;
  var week = 7 * 24 * 60 * minute;
  // To the second and then floored to the minute, as `Time.fromTzif` does:
  // `getTimezoneOffset` truncates local mean time's seconds the other way.
  var offsetAt = function (ms) {
    var d = new Date(ms);
    var wall = Date.UTC(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds());
    return Math.floor((wall - ms) / minute);
  };
  var start = Date.UTC(1900, 0, 1);
  var end = Date.UTC(2101, 0, 1);
  var before = offsetAt(start);
  var lines = [String(offsetAt(Date.now())), "base " + before];
  for (var t = start + week; t <= end; t += week) {
    var offset = offsetAt(t);
    if (offset === before) continue;
    var lo = t - week;
    var hi = t;
    while (hi - lo > minute) {
      var mid = lo + Math.floor((hi - lo) / (2 * minute)) * minute;
      if (offsetAt(mid) === before) lo = mid;
      else hi = mid;
    }
    lines.push("era " + hi / minute + " " + offset);
    before = offset;
  }
  succeed(build(new TextEncoder().encode(lines.join("\n"))));
}

// The fallback's sign is the opposite of `here`'s. That is the kernel's, and
// `ZoneName`'s documentation shows it.
function getZoneName(name, offset, succeed, fail) {
  var zone;
  try {
    zone = name(Intl.DateTimeFormat().resolvedOptions().timeZone);
  } catch (e) {
    zone = offset(new Date().getTimezoneOffset());
  }
  succeed(zone);
}

// Each tick emits the time it fired at into the caller's source (D71), built
// by the Geng function it is handed, as the effect manager read `now` when it
// delivered one. It stops when the source is closed, which `emit` answers
// (D486, geng-lang `pre-m3-js.md` §JS10), as `geng_core_time:tick/3` does on the
// BEAM; before, the interval fired into a closed source until `main` ended.
function every(interval, ticks, build, succeed, fail) {
  var id = setInterval(function () {
    if (ticks.emit(build(BigInt(Date.now()))) === "closed") clearInterval(id);
  }, interval);
  succeed(id);
}

function cancel(id, succeed, fail) {
  clearInterval(id);
  succeed();
}
