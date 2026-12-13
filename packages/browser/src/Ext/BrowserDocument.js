// Browser.Document's externs (geng-lang docs/browser.md §BR24).

function setTitle(title, succeed, fail) {
  document.title = title;
  succeed({});
}

function setLanguage(tag, succeed, fail) {
  document.documentElement.lang = tag;
  succeed({});
}
