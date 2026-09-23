-module(driver).
-export([main/0]).

%% Five callers `Fetch` at once and a sixth `Ping`s 10 ms later. What is
%% printed is only what load cannot change: a backend call takes at least its
%% 100 ms, so a server answering one call at a time answers the fetches 100 ms
%% apart or more, and one doing them at once answers them together. The time
%% is taken in each caller when its answer arrives, which load can delay by a
%% little, so the line asks for 50 ms. Only a server doing them at once answers
%% five in less than the 500 ms one at a time must take.
main() ->
    {ok, _} = geng_server:start_link({local, slow}, 'app@Slow', #{}),
    Self = self(),
    T0 = erlang:monotonic_time(millisecond),
    [spawn(fun() -> R = gen_server:call(slow, {fetch, I}, 10000), Self ! {fetch, I, R, since(T0)} end)
     || I <- lists:seq(1, 5)],
    timer:sleep(10),
    spawn(fun() -> R = gen_server:call(slow, ping, 10000), Self ! {ping, R, since(T0)} end),
    Answers = [receive A -> A after 10000 -> timeout end || _ <- lists:seq(1, 6)],
    Fetches = lists:sort([T || {fetch, _, _, T} <- Answers]),
    [PingAt] = [T || {ping, _, T} <- Answers],
    Gaps = [B - A || {A, B} <- lists:zip(lists:droplast(Fetches), tl(Fetches))],
    io:format("five Fetch at once: no two answered within 50 ms of each other: ~s~n",
              [atom_to_list(lists:all(fun(G) -> G >= 50 end, Gaps))]),
    io:format("a Ping sent 10 ms after them: answered after every fetch: ~s~n",
              [atom_to_list(PingAt >= lists:max(Fetches))]),

    %% The same five inside one callback, as Task.parallel: at once.
    T1 = erlang:monotonic_time(millisecond),
    Many = gen_server:call(slow, {fetchMany, {1, 2, 3, 4, 5}}, 10000),
    io:format("FetchMany of the five in one call: ~0kp, in less than the 500 ms one at a time takes: ~s~n",
              [Many, atom_to_list(since(T1) < 500)]),
    erlang:halt(0).

since(T0) -> erlang:monotonic_time(millisecond) - T0.
