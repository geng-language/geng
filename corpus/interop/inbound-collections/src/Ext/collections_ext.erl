-module(collections_ext).
-export([call/3, size_of/1, call_back/2]).

%% A server that answers whatever it was handed.
call(Reply, Succeed, _Fail) -> Succeed(Reply), none.

%% A map's size, or a crash naming what it was handed instead.
size_of(M) when is_map(M) -> map_size(M);
size_of(Other) -> erlang:error({not_a_map, Other}).

call_back(F, N) ->
    case F(N) of
        M when is_map(M) -> map_size(M);
        Other -> erlang:error({not_a_map, Other})
    end.
