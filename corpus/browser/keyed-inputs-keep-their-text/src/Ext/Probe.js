// Every input's type, placeholder and text, form by form.
function read(succeed, fail) {
  succeed(
    ["keyed", "plain"]
      .map(function (id) {
        return id + ": " + Array.prototype.map
          .call(document.getElementById(id).querySelectorAll("input"), function (input) {
            return input.type + "/" + input.placeholder + "=" + JSON.stringify(input.value);
          })
          .join(" ");
      })
      .join("; "),
  );
}
