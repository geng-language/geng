%% m2-beam-toptier.md §TT25's probes (§TT6's survey): a running `keep` 0.1.0 is upgraded by hand
%% to one of the 0.2.0 builds, with the steps a relup's low-level script takes
%% (`load`, `suspend`, `code_change`, `resume`, `purge`), one at a time, and
%% what the server, its table and the worker do is printed after each.
%%
%%   erl -noshell -pa v1.otp/ebin -pa . -s probe main <experiment> <variant>
%%
%% where <variant> is `logic`, `shape`, `worker` or `renumber` (build.sh), and
%% <experiment> is
%%
%%   load      load every module whose code changed, then soft and brutal purge
%%   restart   load, purge, kill the store, and see what its supervisor does
%%   memo      load, then what a kept value (D412) answers
%%   declare   load, then v2's root at v1's state declared again (shape)
%%   migrate   suspend, load, a hand-written code change, resume, purge
%%
%% LOG=1 lets the supervisors' reports through.
-module(probe).
-export([main/1]).

main([Experiment, Variant]) ->
    ok = logger:set_primary_config(level, case os:getenv("LOG") of false -> none; _ -> notice end),
    {ok, _} = application:ensure_all_started(keep),
    V2 = atom_to_list(Variant) ++ ".otp/ebin",
    drive(),
    show("v1", status()),
    Changed = changed("v1.otp/ebin", V2),
    io:format("modules whose code changed: ~p~n", [Changed]),
    put(variant, Variant),
    run(Experiment, Changed, V2),
    erlang:halt(0).

%% ---------------------------------------------------------------------------

run(load, Changed, V2) ->
    load(Changed, V2),
    show("loaded, old code still there", status()),
    io:format("soft purge: ~p~n", [[{M, code:soft_purge(M)} || M <- Changed]]),
    Store = whereis(store), Ticker = ticker(),
    io:format("brutal purge: ~p~n", [[{M, code:purge(M)} || M <- Changed]]),
    timer:sleep(100),
    io:format("store alive: ~p, ticker alive: ~p~n", [alive(Store), alive(Ticker)]),
    show("purged", status());
run(restart, Changed, V2) ->
    load(Changed, V2),
    [code:purge(M) || M <- Changed],
    timer:sleep(100),
    Store = whereis(store),
    io:format("store after the purge: ~p~n", [alive(Store)]),
    catch exit(Store, kill),
    timer:sleep(200),
    io:format("store restarted: ~p, the tree's supervisor: ~p, the application running: ~p~n",
              [whereis(store), whereis_sup(),
               lists:keymember(keep, 1, application:which_applications())]),
    show("after the restart", status());
run(memo, Changed, V2) ->
    load(Changed, V2),
    Spec = 'app@Store':spec(),
    io:format("app@Store:spec() after the load is v1's term: ~p~n",
              [Spec =:= persistent_term:get({'app@Store', spec})]),
    [code:purge(M) || M <- Changed],
    {spec, Call, _, _, _, _} = Spec,
    io:format("its call function, after the purge: ~p~n",
              [catch (Call(<<"probe">>))(get)]),
    persistent_term:erase({'app@Store', spec}),
    {spec, Call2, _, _, _, _} = 'app@Store':spec(),
    io:format("erased, and asked again: ~p~n", [catch (Call2(<<"probe">>))(get)]);
run(declare, Changed, V2) ->
    load(Changed, V2),
    #{state := S} = sys:get_state(store),
    io:format("v1's state, as the server holds it: ~0tp~n", [S]),
    io:format("v2's root at v1's state declared again: ~0tp~n", [catch 'app@Migrate':fromV1(S)]),
    Out = S#{names := maps:from_list(to_list(maps:get(names, S)))},
    io:format("the same, its Dict made the map an Outbound walk makes: ~0tp~n",
              [catch 'app@Migrate':fromV1(Out)]);
run(migrate, Changed, V2) ->
    Store = whereis(store),
    ok = sys:suspend(Store),
    load(Changed, V2),
    [persistent_term:erase(K) || {K = {M, _}, _} <- persistent_term:get(), lists:member(M, Changed)],
    Result = sys:change_code(Store, geng_server, "0.1.0", []),
    io:format("sys:change_code with no code_change in geng_server: ~P~n", [Result, 8]),
    %% What a `code_change` would have to do, done here by hand inside the
    %% server: the spec from v2's code, and the call function found again.
    Variant = get(variant),
    sys:replace_state(Store, fun(#{module := {spec, Id, _}, state := S} = St) ->
        V2Spec = 'app@Store':spec(),
        {spec, Call, _, _, _, _} = V2Spec,
        put(geng_server_call, {Call(<<"the server store's call request">>), fun(R) -> R end}),
        St#{module := {spec, Id, V2Spec}, state := migrate(Variant, S)}
    end),
    ok = sys:resume(Store),
    show("migrated, old code still there", status()),
    io:format("soft purge: ~p~n", [[{M, code:soft_purge(M)} || M <- Changed]]),
    [code:purge(M) || M <- Changed],
    timer:sleep(100),
    io:format("store alive: ~p~n", [alive(Store)]),
    show("purged", status()).

%% The shape variant's state has a `total`; the logic variant's is v1's.
migrate(shape, #{count := C} = S) -> S#{total => C};
migrate(logic, S) -> S.

%% `core`'s `Dict` as it is inside Geng: a red-black tree of
%% `rBNode_gren_builtin` tuples, keys in order.
to_list(rBEmpty_gren_builtin) -> [];
to_list({rBNode_gren_builtin, _, K, L, R, V}) -> to_list(L) ++ [{K, V}] ++ to_list(R).

%% ---------------------------------------------------------------------------

drive() ->
    [gen_server:call(store, {add, N}) || N <- [<<"a">>, <<"b">>]],
    ok.

status() ->
    [{get, call(get)}, {size, call(size)}, {apply5, call({apply, 5})},
     {look_a, call({look, <<"a">>})}, {add_c, call({add, <<"c">>})},
     {look_c, call({look, <<"c">>})}, {ticks_move, ticks_move()}].

call(Request) ->
    try gen_server:call(store, Request, 1000)
    catch exit:{Reason, _} -> timer:sleep(50), {exit, short(Reason)}
    end.

short({{badfun, _}, _}) -> badfun;
short({badfun, _}) -> badfun;
short({{geng_inbound, _, _, _} = C, _}) -> C;
short(noproc) -> noproc;
short(timeout) -> timeout;
short(R) -> R.

ticks_move() ->
    A = ticks(), timer:sleep(60), B = ticks(),
    {A, B}.

ticks() ->
    try ets:lookup(ticks, <<"ticks">>) of [{_, N}] -> N; [] -> none
    catch error:badarg -> no_table
    end.

ticker() ->
    case whereis_sup() of
        none -> none;
        Sup -> hd([P || {ticker, P, _, _} <- supervisor:which_children(Sup)] ++ [none])
    end.

whereis_sup() ->
    case application:get_supervisor(keep) of
        {ok, Top} -> hd([P || {supervisor, P, _, _} <- supervisor:which_children(Top)] ++ [none]);
        undefined -> none
    end.

alive(Pid) when is_pid(Pid) -> is_process_alive(Pid);
alive(X) -> X.

show(Label, Status) ->
    io:format("~s:~n", [Label]),
    [io:format("  ~p: ~0tp~n", [K, V]) || {K, V} <- Status].

%% ---------------------------------------------------------------------------

%% A module whose code changed, or that v1 does not have.
changed(Old, New) ->
    lists:sort([M || F <- filelib:wildcard(New ++ "/*.beam"),
                     {ok, {M, B}} <- [beam_lib:md5(F)],
                     A <- [case beam_lib:md5(filename:join(Old, filename:basename(F))) of
                               {ok, {_, A0}} -> A0;
                               _ -> none
                           end],
                     A =/= B]).

load(Modules, Dir) ->
    [begin
         File = filename:join(Dir, atom_to_list(M) ++ ".beam"),
         {ok, Bin} = file:read_file(File),
         {module, M} = code:load_binary(M, File, Bin)
     end || M <- Modules],
    ok.
