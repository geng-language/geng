#!/bin/sh
# m4-visiterm.md §VA46: H3 (m4-visiterm-scrolls.md), what keeping scrollback
# costs the probe as it is (visiterm b99e31b, core with D1017), by taking
# one piece of it out at a time. A variant's output is wrong by design; only
# its cycles and instructions are read.
#
# usage: ablate.sh WORK      (WORK an empty directory; prints a table)
set -e
W=$(realpath "$1"); R=/home/gram/prj/geng-lang; C=$R/vendor/gren-lang/compiler
P=$HOME/prj/visiterm/probes/geng/core; IN=$R/.harness-work/compare/inputs/visiterm-va43
INPUTS="vte-scrolling gitlog ls"
for i in $INPUTS; do cp $IN/$i.txt $W/; done; : > $W/empty.txt

build() { # NAME, then python list of (old, new) pairs for Hot.geng
  D=$W/src-$1; rm -rf $D; mkdir -p $D; cp $P/geng.toml $P/geng.lock $D/; cp -r $P/src $D/
  python3 -I -c "
p='$D/src/Hot.geng'; s=open(p).read()
for old,new in $2:
    assert s.count(old)==1, old
    s=s.replace(old,new)
open(p,'w').write(s)"
  (cd $D && PATH=$R/.devbox/nix/profile/default/bin:$PATH GENG_BIN=$C/geng \
    GENG_CORE=$R/vendor/gren-lang/core GENG_CC=$R/.devbox/nix/profile/default/bin/clang \
    NIX_HARDENING_ENABLE= \
    GENG_CORE_PASSES=specialize,foldspec,transient,arraypop,mono,inline,float,floatin,mutual,case,tailcall,inplace \
    systemd-run --user --scope -q -p MemoryMax=12G -- \
    node $C/app make Hot --output=$W/prog-$1 >$W/build-$1.log 2>&1)
}
PO='{ screen = { s | hist = s.hist - pageRows }, back = pushPage page back }'
NOPAGE='pageOut s t.back\n'
NOPAGE0='{ screen = { s | hist = s.hist - pageRows }, back = t.back }\n'
OLDER='physRows first firstStop s (Builder.empty (pageRows * 8)) (Builder.empty pageRows)'
OLDER0='{ cells = Builder.appendSlice (first * stride) (firstStop * stride) s.cells (Builder.empty (pageRows * stride)), ends = Builder.empty 0 }'
BOTH='physRows 0 rest s older.cells older.ends'
BOTH0='{ cells = Builder.appendSlice 0 (rest * stride) s.cells older.cells, ends = older.ends }'
build base    '[]'
build nopage  "[('$NOPAGE','$NOPAGE0')]"
PS='\npushPage : Page'
PS0='\npageSize : Page -> Int\npageSize page =\n    when page is\n        Flat f ->\n            Array.length f.cells\n\n        Joined _ ->\n            0\n\n\npushPage : Page'
build nopush  "[('$PO','{ screen = { s | hist = s.hist - pageRows }, back = { back | head = pageSize page } }'),('$PS','$PS0')]"
build whole   "[('$OLDER','$OLDER0'),('$BOTH','$BOTH0')]"
cd $W
# nokeep is the base build with no scrollback: SCROLLBACK=0.
for v in base nopage nopush whole nokeep; do
  p=$v; sb=100000; [ $v = nokeep ] && p=base && sb=0
  for i in $INPUTS empty; do
    SCROLLBACK=$sb perf stat -x, -r 5 -e cycles:u,instructions:u -o $W/stat ./prog-$p $i.txt >/dev/null 2>&1
    ms=$(for r in 1 2 3; do SCROLLBACK=$sb ./prog-$p $i.txt 2>&1 | sed -n 's/.* in \([0-9]*\) ms.*/\1/p'; done | sort -n | tr '\n' ' ')
    echo "$v $i $(grep -E 'cycles|instructions' $W/stat | cut -d, -f1 | tr '\n' ' ') ms $ms"
  done
done
