// Browser.Navigation's externs (geng-lang docs/browser.md §BR23). Changes of
// address come from the Navigation API's navigate event, which fires once for
// a link, a form, history.pushState and replaceState, and Back and Forward,
// and never for an <a> with no href, a Ctrl-click or target="_blank"
// (measured in three engines, §BR23.1). An error and a Url are built in Geng
// (D192): the externs are handed the constructors, and answer strings.

// Set while this file changes the address itself: pushUrl and replaceUrl
// ("own": reported, not taken over, so the page does not scroll) and load
// ("leaving": neither). navigate fires within pushState and assign.
var _BrowserNavigation_own = false;
var _BrowserNavigation_leaving = false;

var _BrowserNavigation_drawnKey = Symbol.for("geng.browser.drawn");

function _BrowserNavigation_afterDraw() {
  return new Promise(function (resolve) {
    var waiting = globalThis[_BrowserNavigation_drawnKey] || [];
    waiting.push(resolve);
    globalThis[_BrowserNavigation_drawnKey] = waiting;
  });
}

function address(succeed, fail) {
  succeed(globalThis.location.href);
}

// The URL a string names, resolved as a link's href is, or null.
function _BrowserNavigation_resolve(url) {
  try {
    return new URL(url, globalThis.location.href);
  } catch (e) {
    return null;
  }
}

function _BrowserNavigation_change(notAUrl, otherOrigin, refused, url, replace, succeed, fail) {
  var target = _BrowserNavigation_resolve(url);
  if (target === null) {
    fail(notAUrl(url));
    return;
  }
  if (target.origin !== globalThis.location.origin) {
    fail(otherOrigin(target.href));
    return;
  }
  _BrowserNavigation_own = true;
  try {
    if (replace) {
      globalThis.history.replaceState(null, "", target.href);
    } else {
      globalThis.history.pushState(null, "", target.href);
    }
  } catch (e) {
    fail(refused(e && e.message ? e.message : String(e)));
    return;
  } finally {
    _BrowserNavigation_own = false;
  }
  succeed({});
}

function pushUrl(notAUrl, otherOrigin, refused, url, succeed, fail) {
  _BrowserNavigation_change(notAUrl, otherOrigin, refused, url, false, succeed, fail);
}

function replaceUrl(notAUrl, otherOrigin, refused, url, succeed, fail) {
  _BrowserNavigation_change(notAUrl, otherOrigin, refused, url, true, succeed, fail);
}

function back(succeed, fail) {
  globalThis.history.back();
  succeed({});
}

function forward(succeed, fail) {
  globalThis.history.forward();
  succeed({});
}

// Leave the page for this URL. A URL that differs from the page's only in
// its fragment would only scroll, so the page is reloaded at it (Elm 128).
function load(notAUrl, url, succeed, fail) {
  var target = _BrowserNavigation_resolve(url);
  if (target === null) {
    fail(notAUrl(url));
    return;
  }
  var here = new URL(globalThis.location.href);
  here.hash = "";
  var there = new URL(target.href);
  there.hash = "";
  _BrowserNavigation_leaving = true;
  if (here.href === there.href && target.hash !== "") {
    globalThis.history.replaceState(null, "", target.href);
    globalThis.location.reload();
  } else {
    globalThis.location.assign(target.href);
  }
}

function reload(succeed, fail) {
  _BrowserNavigation_leaving = true;
  globalThis.location.reload();
}

// Whether the navigation came from a link or form the program takes over:
// links = 0 all, 1 those under the prefix, 2 none.
function _BrowserNavigation_takes(links, prefix, destination) {
  if (links === 0) return true;
  if (links === 2) return false;
  return new URL(destination).pathname.indexOf(prefix) === 0;
}

function _BrowserNavigation_how(type) {
  return type === "replace" ? 1 : type === "traverse" ? 2 : 0;
}

// run builds the program's message from the address and how it changed
// (0 pushed, 1 replaced, 2 traversed), or nothing when the address does not
// parse as a Url: a handle as Browser.Events' handled and none are.
// Without the Navigation API it hears nothing and takes nothing over: the
// program's links load pages (§BR23.4).
function onChange(links, prefix, run, source, succeed, fail) {
  var navigation = globalThis.navigation;
  if (!navigation) {
    succeed({ stop: function () {} });
    return;
  }
  function report(event) {
    var result = run(event.destination.url, _BrowserNavigation_how(event.navigationType));
    if (result.has) {
      source.emit(result.message);
    }
  }
  function heard(event) {
    if (_BrowserNavigation_leaving || !event.canIntercept) return;
    if (event.navigationType === "reload") return;
    if (event.downloadRequest !== null) return;
    var from = event.sourceElement;
    if (from && from.hasAttribute && from.hasAttribute("download")) return;
    if (event.formData) return;
    if (_BrowserNavigation_own || event.hashChange) {
      report(event);
      return;
    }
    if (event.destination.sameDocument) {
      if (event.navigationType !== "traverse") {
        report(event);
        return;
      }
    } else if (event.navigationType === "traverse" || !_BrowserNavigation_takes(links, prefix, event.destination.url)) {
      return;
    }
    // Taken over: the address changes with no load, and the scroll is the
    // browser's (to the top, a fragment, or where Back left it) once the view
    // of the change is drawn. The wait begins here, before the change is
    // sent: intercept calls its handler later, after the program may have
    // drawn it already.
    var drawn = _BrowserNavigation_afterDraw();
    event.intercept({
      handler: function () {
        return drawn;
      },
    });
    report(event);
  }
  navigation.addEventListener("navigate", heard);
  succeed({
    stop: function () {
      navigation.removeEventListener("navigate", heard);
    },
  });
}

function supported(succeed, fail) {
  succeed(!!globalThis.navigation);
}

function remove(handle, succeed, fail) {
  handle.stop();
  succeed({});
}

function handled(message) {
  return { has: true, message: message };
}

function none(_) {
  return { has: false, message: null };
}
