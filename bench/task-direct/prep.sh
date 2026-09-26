#!/usr/bin/env bash
# m2-beam-toptier.md §TT42: two builds of bench/fanout's Geng side, from its
# emitted sources, differing in the runtime only.
#
#   base/    as built, with ../fanout/variants/soonest.diff (§TT41's fix)
#   direct/  the same, with the Task primitives, externs, bindings, requests and
#            runs pointed at geng_direct, and geng_rt taught by hybrid.diff to
#            interpret geng_direct's funs for scope children
#
# Run ../fanout/run.sh (BUILD_ONLY=1) first, so its build is current.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
src="$here/../fanout/geng/lib.otp/src"
for b in base basex basei direct directx; do
  rm -rf "$here/$b"; mkdir -p "$here/$b/src" "$here/$b/ebin"
  cp -r "$src/." "$here/$b/src/"
  patch -s -d "$here/$b/src" -p1 < "$here/../fanout/variants/soonest.diff"
  cp "$here/../fanout/fanout_driver.erl" "$here/$b/src/"
done
# basex/: the runtime as built, with externdirect.diff: a tree of one runs an
# extern's direct form in place, and Beam.Client.callExtern has one.
patch -s -d "$here/basex/src" -p1 < "$here/externdirect.diff"
python3 - "$here/basex/src/github_dcom@geng_hlanguage@beam@Beam@Client.erl" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s, n = re.subn(r'geng_rt:extern\((<<"[^"]*callExtern">>), (fun\(Succeed, Fail\) -> geng_client:call\(Va0_x, Va1_x, Va2_x, .*?\) end)\)\.',
               r'geng_rt:extern(\1, \2, fun(P) -> geng_rt:call_direct(Va0_x, Va1_x, Va2_x, P) end).', s)
if n != 1: sys.exit("callExtern not found")
open(p, "w").write(s)
PY
# basei/: the runtime as built, with inplace.diff: a tree of one lets
# geng_rt:request/4 wait for the reply in place (includes its own selfreply).
patch -s -d "$here/basei/src" -p1 < "$here/inplace.diff"
for b in direct directx; do
  patch -s -d "$here/$b/src" -p1 < "$here/hybrid.diff"
  cp "$here/geng_direct.erl" "$here/$b/src/"
  for f in $(cd "$here/$b/src" && find . -name '*.erl' ! -name geng_rt.erl ! -name geng_direct.erl); do
    sed -i -E 's/geng_rt:(task_[a-z0-9_]+|extern|binding|request|run)\(/geng_direct:\1(/g' "$here/$b/src/$f"
  done
done
# directx/: Beam.Client.callExtern with a direct form too, as the backend would
# emit an extern whose row has one.
python3 - "$here/directx/src/github_dcom@geng_hlanguage@beam@Beam@Client.erl" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s, n = re.subn(r'geng_direct:extern\((<<"[^"]*callExtern">>), (fun\(Succeed, Fail\) -> geng_client:call\(Va0_x, Va1_x, Va2_x, .*?\) end)\)\.',
               r'geng_direct:extern(\1, \2, fun() -> geng_direct:call(Va0_x, Va1_x, Va2_x) end).', s)
if n != 1: sys.exit("callExtern not found")
open(p, "w").write(s)
PY
# client_micro's hook, in both: with `geng_selfreply` set, a request's reply is
# sent by the caller to itself at once, so a call's client side is measured
# without a server or a second process (bench/languages/micro/variants/
# selfreply.diff, as a flag).
python3 - "$here/base/src/geng_rt.erl" "$here/basex/src/geng_rt.erl" "$here/direct/src/geng_direct.erl" "$here/directx/src/geng_direct.erl" <<'PY'
import sys
for p in sys.argv[1:]:
    s = open(p).read()
    old = "    R = erlang:monitor(process, Server, [{alias, demonitor}]),\n    _ = erlang:send(Server, {'$gen_call', {self(), [alias | R]}, Request}, [noconnect]),\n"
    new = ("    R = case get(geng_selfreply) of\n"
           "        true -> R0 = erlang:monitor(process, self(), [{alias, demonitor}]), self() ! {[alias | R0], 1}, R0;\n"
           "        _ -> R0 = erlang:monitor(process, Server, [{alias, demonitor}]),\n"
           "             _ = erlang:send(Server, {'$gen_call', {self(), [alias | R0]}, Request}, [noconnect]), R0\n"
           "    end,\n")
    old2 = old.replace("    R = ", "            R = ").replace("    _ = ", "            _ = ")
    if old in s: s = s.replace(old, new)
    elif old2 in s: s = s.replace(old2, new.replace("\n    ", "\n            "))
    else: sys.exit("no request in " + p)
    open(p, "w").write(s)
PY
for b in base basex basei direct directx; do cp "$here/client_micro.erl" "$here/$b/src/"; done
for b in base basex basei direct directx; do
  (cd "$here/$b/src" && erlc -o "$here/$b/ebin" $(find . -name '*.erl'))
done
for b in base basex basei direct directx; do erlc -o "$here/$b/ebin" "$here/../fanout/erlang/fanout_erl.erl"; done
echo "built base/, basex/, direct/ and directx/"
