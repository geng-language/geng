-module(viaext).
-export([believe/2, call/3]).
believe(_Where, V) -> V.
call(Server, Succeed, _Fail) -> Succeed(Server), none.
