#!/usr/bin/env bash
# m2-beam-toptier.md §TT28: `keep` released with `geng release` and upgraded in
# place, three times, on a running deployment (D452-D455, D458). Each version
# is a whole build of src/ with one change:
#
#   0.1.0   src/ as it is
#   0.2.0   Counts' bonus is 1000: logic only
#   0.3.0   Counts' state gains a total, and withMigration makes it
#           (release-src/0.3.0)
#   0.4.0   Counts' names is seen, with no migration (release-src/0.4.0)
#   0.5.0   Store's step is 1000 and the ticker counts by two: the code of a
#           server whose state holds a function, and a worker's, changed
#
# At 0.1.0 the dynamic supervisor `pool` is given two children, `extra` with
# Counts' spec and `quiet` with Toggle's, as a program's startChild would.
#
# After each upgrade it prints what the servers answer, whether each is the
# process it was, and the notices `geng_upgrade` logged.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$root/vendor/gren-lang/compiler/geng" GENG_CORE="$root/vendor/gren-lang/core"
geng() { node "$root/vendor/gren-lang/compiler/app" "$@"; }
cd "$here"
node="keep$$"
for d in rel deploy; do [ -e "$d" ] && chmod -R u+w "$d" && rm -rf "$d"; done

release() { # release <vsn>
  local d="r-$1"
  rm -rf "$d" && mkdir -p "$d/src" "rel/releases/$1"
  sed -e 's|path = "../../packages/beam"|path = "../../../packages/beam"|' \
      -e "s/^version = .*/version = \"$1\"/" geng.toml > "$d/geng.toml"
  cp src/*.geng "$d/src/"
  case "$1" in
    0.2.0) sed -i 's/^    0$/    1000/' "$d/src/Counts.geng" ;;
    0.3.0 | 0.4.0) cp "release-src/$1/Counts.geng" "$d/src/" ;;
    0.5.0)
      cp release-src/0.4.0/Counts.geng "$d/src/"
      sed -i 's/^    0$/    1000/' "$d/src/Store.geng"
      sed -i 's/loop (n + 1) table/loop (n + 2) table/' "$d/src/Ticker.geng"
      ;;
  esac
  echo "-sname $node" > "rel/releases/$1/vm.args"
  (cd "$d" && geng release Tree --output="$here/rel" >/dev/null)
  rm -rf "$d"
}

keep() { deploy/bin/keep "$@"; }
ask() { keep eval "$1" | tr -d '\n'; echo; }

state() { # what the servers answer, and their processes
  echo "  counts: get $(ask 'gen_server:call(counts, get).'), size $(ask 'gen_server:call(counts, size).')"
  echo "  store: get $(ask 'gen_server:call(store, get).'), look a $(ask 'gen_server:call(store, {look, <<"a">>}).')"
  echo "  toggle: $(ask 'sys:get_state(toggle).' | sed 's/#{data => \([0-9]*\),.*}}/data \1}/')"
  echo "  pool: $(ask '[Id || {Id, _, _, _} <- supervisor:which_children(pool)].')"
  echo "  processes: $(ask '[whereis(N) || N <- [counts, store, toggle]] ++ [P || {ticker, P, _, _} <- supervisor:which_children(element(2, lists:keyfind(supervisor, 1, supervisor:which_children(element(2, application:get_supervisor(keep))))))].')"
}

release 0.1.0
cp -r rel deploy
keep daemon
for _ in $(seq 100); do [ "$(keep ping 2>/dev/null)" = pong ] && break; sleep 0.1; done
ask '[gen_server:call(counts, {add, N}) || N <- [<<"a">>, <<"b">>, <<"c">>]].' >/dev/null
ask '[gen_server:call(store, {add, N}) || N <- [<<"a">>, <<"b">>]].' >/dev/null
ask '[gen_statem:call(toggle, press) || _ <- [1, 2, 3]].' >/dev/null
ask "supervisor:start_child(pool, #{id => extra, start => {geng_server, start_spec, [{local, extra}, 'app@Counts':spec()]}})." >/dev/null
ask "supervisor:start_child(pool, #{id => quiet, start => {geng_statem, start_spec, [{local, quiet}, 'app@Toggle':spec()]}})." >/dev/null
echo "0.1.0, after three adds to counts, two to store and three presses:"
state

trap 'keep stop >/dev/null 2>&1 || true' EXIT
for v in 0.2.0 0.3.0 0.4.0 0.5.0; do
  release "$v"
  cp "rel/releases/keep-$v.tar.gz" deploy/releases/
  echo "upgrade $v: $(keep upgrade "$v" 2>&1 | tail -1)"
  state
done
echo "releases: $(ask '[{V, S} || {_, V, _, S} <- release_handler:which_releases()].')"
echo "the notices:"
grep -h "after the upgrade" deploy/log/erlang.log.* 2>/dev/null | sed 's/^/  /' || true
