#!/bin/sh
# m4-visiterm.md §VA46: D901's packed pages against cells pages, on the probe
# as it is (visiterm b99e31b, core with D1017). Builds `onepass` (onepass.py),
# `onepass7` (its run bytes through fromCodePoints, masked to 7 bits: wrong
# attributes by design, a bound), and check builds of the probe and onepass
# whose summary sums every page's bytes, then times each PACK and reads the
# collector's heap. Run after ablate.sh in the same WORK (it uses prog-base
# and prog-nopage from there).
#
# usage: packs.sh WORK
set -e
W=$(realpath "$1"); R=/home/gram/prj/geng-lang; C=$R/vendor/gren-lang/compiler
P=$HOME/prj/visiterm/probes/geng/core; IN=$R/.harness-work/compare/inputs/visiterm-va43
for i in vte-scrolling gitlog ls cup editing vte-unicode; do cp $IN/$i.txt $W/; done
make_() { # SRC OUT
  (cd $1 && PATH=$R/.devbox/nix/profile/default/bin:$PATH GENG_BIN=$C/geng \
    GENG_CORE=$R/vendor/gren-lang/core GENG_CC=$R/.devbox/nix/profile/default/bin/clang \
    NIX_HARDENING_ENABLE= \
    GENG_CORE_PASSES=specialize,foldspec,transient,arraypop,mono,inline,float,floatin,mutual,case,tailcall,inplace \
    systemd-run --user --scope -q -p MemoryMax=12G -- \
    node $C/app make Hot --output=$2 >$2.log 2>&1)
}
fresh() { rm -rf $W/$1; mkdir -p $W/$1; cp $P/geng.toml $P/geng.lock $W/$1/; cp -r $P/src $W/$1/; }
edit() { # FILE, then python list of (old, new) pairs
  python3 -I -c "
p='$1'; s=open(p).read()
for old,new in $2:
    assert s.count(old)==1, old
    s=s.replace(old,new)
open(p,'w').write(s)"
}
ATTRS=', attrs = Encode.encode (Encode.sequence (Array.map (\\v -> Encode.unsignedInt8 (UInt8.fromInt v)) (Builder.toArray both.runs)))'
ATTRS7=', attrs = Result.withDefault Bytes.empty (Bytes.fromCodePoints (Array.map (\\v -> Bitwise.and 0x7F v) (Builder.toArray both.runs)))'
JOINED='        Joined _ ->\n            sum\n'
JOINED1='        Joined j ->\n            bytesSum j.text 0 (bytesSum j.attrs 0 sum)\n\n\nbytesSum : Bytes -> Int -> Int -> Int\nbytesSum b i sum =\n    if i < Bytes.length b then\n        bytesSum b (i + 1) (Bitwise.xor (sum * 31) (byteAt b i))\n\n    else\n        sum\n'
fresh src-onepass;  python3 -I $R/bench/compare/va46/onepass.py $W/src-onepass/src/Hot.geng; make_ $W/src-onepass $W/prog-onepass
fresh src-onepass7; python3 -I $R/bench/compare/va46/onepass.py $W/src-onepass7/src/Hot.geng
edit $W/src-onepass7/src/Hot.geng "[('$ATTRS','$ATTRS7')]"; make_ $W/src-onepass7 $W/prog-onepass7
for v in base onepass; do
  fresh chk-$v; (cd $W/chk-$v && patch -s -p1 < $R/bench/compare/visiterm-pages.patch)
  [ $v = onepass ] && python3 -I $R/bench/compare/va46/onepass.py $W/chk-$v/src/Hot.geng
  edit $W/chk-$v/src/Hot.geng "[('$JOINED','$JOINED1')]"; make_ $W/chk-$v $W/prog-chk-$v
done
cd $W
for i in vte-scrolling gitlog ls cup editing vte-unicode; do
  a=$(PACK=points ./prog-chk-base $i.txt 2>&1 | sed 's/ in [0-9]* ms//')
  b=$(PACK=points ./prog-chk-onepass $i.txt 2>&1 | sed 's/ in [0-9]* ms//')
  [ "$a" = "$b" ] && echo "pages $i same" || echo "pages $i DIFFER: $a | $b"
done
run() { # NAME PROG PACK
  for i in vte-scrolling gitlog ls; do
    c=$(PACK=$3 perf stat -x, -r 5 -e cycles:u,instructions:u ./prog-$2 $i.txt 2>&1 >/dev/null | grep -E 'cycles|instr' | cut -d, -f1 | tr '\n' ' ')
    ms=$(for r in 1 2 3; do PACK=$3 ./prog-$2 $i.txt 2>&1 | sed -n 's/.* in \([0-9]*\) ms.*/\1/p'; done | sort -n | tr '\n' ' ')
    PACK=$3 GENG_GC_PAUSES=$W/gc.txt ./prog-$2 $i.txt >/dev/null 2>&1
    echo "$1 $i $c ms $ms heap $(grep '^f' $W/gc.txt | tail -1 | cut -d' ' -f6)"
  done
}
run cells base cells; run nopage nopage cells; run points base points; run string base string
run onepass onepass points; run onepass7 onepass7 points
