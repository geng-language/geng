# Geng's TextMate grammar

`geng.tmLanguage.json` is a TextMate grammar for `.geng` files, with the
scope name `source.geng`. TextMate grammars are what VS Code, Sublime Text,
`bat`, Zola and GitHub's highlighting read.

An install of Geng has it as
`share/geng/editors/textmate/geng.tmLanguage.json`, beside its `bin/`; in a
checkout of Geng's source it is `tools/textmate/`.

The website, geng-lang.org, colors its ` ```geng ` code blocks with a copy of
it: the site's `sync-grammar.sh` copies this file into its `syntaxes/`, and
its `--check` says whether the copy is current. Change the grammar here, not
there.

It uses the scope names the site's two themes color: `keyword.control`,
`keyword.other`, `keyword.operator`, `storage.modifier.attribute`,
`entity.name.type`, `entity.name.function`, `constant.numeric`,
`constant.language`, `constant.character.escape`, `string` and `comment`.

`class`, `instance`, `alias`, `infix` and `taken` are contextual keywords,
which are names everywhere else, so they are colored only where the parser
reads them as keywords. `tools/check-keywords.py`, which the `fmt` gate runs,
fails when a keyword the parser knows is missing from this grammar or from
Vim's, `tools/vim/syntax/geng.vim`.
