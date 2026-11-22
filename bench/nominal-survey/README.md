# The nominal-alias survey's hook (m4-refine-t1.md TO30)

`compile-hook.patch` applies to the fork at `dc7ce8b3` (`git apply` in
`vendor/gren-lang/compiler`). With `GENG_NOMINAL_SURVEY=<dir>`, each module
compiled writes `<dir>/<module>.tsv`: `decl` lines for its refined record
aliases, a line for each expression whose type is a closed record (kind,
place, the alias its node type names, its fields), and `read` lines for each
read of a local with the alias its binder's type names. TO30.2 says how the
puritty copy was built; TO30.3's tables are counted from these files and
the checker's report. Not for commit to the fork.
