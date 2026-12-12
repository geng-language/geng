// Twice's extern. It begins as the externs of a real program do, with a
// comment, where a Geng module begins with `module`.
function twice(n, succeed, fail) {
  succeed(n * 2);
}
