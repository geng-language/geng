// Row 03 (geng-lang releasing.md RL20): does the node fork's cmd quoting keep
// an argument whole, and keep it from running, for a batch file found by
// PATHEXT, one named with its extension, and an .exe? Run on Windows, with
// this directory and the fork's src/Ext/ChildProcess.js copied together:
//
//     node test.js ChildProcess.js
//
// It prints a line per target and argument, then the number that came back
// changed or ran a planted `echo PWNED>file`; 0 is the pass.
var fs = require("fs"), path = require("path"), cp = require("child_process");
var src = fs.readFileSync(path.join(__dirname, process.argv[2] || "ChildProcess.js"), "utf8");
var m = {}; new Function("require", "process", "m", src + "\nm.commandLine = commandLine;")(require, process, m);
var dir = __dirname;
var payloads = [
  'plain', 'a b', '', 'a"b', 'a"&echo PWNED1>pwned1.txt', 'x & echo PWNED2>pwned2.txt',
  'a\\"&echo PWNED3>pwned3.txt', '%PATH%', '%%', '!x!', '^', '(a)', 'a|echo PWNED4>pwned4.txt',
  'c:\\dir\\', '"&echo PWNED5>pwned5.txt&"', 'a\\', '<x>', '%~dp0', 'a,b;c=d',
];
var targets = [["args (found by PATHEXT)", "args"], ["args.cmd (a batch shim)", '"' + path.join(dir, "args.cmd") + '"'], ["node.exe", 'node "' + path.join(dir, "printargs.js") + '"']];
var bad = 0;
for (var [tname, prog] of targets) {
  for (var p of payloads) {
    fs.readdirSync(dir).filter(f => f.startsWith("pwned")).forEach(f => fs.unlinkSync(path.join(dir, f)));
    var line = m.commandLine(prog, [p], true);
    var out;
    try { out = cp.execSync(line, { cwd: dir, shell: true, encoding: "utf8" }); } catch (e) { out = "ERROR " + (e.stdout || "") + e.message.split("\n")[0]; }
    var got; try { got = JSON.parse(out)[0]; } catch (e) { got = undefined; }
    var ran = fs.readdirSync(dir).filter(f => f.startsWith("pwned"));
    var ok = got === p && ran.length === 0;
    if (!ok) bad++;
    console.log((ok ? "ok  " : "BAD ") + tname + " " + JSON.stringify(p) + " -> " + (got === undefined ? out.trim() : JSON.stringify(got)) + (ran.length ? "  RAN: " + ran.join(",") : ""));
  }
}
console.log(bad + " bad");
