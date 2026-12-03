# `VirtualDom`'s script and `javascript:` guards can be stepped around

**Repository:** `gren-lang/browser`
**Found against:** `gren` 0.6.6, `gren-lang/browser` 6.0.4 (and `main` at `ee8f075`), `gren-lang/core` 7.6.1; Chromium, Firefox and WebKit from Playwright 1.64.1
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-30-virtualdom-xss-guards
**Filed:** [browser#108](https://github.com/gren-lang/browser/issues/108), 2026-12-03.

`VirtualDom` keeps a view from running script: `node` turns a `script` tag
into `p`, `property` and `attribute` blank a value starting with
`javascript:` or `data:text/html`, and `attribute` renames a key starting
with `on`. Three ways past them, each of which runs script a view was
supposed to be unable to run:

| view | guard | in the page |
|---|---|---|
| `Attributes.href "javascript:console.log('link 1 ran')"` | blanked | `href=""` |
| `Attributes.href "\u{0001}javascript:console.log('link 2 ran')"` | kept | runs on click |
| `Attributes.href "java\tscript:console.log('link 3 ran')"` | kept | runs on click |
| `Html.node "SCRIPT" [] [ Html.text "console.log('the SCRIPT element ran')" ]` | kept | a `<script>` that runs |
| `Html.iframe [ Attributes.attribute "srcdoc" "<script>console.log('the srcdoc ran')</script>" ] []` | kept | an iframe whose script runs |

Why each is kept, and why the browser runs it anyway:

- **Link 2, a leading control character.** The guard's `\s*` does not
  match U+0001, so the value does not start with `javascript:` to it. The
  browser's URL parser strips leading and trailing C0 controls and spaces
  before it reads the scheme, so to the browser it is a `javascript:` URL.
- **Link 3, a tab inside the scheme.** `java\tscript:` does not match
  `javascript:`. The URL parser removes every tab, CR and LF before it
  reads the scheme, so to the browser it is a `javascript:` URL.
- **`SCRIPT`.** The guard compares the tag with `"script"` exactly. The
  browser matches element names without case, so `SCRIPT` is a script
  element.
- **`srcdoc`.** No guard looks at it. It is a page of HTML, the same thing
  as `innerHTML`, which `property` already refuses.

With a link's URL or a `srcdoc` taken from user input, each is an XSS.

## Reproduction

`./run.sh` builds `src/Main.gren` with `--optimize` into `main.js`, which
`index.html` loads. Open `index.html` in a browser and its console, then click
link 2 and link 3.

This is what a Playwright script printed for the page, the same in Chromium,
Firefox and WebKit: each console message, each link's `href` attribute (as a
JSON string), and the clicks on links 2 and 3:

```
console: the SCRIPT element ran
console: the srcdoc ran
link 1 href: ""
link 2 href: "\u0001javascript:console.log('link 2 ran')"
click link 2
console: link 2 ran
link 3 href: "java\tscript:console.log('link 3 ran')"
click link 3
console: link 3 ran
```

In the page, the `SCRIPT` node is a `<script>` element, and the iframe has its
`srcdoc` attribute.

### Without `--optimize`

Built without `--optimize`, `href` does not stop link 1 either: the same
script printed `link 1 href: "javascript:console.log('link 1 ran')"`, and
clicking it printed `console: link 1 ran`, in all three engines. `property`
hands `noJavaScriptOrHtmlUri` the `Json.Encode.Value`, which a debug build
wraps in an object, so the regular expression tests `"[object Object]"`.
`attribute` passes a plain string and is checked in both builds.

## Cause

`Gren/Kernel/VirtualDom.js`:

```js
function _VirtualDom_noScript(tag) {
  return tag == "script" ? "p" : tag;
}
function _VirtualDom_noOnOrFormAction(key) {
  return /^(on|formAction$)/i.test(key) ? "data-" + key : key;
}
function _VirtualDom_noInnerHtmlOrFormAction(key) {
  return key == "innerHTML" || key == "outerHTML" || key == "formAction"
    ? "data-" + key
    : key;
}
function _VirtualDom_noJavaScriptOrHtmlUri__PROD(value) {
  return /^\s*(javascript:|data:text\/html)/i.test(value) ? "" : value;
}
```

`\s` does not match U+0001, and nothing removes a tab from inside the scheme.

## Fix

Read the URL as the URL parser does, match the tag without case, and keep
`srcdoc` out as `innerHTML` is:

```js
function _VirtualDom_noScript(tag) {
  return String(tag).toLowerCase() == "script" ? "p" : tag;
}
function _VirtualDom_noOnOrFormAction(key) {
  return /^(on|formAction$|srcdoc$)/i.test(key) ? "data-" + key : key;
}
function _VirtualDom_noInnerHtmlOrFormAction(key) {
  return key == "innerHTML" || key == "outerHTML" || key == "formAction" || key == "srcdoc"
    ? "data-" + key
    : key;
}
function _VirtualDom_noJavaScriptOrHtmlUri__PROD(value) {
  var url = String(value)
    .replace(/^[\u0000- ]+|[\u0000- ]+$/g, "")
    .replace(/[\t\n\r]/g, "");
  return /^(javascript:|data:text\/html)/i.test(url) ? "" : value;
}
```

(and the same test in the `__DEBUG` variant). Patched into the built
`main.js` by hand, all three links have `href=""`, nothing is logged, the
`SCRIPT` node is a `<p>`, and the iframe's attribute is `data-srcdoc`, in all
three engines.

## In this project

Found by the security review of 2026-11-30 (`docs/security-review-2026-11-30.md` L3). The fork's guards, `packages/browser/src/Ext/VirtualDom.js` ("security review"), are the fix below. The debug-build hole under "Without `--optimize`" was found writing this report; the fork's `property` (`Ext/VirtualDom.js`) parses the value's JSON and checks the string, so it does not have it (read, not run). Whether it is its own report is for review, since fixing the three guards leaves it standing.
