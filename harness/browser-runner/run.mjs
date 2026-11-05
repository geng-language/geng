// Loads one page in one engine and prints what it shows (harness/browser.py,
// D1078): the body's text once it has stopped changing, then a line for each
// uncaught error and each console.error, in the order they happened, then
// "--- html" and the body's HTML without its scripts.
//
//   node run.mjs ENGINE URL
//
// A page is settled when its text has not changed for SETTLE ms, or after
// LIMIT ms whatever it is doing, since a program that never ends (a TEA loop)
// is the usual browser program.
import { chromium, firefox, webkit } from "playwright";

const SETTLE = 250;
const LIMIT = 5000;
const engines = { chromium, firefox, webkit };

const [engine, url] = process.argv.slice(2);
const browser = await engines[engine].launch();
try {
  const page = await browser.newPage();
  const events = [];
  page.on("pageerror", (e) => events.push(`uncaught: ${e.message}`));
  page.on("console", (m) => {
    if (m.type() === "error") events.push(`console.error: ${m.text()}`);
  });
  await page.goto(url);
  const start = Date.now();
  let last = null;
  let since = Date.now();
  while (Date.now() - start < LIMIT) {
    const text = await page.evaluate(() => document.body.innerText);
    if (text !== last) {
      last = text;
      since = Date.now();
    } else if (Date.now() - since >= SETTLE) {
      break;
    }
    await page.waitForTimeout(25);
  }
  let out = last.endsWith("\n") || last === "" ? last : last + "\n";
  for (const e of events) out += e + "\n";
  // The DOM itself, so that what a page does not show (an attribute, a style,
  // a property that reflects) is held too. The scripts are left out, since the
  // page and the script shapes load the program differently.
  const html = await page.evaluate(() => {
    const body = document.body.cloneNode(true);
    for (const script of body.querySelectorAll("script")) script.remove();
    for (const child of [...body.childNodes]) {
      if (child.nodeType === 3 && child.textContent.trim() === "") child.remove();
    }
    return body.innerHTML.trim();
  });
  out += "--- html\n" + (html === "" ? "" : html + "\n");
  process.stdout.write(out);
} finally {
  await browser.close();
}
