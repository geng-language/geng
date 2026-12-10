# Concuerror on the Story Point Saloon's server

`docs/m4-simulation.md` §SM8. `saloon_cq.erl` starts the registry
`rooms-by-code` and the dynamic supervisor `rooms`, runs `Socket.openRoom`
from two processes at once with `SALOON_MAX_ROOMS=1`, and fails if more
than one room is alive at the end.

To run it, for a Saloon commit:

1. Build Concuerror (github.com/parapluu/Concuerror, `make`; it needs
   `rebar3`, which the Saloon's devbox has).
2. Build the Saloon's server at that commit with `--debug-info` added to
   `geng make` in `bin/build-server` (Dgmk62; Concuerror reads a module's
   abstract code, which a build leaves out otherwise).
3. Copy `server/out/saloon.otp/ebin`, and `saloon_web.erl` from
   `server/out/saloon.otp/src/ext/`, into a directory; apply
   `saloon_web.patch` to the copy and add `saloon_cq.erl`. The patch
   makes two test-only changes: a room's code comes from the calling
   process rather than `crypto:strong_rand_bytes`, so a run is the same each
   time; and a setting is parsed by hand, since `string:to_integer` and
   `list_to_integer` call `erts_internal:list_to_integer/2` on OTP 27, which
   Concuerror does not support.
4. `erlc +debug_info -o ebin saloon_web.erl saloon_cq.erl`: the two
   test files over the built ones.
5. `SALOON_MAX_ROOMS=1 concuerror --pa ebin -m saloon_cq -t test
   --ignore_error deadlock --treat_as_normal killed --treat_as_normal
   shutdown --scheduling_bound_type delay --scheduling_bound 4`

`--ignore_error deadlock`: the registry and the supervisor are still
waiting for messages when the test returns. `killed` and `shutdown` are
how a room over the limit is stopped.
