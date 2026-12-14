// Browser.Media's externs (geng-lang docs/browser.md §BR24): matchMedia, and
// its change event. A string that is not a media query parses as "not all",
// which never matches.

function matches(query, succeed, fail) {
  succeed(globalThis.matchMedia(query).matches);
}

function onChange(query, tagger, source, succeed, fail) {
  var list = globalThis.matchMedia(query);
  function changed(e) {
    source.emit(tagger(e.matches));
  }
  list.addEventListener("change", changed);
  succeed({
    stop: function () {
      list.removeEventListener("change", changed);
    },
  });
}

function remove(handle, succeed, fail) {
  handle.stop();
  succeed({});
}
