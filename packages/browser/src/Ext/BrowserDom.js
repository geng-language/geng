// Browser.Dom's externs (geng-lang docs/browser.md §BR20). Each looks its
// element up by id when it runs; Browser.element starts a command after the
// view of its model is drawn (Dnene158), so no task waits for a frame. A
// missing element fails with notFound(id), built in Geng, since an error
// does not cross. focus checks document.activeElement afterward: focus() on
// a disabled, hidden or unfocusable element does nothing and says nothing,
// measured in the gate's three engines (§BR20.1). A record does not cross
// either (D192: --optimize renames its fields), so a Viewport or an Element
// is built by the function Geng hands over, from plain numbers.

function _BrowserDom_page(build) {
  var root = document.documentElement;
  return build(root.scrollWidth, root.scrollHeight, globalThis.scrollX, globalThis.scrollY, root.clientWidth, root.clientHeight);
}

function _BrowserDom_with(notFound, id, body, succeed, fail) {
  var element = document.getElementById(id);
  if (element === null) {
    fail(notFound(id));
    return;
  }
  succeed(body(element));
}

function _BrowserDom_focus(notFound, notFocusable, id, options, succeed, fail) {
  var element = document.getElementById(id);
  if (element === null) {
    fail(notFound(id));
    return;
  }
  element.focus(options);
  if (document.activeElement === element) {
    succeed({});
  } else {
    fail(notFocusable(id));
  }
}

function focus(notFound, notFocusable, id, succeed, fail) {
  _BrowserDom_focus(notFound, notFocusable, id, undefined, succeed, fail);
}

// preventScroll: Chrome 64, Firefox 68, Safari 15 (browser.md §BR22).
function focusWithoutScrolling(notFound, notFocusable, id, succeed, fail) {
  _BrowserDom_focus(notFound, notFocusable, id, { preventScroll: true }, succeed, fail);
}

// The text tasks. An input whose kind has no selection (email, number)
// answers null for selectionStart, in every engine; it and any element that
// is not an input or a textarea fail with notText. The browser counts in
// UTF-16 units, Geng's String in code points (§BR24): a place converts both
// ways, so an emoji is one character to the program.
function _BrowserDom_text(notFound, notText, id, body, succeed, fail) {
  var element = document.getElementById(id);
  if (element === null) {
    fail(notFound(id));
    return;
  }
  var tag = element.tagName;
  var start = null;
  try {
    start = tag === "INPUT" || tag === "TEXTAREA" ? element.selectionStart : null;
  } catch (e) {
    start = null;
  }
  if (start === null || start === undefined) {
    fail(notText(id));
    return;
  }
  succeed(body(element));
}

// Code points before the UTF-16 place `units` in `text`.
function _BrowserDom_points(text, units) {
  return Array.from(text.slice(0, units)).length;
}

// The UTF-16 place of the code point place `points` in `text`, the end when
// past it.
function _BrowserDom_units(text, points) {
  if (points <= 0) return 0;
  var all = Array.from(text);
  return all.slice(0, points).join("").length;
}

function select(notFound, notText, id, succeed, fail) {
  _BrowserDom_text(notFound, notText, id, function (element) {
    element.select();
    return {};
  }, succeed, fail);
}

function setSelection(notFound, notText, id, start, end, succeed, fail) {
  _BrowserDom_text(notFound, notText, id, function (element) {
    var value = element.value;
    var from = _BrowserDom_units(value, start);
    var to = _BrowserDom_units(value, Math.max(start, end));
    element.setSelectionRange(from, to);
    return {};
  }, succeed, fail);
}

function getSelection(build, notFound, notText, id, succeed, fail) {
  _BrowserDom_text(notFound, notText, id, function (element) {
    var value = element.value;
    return build(_BrowserDom_points(value, element.selectionStart), _BrowserDom_points(value, element.selectionEnd));
  }, succeed, fail);
}

function blur(notFound, id, succeed, fail) {
  _BrowserDom_with(notFound, id, function (element) {
    element.blur();
    return {};
  }, succeed, fail);
}

function scrollIntoView(notFound, id, succeed, fail) {
  _BrowserDom_with(notFound, id, function (element) {
    element.scrollIntoView({ block: "nearest", inline: "nearest" });
    return {};
  }, succeed, fail);
}

function getViewport(build, succeed, fail) {
  succeed(_BrowserDom_page(build));
}

function getViewportOf(build, notFound, id, succeed, fail) {
  _BrowserDom_with(notFound, id, function (element) {
    return build(element.scrollWidth, element.scrollHeight, element.scrollLeft, element.scrollTop, element.clientWidth, element.clientHeight);
  }, succeed, fail);
}

function setViewport(x, y, succeed, fail) {
  globalThis.scrollTo(x, y);
  succeed({});
}

function setViewportOf(notFound, id, x, y, succeed, fail) {
  _BrowserDom_with(notFound, id, function (element) {
    element.scrollLeft = x;
    element.scrollTop = y;
    return {};
  }, succeed, fail);
}

function getElement(build, buildPage, notFound, id, succeed, fail) {
  _BrowserDom_with(notFound, id, function (element) {
    var box = element.getBoundingClientRect();
    var x = box.left + globalThis.scrollX;
    var y = box.top + globalThis.scrollY;
    return build(x, y, box.width, box.height, _BrowserDom_page(buildPage));
  }, succeed, fail);
}
