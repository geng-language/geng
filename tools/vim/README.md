# Geng for Vim and Neovim

Syntax highlighting and buffer settings for `.geng` files. They are plain
Vimscript, so they work in Vim and in Neovim, with no plugin manager.

- `ftdetect/geng.vim` sets `filetype=geng` for `*.geng`.
- `syntax/geng.vim` colors keywords, `@` attributes such as `@extern`, type
  and constructor names, top-level definitions, numbers, strings (`"""` ones
  too), characters, operators, and comments: `--`, nested `{- -}`, and
  `{-| -}` doc comments with their `@docs` lines.
- `ftplugin/geng.vim` sets four-space indentation with no tabs, as `geng fmt`
  writes it, and `commentstring` and `comments` for Geng's comments.

There is no indent file: `geng fmt` decides layout.

## Installing

Link this directory into a package directory. An install of Geng has it as
`share/geng/editors/vim`, beside its `bin/`; in a checkout of Geng's source
it is `tools/vim`.

```sh
GENG=$(dirname "$(dirname "$(readlink -f "$(command -v geng)")")")

# Neovim
mkdir -p ~/.config/nvim/pack/geng/start
ln -s "$GENG/share/geng/editors/vim" ~/.config/nvim/pack/geng/start/geng

# Vim
mkdir -p ~/.vim/pack/geng/start
ln -s "$GENG/share/geng/editors/vim" ~/.vim/pack/geng/start/geng
```

A link follows the install: unpack a newer release in its place and the
editor reads the new files.

Your configuration needs `filetype plugin on` and `syntax enable` (or
`syntax on`).

## Keeping up with the parser

`class`, `instance`, `alias`, `infix` and `taken` are contextual keywords,
which are names everywhere else, so they are colored only where the parser
reads them as keywords. `tools/check-keywords.py` fails when a keyword the parser knows,
from `Variable.geng`'s `isReservedWord` or `Keyword.geng` in
`internal/front/src/Geng/Front/Parser`, is missing from `syntax/geng.vim`. Run it after adding a keyword to the language; the
`fmt` gate runs it too.
