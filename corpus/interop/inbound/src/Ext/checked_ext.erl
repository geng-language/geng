-module(checked_ext).
-export([call/3]).

%% A server that answers whatever it was handed.
call(Reply, Succeed, _Fail) -> Succeed(Reply), none.
