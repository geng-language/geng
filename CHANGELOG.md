# Changelog

Each release's notes, with what it adds and what it breaks, are in
`release/notes/` and on the release's page.

## 0.1.1 (not yet released)

- JavaScript: a name with a letter newer than the engine's Unicode no longer
  stops the program loading.
- Native: a large nested array literal compiles quickly.
- Native: a deep walk that holds pinned objects collects quickly.
- BEAM: no warning for a record updated from a function's answer.
- All targets: an accessor of a field that is a function compiles.
- Native: a `let` whose value writes in place, such as a record with a field
  of `Nothing` beside a `Builder.pushLast`, is built once and no longer
  writes twice.
- All targets: a build no longer stops, rarely, with no message, when the
  compiler's backend crashed of a fault in the Haskell runtime.
- Packages: `geng package diff`, `bump` and `validate` compare a type's
  instances and a package's classes, so taking `@derive(Eq)` off a type is
  a MAJOR change, not a PATCH, and a type given another parameter is MAJOR.
- Packages: `docs.json` keeps a class method's own constraint, and stays
  valid JSON when a doc comment has a control character.
- Packages: `geng package validate` refuses a first version with an
  ownership violation, as `geng make` does, also when it has a refinement
  goal.
- Packages: `geng package bump` refuses to move to a version already
  published.
- Packages: two package commands at once no longer stop each other with
  `CANNOT CHECK OWNERSHIP`.
- Packages: messages name `geng package bump` and `geng package diff`.
- All targets: a source map and a JSON report stay valid JSON when the source
  has a control character.

## 0.1.0

The first release.
