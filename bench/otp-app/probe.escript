#!/usr/bin/env escript
%% m2-otp-app.md's systools rows (§OA2, §OA3, §OA9): run by run.sh after it
%% has built lib-counter.otp and lib-other.otp, each an OTP application with
%% the .app its build wrote (D433). Everything here is OTP's own: systools,
%% beam_lib and erl -boot, with no rebar3.
-mode(compile).

main(_) ->
    A = "lib-counter.otp/ebin", B = "lib-other.otp/ebin",
    Ma = mods(A), Mb = mods(B),
    Shared = [M || M <- Ma, lists:member(M, Mb)],
    Differ = [M || M <- Shared, md5(A, M) =/= md5(B, M)],
    io:format("modules: counter ~B, other ~B, both ~B, of those different code ~B: ~0p~n",
              [length(Ma), length(Mb), length(Shared), length(Differ), Differ]),
    Apps = lists:usort([app(M) || M <- lists:usort(imports(A) ++ imports(B)) -- (Ma ++ Mb)]),
    io:format("OTP applications the two builds call: ~0p~n", [Apps]),

    rm("rel"),
    ok = filelib:ensure_path("rel"),
    {ok, [{application, counter, Keys}]} = file:consult(A ++ "/counter.app"),
    io:format("the build's counter.app: vsn ~s, ~B modules, applications ~0p~n",
              [proplists:get_value(vsn, Keys), length(proplists:get_value(modules, Keys)), proplists:get_value(applications, Keys)]),
    [application:load(X) || X <- [kernel, stdlib, sasl, crypto]],
    Path = [filename:absname(D) || D <- [A, B]],
    rel("bare", [counter]),
    io:format("a release of it without crypto: ~0p~n", [short(systools:make_script("rel/bare", [{path, Path}, local, silent]))]),
    rel("one", [counter, crypto]),
    io:format("a release of one Geng build: ~0p~n", [short(systools:make_script("rel/one", [{path, Path}, local, silent]))]),
    rel("two", [counter, other, crypto]),
    io:format("a release of two: ~0p~n", [short(systools:make_script("rel/two", [{path, Path}, local, silent]))]),

    %% The release starts `counter`, whose tree starts `counter_srv` (D436).
    Call = "logger:remove_handler(default), P = counter_srv, "
           "Seed = fun({'EXIT', {{undef, [{M, F, _, _} | _]}, _}}) -> {undef, M, F}; (V) -> V end, "
           "io:format(\"~0p~n\", [{code:get_mode(), gen_server:call(P, count), gen_server:call(P, count), "
           "Seed(catch gen_server:call(P, seed))}]), halt().",
    io:format("booted embedded, calls and entropy: ~s", [boot("rel/one", Call)]),
    Status = os:cmd("erl -boot rel/one -mode embedded -noshell -eval 'init:stop(3)'; echo $?"),
    io:format("init:stop(3) from a booted release: exit ~s", [Status]),

    %% D434 · a main as an application, which ends the node with init:stop.
    {ok, [{application, hello, HelloKeys}]} = file:consult("hello.otp/ebin/hello.app"),
    io:format("hello.app: mod ~0p, env ~0p~n", [proplists:get_value(mod, HelloKeys), proplists:get_value(env, HelloKeys)]),
    rel("hello", [hello, crypto]),
    {ok, _, _} = systools:make_script("rel/hello", [{path, [filename:absname("hello.otp/ebin")]}, local, silent]),
    Run = fun(Extra, Args) ->
        string:trim(os:cmd("erl -boot rel/hello -mode embedded -noshell " ++ Extra ++ " -extra " ++ Args ++ " 2>&1; echo \"(exit $?)\""))
    end,
    io:format("release, main completes after setExitCode 4: ~0p~n", [lines(Run("", "status a b"))]),
    io:format("release, exitWithCode 5: ~0p~n", [lines(Run("", "exit"))]),
    io:format("release, stopped from outside inside a bracket: ~0p~n",
              [lines(Run("-eval 'timer:apply_after(500, init, stop, [])'", "hold"))]),
    io:format("the escript, the same two: ~0p ~0p~n",
              [lines(string:trim(os:cmd("./hello.escript status a b; echo \"(exit $?)\""))),
               lines(string:trim(os:cmd("./hello.escript exit; echo \"(exit $?)\"")))]).

lines(Text) -> string:split(Text, "\n", all).

mods(Dir) -> lists:sort([filename:basename(F, ".beam") || F <- filelib:wildcard(Dir ++ "/*.beam")]).
md5(Dir, M) -> {ok, {_, Md5}} = beam_lib:md5(Dir ++ "/" ++ M ++ ".beam"), Md5.
imports(Dir) ->
    lists:append([begin {ok, {_, [{imports, I}]}} = beam_lib:chunks(Dir ++ "/" ++ M ++ ".beam", [imports]),
                        [atom_to_list(X) || {X, _, _} <- I] end || M <- mods(Dir)]).
app(M) ->
    case code:which(list_to_atom(M)) of
        preloaded -> erts;
        non_existing -> {missing, M};
        P -> [_, R] = string:split(P, "/lib/", trailing), list_to_atom(hd(string:split(R, "-")))
    end.

rel(Name, Apps) ->
    Erts = erlang:system_info(version),
    V = fun(X) -> {ok, Vsn} = application:get_key(X, vsn), Vsn end,
    Otp = [kernel, stdlib, sasl],
    Entries = [{X, V(X)} || X <- Otp] ++ [case lists:member(X, [crypto]) of true -> {X, V(X)}; false -> {X, "0.1.0"} end || X <- Apps],
    ok = file:write_file("rel/" ++ Name ++ ".rel", io_lib:format("~p.~n", [{release, {Name, "1"}, {erts, Erts}, Entries}])).

short({ok, _, _}) -> ok;
short({error, systools_make, {duplicate_modules, Dups}}) -> {duplicate_modules, length(Dups), [M || {{M, _, _}, _} <- Dups]};
short({error, systools_make, {undefined_applications, Apps}}) -> {undefined_applications, Apps};
short(Other) -> Other.

boot(Rel, Eval) ->
    os:cmd("erl -boot " ++ Rel ++ " -mode embedded -noshell -eval '" ++ Eval ++ "' 2>&1 | head -1").

rm(Dir) -> os:cmd("rm -rf " ++ Dir).
