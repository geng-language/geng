// Browser.Clipboard's extern (geng-lang docs/browser.md §BR24). The
// clipboard API needs a secure page (https or localhost); elsewhere the text
// is copied from a hidden text area with execCommand, which every engine
// still does, and so is text the API refuses. Both failing fails with the
// browser's reason.

function _BrowserClipboard_old(text) {
  var area = document.createElement("textarea");
  area.value = text;
  area.setAttribute("readonly", "");
  area.style.position = "fixed";
  area.style.top = "0";
  area.style.left = "0";
  area.style.opacity = "0";
  var focused = document.activeElement;
  document.body.appendChild(area);
  area.select();
  var done = false;
  try {
    done = document.execCommand("copy");
  } finally {
    document.body.removeChild(area);
    if (focused && focused.focus) focused.focus();
  }
  return done;
}

function _BrowserClipboard_fallback(refused, text, why, succeed, fail) {
  var done = false;
  var reason = why || "the browser did not copy";
  try {
    done = _BrowserClipboard_old(text);
  } catch (e) {
    reason = e && e.message ? e.message : String(e);
  }
  if (done) {
    succeed({});
  } else {
    fail(refused(reason));
  }
}

// The clipboard API first, where the page has it; when it refuses (headless
// Chromium reports clipboard-write as "prompt" and rejects with
// NotAllowedError, §BR24), the hidden text area, while the click that asked
// is still recent enough to allow it.
function copy(refused, text, succeed, fail) {
  var clipboard = globalThis.navigator && navigator.clipboard;
  if (globalThis.isSecureContext && clipboard && clipboard.writeText) {
    clipboard.writeText(text).then(
      function () {
        succeed({});
      },
      function (e) {
        _BrowserClipboard_fallback(refused, text, e && e.message ? e.message : String(e), succeed, fail);
      }
    );
    return;
  }
  _BrowserClipboard_fallback(refused, text, null, succeed, fail);
}
