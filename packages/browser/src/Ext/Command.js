// Command's one extern (geng-lang docs/browser.md §BR11): a message into the
// program's Source from Geng, which core's Source does not offer, since there
// the host pushes and Geng pulls (ffi.md F4, D71).

function emit(source, message, succeed, fail) {
  source.emit(message);
  succeed({});
}
