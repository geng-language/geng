// Loads one page in one engine and prints what it shows (harness/browser.py,
// D1098): the body's text once it has stopped changing, then a line for each
// uncaught error and each console.error, in the order they happened, then
// "--- html" and the body's HTML without its scripts.
//
//   node run.mjs ENGINE URL [ACTIONS] [SERVER]
//
// ACTIONS is a case's JSON list (browser.md §BR10), each done in order once
// the page has settled:
//
//   { "click": "#plus" }               a click on the element
//   { "fill": ["#name", "text"] }      the input's value replaced, with its input event
//   { "press": ["#name", "Enter"] }    a key pressed while it has focus
//   { "check": "#agree" }              a checkbox checked
//   { "key": "a" }                     a key pressed with nothing focused
//   { "resize": [640, 480] }           the window's inner size changed
//   { "wait": "#done" }                until the element exists
//   { "server-send": "text" }          the WebSocket server sends to the last connection
//   { "server-close": [4001, "bye"] }  and closes it, with a code and reason
//   { "back": true }                   the browser's Back
//   { "forward": true }                the browser's Forward
//   { "reload": true }                 the browser's reload
//   { "scroll": 600 }                  the window scrolled to this many pixels down
//   { "media": { "colorScheme": "dark" } }  the reader's settings changed (Page.emulateMedia)
//
// With SERVER "websocket" (a case's "websocket-server": true), the page's
// WebSockets to ws://geng.test/ reach a server inside the runner, not the
// network (Page.routeWebSocket), so a case needs none of its own. It answers
// each message with "echo: " and the message, and closes a connection to
// ws://geng.test/refuse at once with code 4004. Only such a case has it,
// since Playwright puts a WebSocket of its own in the page to do it, and
// that one neither refuses a URL the browser's own refuses nor reports
// anything for a URL it does not route.
//
// With SERVER "http" (a case's "http-server": true, browser.md §BR18), the
// page is not loaded from its file but from a node HTTP server in the runner,
// http://127.0.0.1:8781/, which serves the page's directory, and a second
// one, http://127.0.0.1:8782/, plays another origin. Playwright's page.route
// would need no ports, but it skips CORS entirely (§BR18.1), and a case is
// to show what CORS refuses. Both servers answer these paths:
//
//   /text      "héllo" as UTF-8 text, with a header x-dup sent twice (a, b)
//   /json      {"word":"geng","count":3}
//   /bytes     the bytes FF 00 C3 28
//   /missing   404 "Not Here", with the body "nope"
//   /redirect  302 to /text
//   /slow      "late", after 3 s
//   /echo      the request as JSON: method, content-type, x-geng, the body's
//              length and its bytes in hex
//
// and the other origin allows the page to read its answers (CORS) only
// under /open/, as /open/text. The page's origin also serves the page itself
// at every path under /app/, as a server for a program that routes does, so a
// reload at an address the program pushed finds it again, and /elsewhere is a
// plain page that says "elsewhere" (browser.md §BR23.4). Nothing listens on
// 8783, for a refused connection (port 1 is one Chromium refuses as unsafe
// without trying).
//
// A page is settled when its text and HTML have not changed for SETTLE ms, or
// after LIMIT ms whatever it is doing, since a program that never ends (a TEA
// loop) is the usual browser program.
import { chromium, firefox, webkit } from "playwright";
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const SETTLE = 250;
const LIMIT = 5000;
const engines = { chromium, firefox, webkit };

// `before` is a case's script run in the page ahead of the page's own, to
// make the page older or poorer than the engine is (browser.md §BR19).
const [engine, url, actionsJson, server, before] = process.argv.slice(2);
const actions = actionsJson ? JSON.parse(actionsJson) : [];

function shown(page) {
  return page.evaluate(() => {
    const body = document.body.cloneNode(true);
    for (const script of body.querySelectorAll("script")) script.remove();
    for (const child of [...body.childNodes]) {
      if (child.nodeType === 3 && child.textContent.trim() === "") child.remove();
    }
    return { text: document.body.innerText, html: body.innerHTML.trim() };
  });
}

async function settle(page) {
  const start = Date.now();
  let last = null;
  let since = Date.now();
  while (Date.now() - start < LIMIT) {
    const now = await shown(page);
    const key = now.text + "\u0000" + now.html;
    if (last === null || key !== last.key) {
      last = { key, ...now };
      since = Date.now();
    } else if (Date.now() - since >= SETTLE) {
      break;
    }
    await page.waitForTimeout(25);
  }
  return last;
}

async function act(page, action) {
  if ("click" in action) await page.click(action.click);
  else if ("fill" in action) await page.fill(action.fill[0], action.fill[1]);
  else if ("press" in action) await page.press(action.press[0], action.press[1]);
  else if ("check" in action) await page.check(action.check);
  else if ("key" in action) await page.keyboard.press(action.key);
  else if ("resize" in action) await page.setViewportSize({ width: action.resize[0], height: action.resize[1] });
  else if ("wait" in action) await page.waitForSelector(action.wait, { state: "attached", timeout: LIMIT });
  else if ("server-send" in action) sockets.at(-1).send(action["server-send"]);
  else if ("back" in action) await page.goBack({ waitUntil: "commit" });
  else if ("forward" in action) await page.goForward({ waitUntil: "commit" });
  else if ("reload" in action) await page.reload();
  else if ("media" in action) await page.emulateMedia(action.media);
  else if ("scroll" in action) await page.evaluate((y) => window.scrollTo(0, y), action.scroll);
  else if ("server-close" in action)
    await sockets.at(-1).close({ code: action["server-close"][0], reason: action["server-close"][1] });
  else throw new Error("unknown action " + JSON.stringify(action));
}

const sockets = [];

function serve(ws) {
  if (new URL(ws.url()).pathname === "/refuse") {
    ws.close({ code: 4004, reason: "refused" });
    return;
  }
  sockets.push(ws);
  ws.onMessage((message) => ws.send("echo: " + message));
}

const PAGE_PORT = 8781;
const OTHER_PORT = 8782;

function answer(dir, other, pageFile) {
  return (req, res) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => {
      const body = Buffer.concat(chunks);
      let p = new URL(req.url, "http://x").pathname;
      if (other) {
        if (p.startsWith("/open/")) {
          res.setHeader("access-control-allow-origin", "*");
          p = p.slice("/open".length);
        }
      }
      if (p === "/text") {
        res.setHeader("content-type", "text/plain; charset=utf-8");
        res.setHeader("x-dup", "a");
        res.appendHeader("x-dup", "b");
        res.end("héllo");
      } else if (p === "/json") {
        res.setHeader("content-type", "application/json");
        res.end('{"word":"geng","count":3}');
      } else if (p === "/bytes") {
        res.setHeader("content-type", "application/octet-stream");
        res.end(Buffer.from([0xff, 0x00, 0xc3, 0x28]));
      } else if (p === "/missing") {
        res.statusCode = 404;
        res.statusMessage = "Not Here";
        res.end("nope");
      } else if (p === "/redirect") {
        res.statusCode = 302;
        res.setHeader("location", "/text");
        res.end();
      } else if (p === "/slow") {
        setTimeout(() => res.end("late"), 3000);
      } else if (p === "/echo") {
        res.setHeader("content-type", "application/json");
        res.end(
          JSON.stringify({
            method: req.method,
            type: req.headers["content-type"] || "",
            geng: req.headers["x-geng"] || "",
            length: body.length,
            hex: body.toString("hex"),
          }),
        );
      } else if (!other && p.startsWith("/app/")) {
        // a script the page loads by a relative path, or the page itself
        const own = path.basename(p);
        const script = /^[\w.-]+\.js$/.test(own) && fs.existsSync(path.join(dir, own));
        res.setHeader("content-type", script ? "text/javascript" : "text/html; charset=utf-8");
        res.end(fs.readFileSync(path.join(dir, script ? own : pageFile)));
      } else if (!other && p === "/elsewhere") {
        res.setHeader("content-type", "text/html; charset=utf-8");
        res.end("<!DOCTYPE html><html><body><p>elsewhere</p></body></html>");
      } else if (!other && /^\/[\w.-]+$/.test(p) && fs.existsSync(path.join(dir, p))) {
        res.setHeader("content-type", p.endsWith(".html") ? "text/html; charset=utf-8" : "text/javascript");
        res.end(fs.readFileSync(path.join(dir, p)));
      } else {
        res.statusCode = 404;
        res.end();
      }
    });
  };
}

function listen(port, handler) {
  return new Promise((resolve, reject) => {
    const s = http.createServer(handler);
    s.on("error", reject);
    s.listen(port, "127.0.0.1", () => resolve(s));
  });
}

const servers = [];
let pageUrl = url;
if (server === "http") {
  const file = fileURLToPath(url);
  servers.push(await listen(PAGE_PORT, answer(path.dirname(file), false, path.basename(file))));
  servers.push(await listen(OTHER_PORT, answer(null, true)));
  pageUrl = `http://127.0.0.1:${PAGE_PORT}/${path.basename(file)}`;
}

const browser = await engines[engine].launch();
// What engine ran, for browser.py to name beside the floors the notes promise
// (releasing.md §RL23 item 13).
process.stderr.write(`engine version: ${browser.version()}\n`);
try {
  const page = await browser.newPage();
  const events = [];
  page.on("pageerror", (e) => events.push(`uncaught: ${e.message}`));
  page.on("console", (m) => {
    if (m.type() === "error") events.push(`console.error: ${m.text()}`);
  });
  if (before) await page.addInitScript(before);
  if (server === "websocket") await page.routeWebSocket(/^wss?:\/\/geng\.test\//, serve);
  await page.goto(pageUrl);
  let last = await settle(page);
  for (const action of actions) {
    await act(page, action);
    last = await settle(page);
  }
  let out = last.text.endsWith("\n") || last.text === "" ? last.text : last.text + "\n";
  for (const e of events) out += e + "\n";
  out += "--- html\n" + (last.html === "" ? "" : last.html + "\n");
  process.stdout.write(out);
} finally {
  await browser.close();
  for (const s of servers) s.close();
}
