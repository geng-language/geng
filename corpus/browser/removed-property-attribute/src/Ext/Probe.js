function read(succeed, fail) {
  succeed(
    "valid " + document.getElementById("pat").checkValidity() +
      ", disabled " + document.getElementById("pat").disabled,
  );
}
