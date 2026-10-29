#!/bin/sh
# m4-visiterm.md §VA40 (docs/m4-visiterm-scrolls.md): the two scrolls with one
# piece of a line's work taken out at a time, each timed natively. A variant's
# output is wrong by design; only its cycles and instructions are read.
#
# usage: ablate.sh WORK      (WORK an empty directory; prints a table)
set -e
W=$(realpath "$1"); R=/home/gram/prj/geng-lang; C=$R/vendor/gren-lang/compiler
P=$HOME/prj/visiterm/probes/geng/core; IN=$R/.harness-work/compare/inputs/visiterm
cp $IN/vte-scrolling.txt $IN/vte-scrolling_bottom_region.txt $W/; : > $W/empty.txt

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
LF='ground bytes n (i + 1) (lineFeed { t | wrapNext = False })'
LF0='ground bytes n (i + 1) { t | wrapNext = False }'
PR='printAscii bytes n i b t\n'
PR0='ground bytes n (i + 1) t\n'
CW='{ screen | base = phys screen 1, hist = screen.hist + 1 } |> clearRowAt (lines - 1)'
CW0='{ screen | base = phys screen 1, hist = screen.hist + 1 }'
CR='turnRegion top bottom 1 screen |> clearRowAt bottom'
build base    '[]'
build nofeed  "[('$LF','$LF0')]"
build noprint "[('$PR','$PR0')]"
build bare    "[('$PR','$PR0'),('$LF','$LF0')]"
build nokeep  "[('top == 0 && t.back.limit > 0 && not (isAlt t)','False')]"
build noclear "[('$CW','$CW0'),('$CR','turnRegion top bottom 1 screen')]"
build noturn  "[('$CR','clearRowAt bottom screen')]"
cd $W
for v in base nofeed noprint bare nokeep noclear noturn; do
  for i in vte-scrolling vte-scrolling_bottom_region empty; do
    perf stat -x, -r 5 -e cycles:u,instructions:u -o $W/stat ./prog-$v $i.txt >/dev/null 2>&1
    ms=$(for r in 1 2 3; do ./prog-$v $i.txt 2>&1 | sed -n 's/.* in \([0-9]*\) ms.*/\1/p'; done | sort -n | tr '\n' ' ')
    echo "$v $i $(grep -E 'cycles|instructions' $W/stat | cut -d, -f1 | tr '\n' ' ') ms $ms"
  done
done
