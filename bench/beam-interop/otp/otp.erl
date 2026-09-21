-module(otp).
-behaviour(gen_server).
-export([main/0, init/1, handle_call/3, handle_cast/2]).

%% Each figure is the best of five runs of N calls from a fresh process to a
%% fresh server, so that no run times the garbage an earlier one left.
us(Start, N) ->
    lists:min([once(Start, N) || _ <- lists:seq(1, 5)]) / N.

once(Start, N) ->
    Self = self(),
    spawn(fun() ->
        {ok, Srv} = Start(),
        {T, _} = timer:tc(fun() -> loop(Srv, N) end),
        gen_server:stop(Srv),
        Self ! {t, T}
    end),
    receive {t, T} -> T end.

loop(_, 0) -> ok;
loop(Srv, N) -> gen_server:call(Srv, bump), loop(Srv, N - 1).

%% The other way: a plain gen_server holding the state, handing it through
%% `Bench.update`, the checked root, or through `'update$geng'`, which is not
%% checked and which nothing but Geng is promised.
init({Entry, State}) -> {ok, {Entry, State}}.
handle_call(Request, _From, {Entry, State}) ->
    #{reply := Reply, state := State2} = 'app@Bench':Entry(Request, State),
    {reply, Reply, {Entry, State2}}.
handle_cast(_, S) -> {noreply, S}.

state(K) -> #{count => 0, log => list_to_tuple([<<"add 12">> || _ <- lists:seq(1, K)])}.

main() ->
    io:format("~-26s ~11s ~11s ~11s~n", ["us a call, log of", "geng_server", "root", "'f$geng'"]),
    [begin
         N = max(2000, 200000 div (K + 1)),
         G = us(fun() -> geng_server:start_link('app@Bench', #{logSize => K}) end, N),
         R = us(fun() -> gen_server:start_link(?MODULE, {update, state(K)}, []) end, N),
         U = us(fun() -> gen_server:start_link(?MODULE, {'update$geng', state(K)}, []) end, N),
         io:format("~-26s ~11.3f ~11.3f ~11.3f~n", [integer_to_list(K) ++ " strings", G, R, U])
     end || K <- [0, 10, 100, 1000, 10000]],
    erlang:halt(0).
