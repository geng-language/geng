// Browser's externs (geng-lang docs/browser.md §BR16): what the page says
// about the reader.

function languages(succeed, fail) {
  var nav = globalThis.navigator;
  var list = nav && nav.languages ? Array.prototype.slice.call(nav.languages) : [];
  if (list.length === 0 && nav && nav.language) {
    list = [nav.language];
  }
  succeed(list);
}
