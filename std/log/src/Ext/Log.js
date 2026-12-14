// Log's externs on JavaScript (geng-lang m2-beam-toptier.md D441): one line
// on standard error, or in a browser the console method of its level.
//
// The threshold is notice, OTP's default, unless GENG_LOG_LEVEL names another
// level, read at the first line; setLevel moves it. A line is its time in
// UTC, its level, its message and its fields, which the Geng side renders only
// for a line `enabled` says is kept.

var LEVELS = ["emergency", "alert", "critical", "error", "warning", "notice", "info", "debug"];
var threshold = -1;

function currentThreshold() {
  if (threshold < 0) {
    var env = typeof process !== "undefined" && process.env ? process.env.GENG_LOG_LEVEL : undefined;
    var named = env ? LEVELS.indexOf(env.toLowerCase()) : -1;
    threshold = named >= 0 ? named : LEVELS.indexOf("notice");
  }
  return threshold;
}

function enabled(level, succeed, fail) {
  succeed(LEVELS.indexOf(level) <= currentThreshold());
}

function log(level, message, fields, rendered, succeed, fail) {
  var rank = LEVELS.indexOf(level);
  // The message's control characters escaped, so that it cannot start a line
  // of its own or reach a terminal as one (a security review's L8).
  var safe = String(message).replace(/[\u0000-\u001f\u007f]/g, function (c) {
    return c === "\n" ? "\\n" : c === "\r" ? "\\r" : c === "\t" ? "\\t" : "\\x" + c.charCodeAt(0).toString(16).padStart(2, "0");
  });
  var line = [new Date().toISOString(), level, safe].concat(rendered).join(" ");
  if (typeof process !== "undefined" && process.stderr) {
    process.stderr.write(line + "\n", function () {
      succeed({});
    });
    return;
  }
  var method = rank <= 3 ? console.error : rank === 4 ? console.warn : rank <= 6 ? console.info : console.debug;
  method.call(console, line);
  succeed({});
}

function setLevel(level, succeed, fail) {
  threshold = LEVELS.indexOf(level);
  succeed({});
}
