" Buffer settings for Geng (tools/vim/README.md)
if exists('b:did_ftplugin')
  finish
endif
let b:did_ftplugin = 1

" `geng fmt` indents by four spaces and never uses tabs
setlocal expandtab shiftwidth=4 softtabstop=4
setlocal commentstring=--\ %s
setlocal comments=s1fl:{-,mb:\ ,ex:-},:--
setlocal iskeyword=a-z,A-Z,48-57,_

let b:undo_ftplugin = 'setlocal expandtab< shiftwidth< softtabstop< commentstring< comments< iskeyword<'
