// Url's externs. Each was a function in `Gren/Kernel/Url.js` in gren-lang/url
// 6.0.0, and each still calls what that function called. What changed is what
// crosses (D192): `percentDecode` is handed `Just` and `Nothing` instead of
// naming them. geng-lang m1b-manifest.md §MF7, D298.

function percentEncode(string) {
  return encodeURIComponent(string);
}

function percentDecode(just, nothing, string) {
  try {
    return just(decodeURIComponent(string));
  } catch (e) {
    return nothing;
  }
}
