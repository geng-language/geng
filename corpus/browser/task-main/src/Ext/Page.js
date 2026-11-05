function writeLine(text, succeed, fail) {
  var line = document.createElement("div");
  line.textContent = text;
  document.body.appendChild(line);
  succeed({});
}
