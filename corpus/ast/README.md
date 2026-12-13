# `geng generate ast`'s golden trees

Each case is a directory: `src/` holds modules, and `geng generate ast
--report=json src` runs in the case's directory. `expected.json` holds what
it answers: the exit status, each tree as a JSON value, and each report.
`harness/docs.py` holds every case to it (`docs/generate-ast.md` §GA4).
Every tree carries the format's version, so a change to what is written
fails here, and re-recording it is where the version is decided:
`./harness/docs.py --record-ast`.
