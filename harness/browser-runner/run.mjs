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
// A page is settled when its text and HTML have not changed for SETTLE ms, or
// after LIMIT ms whatever it is doing, since a program that never ends (a TEA
// loop) is the usual browser program.
import { chromium, firefox, webkit } from "playwright";

const SETTLE = 250;
const LIMIT = 5000;
const engines = { chromium, firefox, webkit };

const [engine, url, actionsJson, server] = process.argv.slice(2);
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

const browser = await engines[engine].launch();
try {
  const page = await browser.newPage();
  const events = [];
  page.on("pageerror", (e) => events.push(`uncaught: ${e.message}`));
  page.on("console", (m) => {
    if (m.type() === "error") events.push(`console.error: ${m.text()}`);
  });
  if (server === "websocket") await page.routeWebSocket(/^wss?:\/\/geng\.test\//, serve);
  await page.goto(url);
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
}
