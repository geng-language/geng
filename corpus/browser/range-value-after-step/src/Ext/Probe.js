// Each range's value.
function read(succeed, fail) {
  succeed(
    ["a", "b", "c", "d"]
      .map(function (id) {
        return id + "=" + document.getElementById(id).value;
      })
      .join(" "),
  );
}
