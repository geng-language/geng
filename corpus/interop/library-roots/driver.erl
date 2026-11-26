-module(driver).
-export([main/0]).

%% Calls the library `geng make Library` built, as an Erlang program would.
main() ->
    L = 'app@Library',
    S0 = L:init(),
    S1 = L:update({add, 2}, S0),
    show("init", S0),
    show("update add", S1),
    show("update named", L:update({named, 5, <<"x">>}, S1)),
    show("update reset", L:update(reset, S1)),
    show("update curried", ((L:update())({add, 1}))(S0)),
    show("describe just", L:describe({just, 4})),
    show("describe nothing", L:describe(nothing)),
    show("classify 2", L:classify(2)),
    show("classify 0", L:classify(0)),
    show("classify -3", L:classify(-3)),
    show("sumInts", L:sumInts({1, 2, 3})),
    show("total", (L:total())({4, 5})),
    show("pair", L:pair(<<"a">>, 1)),
    show("step ok", geng_rt:run(L:step({add, 3}, S0))),
    show("step err", geng_rt:run(L:step({add, 500}, S0))),
    show("geng$module_info", L:'geng$module_info'(4)),
    show("erlc's module_info", L:module_info(module)),
    show("exported update/2", exported(L, update, 2)),
    show("exported total/1", exported(L, total, 1)),
    show("exported sumAll/1", exported(L, sumAll, 1)),
    show("exported unreached/1", exported(L, unreached, 1)),
    show("geng_main", code:which(geng_main)),
    erlang:halt(0).

show(Name, Value) ->
    io:format("~s = ~0kp~n", [Name, Value]).

exported(M, F, A) ->
    {module, M} = code:ensure_loaded(M),
    erlang:function_exported(M, F, A).
