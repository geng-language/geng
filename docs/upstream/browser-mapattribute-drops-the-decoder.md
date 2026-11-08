# `Html.Attributes.map` loses an event handler's decoder, so the event throws

**Repository:** `gren-lang/browser`
**Found against:** `gren` 0.6.6, `gren-lang/browser` 6.0.2, `gren-lang/core` 7.4.2, Chromium 1248 (Playwright 1.64.1); still in `main` at `2c8c8fb`
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-05-mapattribute-drops-the-decoder
**Filed:** [gren-lang/browser#107](https://github.com/gren-lang/browser/issues/107), 2026-11-08.

## Summary

An event attribute put through `Html.Attributes.map` (or
`VirtualDom.mapAttribute`) no longer sends a message. The event throws
`TypeError: Cannot read properties of undefined (reading '$')` instead.
`_VirtualDom_mapHandler` computes the mapped decoder in each case of its
`switch` and discards it, so the handler it returns has `a: undefined`.

Found while carrying `VirtualDom.js` into Geng's browser package
(`docs/browser.md` §BR9), where the handler has a different shape and the bug
has no counterpart.

## Reproduction

A `Browser.element` with two buttons, each `Html.Events.onClick Clicked`; the
second's attribute is `Html.Attributes.map Wrapped (Html.Events.onClick
Clicked)`. Clicking `plain` gives `Clicked`; clicking `mapped` gives no
message and the console error above, where `Wrapped Clicked` is expected.

```js
var mappedDecoder;
switch (tag) {
  case 0:
    A2(__Json_map, func, handler.a);
    break;
  ...
}
return { $: handler.$, a: mappedDecoder };
```

Elm's version returned the decoder from one expression; the `switch` came
with `8a5d366` ("Incorporate VirtualDom, Html and Svg packages", 2022).

## Fix

`mappedDecoder = ` before each of the four calls.
