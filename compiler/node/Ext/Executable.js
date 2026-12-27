// A program's file that its owner may execute (geng-lang m4-self-host.md
// §SH73): the mode it has, which is the umask's, and the owner's execute bit,
// as the compiler binary's `setOwnerExecutable` gave it.
var fs = require("node:fs");

function make(path, succeed, fail) {
  fs.stat(path, function (err, stats) {
    if (err) return fail(String(err.message));
    fs.chmod(path, (stats.mode & 0o777) | 0o100, function (err2) {
      if (err2) return fail(String(err2.message));
      succeed({});
    });
  });
}
