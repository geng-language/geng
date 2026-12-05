exit 0
## github.com/geng-language/doc-clock 1.0.0  (direct)

A clock only JavaScript implements, and modules over it

- Clock [js, wasm]: The host's clock, which only JavaScript implements here.
- Pad: A module that names nothing with an extern, so it builds for every target although its package does not.
- Stamp [js, wasm]: A module with no extern of its own that names one that has: a program that uses it builds where `Clock` does.
