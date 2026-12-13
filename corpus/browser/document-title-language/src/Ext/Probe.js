// The case's probe: what the page's title and language are now.
function read(succeed, fail) {
  succeed("title: " + document.title + " / lang: " + document.documentElement.lang);
}
