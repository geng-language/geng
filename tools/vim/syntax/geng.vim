" Vim syntax file for Geng (tools/vim/README.md)
"
" The words are the parser's: `reservedWords` in
" compiler/compiler/src/Parse/Variable.hs and the keywords of
" compiler/compiler/src/Parse/Keyword.hs. tools/check-keywords.py fails when one
" of them is missing here.

if exists('b:current_syntax')
  finish
endif

" Reserved words: never a name
syn keyword gengConditional if then else
syn keyword gengConditional when is
syn keyword gengKeyword let in where meant
syn keyword gengDeclaration type
syn keyword gengImport module import exposing as

" Contextual keywords, which are names everywhere else (D117, D920)
syn match gengDeclaration "\v(^type\s+)@<=alias>"
syn match gengDeclaration "\v^(class|instance)>\ze\s+\u"
syn match gengDeclaration "\v^infix>"
syn match gengDeclaration "\v(^infix\s+)@<=(left|right|non)>"
syn match gengKeyword "\v(\(\s*)@<=taken>\ze\s+\l"

" @extern, @prim, @derive and the rest, before a declaration
syn match gengAttribute "\v^\@\l\w*"

" Names
syn match gengType "\v<\u\w*"
syn match gengTopLevel "\v^\l\w*\ze\s*:"
syn match gengTopLevel "\v^\l\w*\ze(\s+\S.*)?\s*\=\s*$"

" Literals
syn match gengNumber "\v<\d[0-9_]*(\.\d[0-9_]*)?([eE][-+]?\d+)?>"
syn match gengNumber "\v<0x[0-9A-Fa-f_]+>"
syn match gengNumber "\v<0b[01_]+>"
syn match gengEscape contained "\v\\([nrt\\"']|u\{\x+\})"
syn region gengString start=+"+ skip=+\\\\\|\\"+ end=+"+ contains=gengEscape oneline
syn region gengString start=+"""+ end=+"""+ contains=gengEscape
syn match gengChar "\v'([^'\\]|\\([nrt\\"']|u\{\x+\}))'" contains=gengEscape

" Operators and punctuation
syn match gengOperator "\v[-+*/=<>!&|^%:\\]+|\.\."
syn match gengDelimiter "\v[(),\[\]{}]"

" Comments, last so that they win
syn keyword gengTodo contained TODO FIXME XXX
syn match gengDocTag contained "\v^\@docs>"
syn region gengLineComment start="--" end="$" contains=gengTodo,@Spell
syn region gengBlockComment start="{-|\@!" end="-}" contains=gengBlockComment,gengTodo,@Spell
syn region gengDocComment start="{-|" end="-}" contains=gengBlockComment,gengDocTag,gengTodo,@Spell

hi def link gengConditional Conditional
hi def link gengKeyword Keyword
hi def link gengDeclaration Structure
hi def link gengImport Include
hi def link gengAttribute PreProc
hi def link gengType Type
hi def link gengTopLevel Function
hi def link gengNumber Number
hi def link gengEscape SpecialChar
hi def link gengString String
hi def link gengChar Character
hi def link gengOperator Operator
hi def link gengDelimiter Delimiter
hi def link gengTodo Todo
hi def link gengDocTag SpecialComment
hi def link gengLineComment Comment
hi def link gengBlockComment Comment
hi def link gengDocComment SpecialComment

let b:current_syntax = 'geng'
