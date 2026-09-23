#!/usr/bin/env escript
%% m2-otp-app.md's systools rows (§OA2, §OA3): run by run.sh after it has
%% built lib-counter.ebin and lib-other.ebin. Everything here is OTP's own:
%% systools, beam_lib and erl -boot, with no rebar3.
-mode(compile).

main(_) ->
    A = "lib-counter.ebin", B = "lib-other.ebin",
    Ma = mods(A), Mb = mods(B),
    Shared = [M || M <- Ma, lists:member(M, Mb)],
    Differ = [M || M <- Shared, md5(A, M) =/= md5(B, M)],
    io:format("modules: counter ~B, other ~B, both ~B, of those different code ~B: ~0p~n",
              [length(Ma), length(Mb), length(Shared), length(Differ), Differ]),
    Apps = lists:usort([app(M) || M <- lists:usort(imports(A) ++ imports(B)) -- (Ma ++ Mb)]),
    io:format("OTP applications the two builds call: ~0p~n", [Apps]),

    rm("rel"),
    mkapp(counter, A, [kernel, stdlib]),
    mkapp(other, B, [kernel, stdlib]),
    [application:load(X) || X <- [kernel, stdlib, sasl, crypto]],
    Path = [filename:absname("rel/lib/*/ebin")],
    rel("one", [counter]),
    rel("two", [counter, other]),
    io:format("a release of one Geng build: ~0p~n", [short(systools:make_script("rel/one", [{path, Path}, local, silent]))]),
    io:format("a release of two: ~0p~n", [short(systools:make_script("rel/two", [{path, Path}, local, silent]))]),

    Call = "logger:remove_handler(default), {ok, P} = geng_server:start_link(app@Counter, #{}), unlink(P), "
           "Seed = fun({'EXIT', {{undef, [{M, F, _, _} | _]}, _}}) -> {undef, M, F}; (V) -> V end, "
           "io:format(\"~0p~n\", [{code:get_mode(), gen_server:call(P, count), gen_server:call(P, count), "
           "Seed(catch gen_server:call(P, seed))}]), halt().",
    io:format("embedded, without crypto: ~s", [boot("rel/one", Call)]),
    mkapp(counter, A, [kernel, stdlib, crypto]),
    rel("one", [counter, crypto]),
    {ok, _, _} = systools:make_script("rel/one", [{path, Path}, local, silent]),
    io:format("embedded, with crypto:    ~s", [boot("rel/one", Call)]),
    Status = os:cmd("erl -boot rel/one -mode embedded -noshell -eval 'init:stop(3)'; echo $?"),
    io:format("init:stop(3) from a booted release: exit ~s", [Status]).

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

mkapp(Name, From, Needs) ->
    Dir = "rel/lib/" ++ atom_to_list(Name) ++ "-0.1.0/ebin",
    ok = filelib:ensure_path(Dir),
    [{ok, _} = file:copy(F, Dir ++ "/" ++ filename:basename(F)) || F <- filelib:wildcard(From ++ "/*.beam")],
    Mods = [list_to_atom(M) || M <- mods(From)],
    ok = file:write_file(Dir ++ "/" ++ atom_to_list(Name) ++ ".app",
        io_lib:format("~p.~n", [{application, Name, [{description, "a Geng library build"}, {vsn, "0.1.0"},
            {modules, Mods}, {registered, []}, {applications, Needs}]}])).

rel(Name, Apps) ->
    Erts = erlang:system_info(version),
    V = fun(X) -> {ok, Vsn} = application:get_key(X, vsn), Vsn end,
    Otp = [kernel, stdlib, sasl],
    Entries = [{X, V(X)} || X <- Otp] ++ [case lists:member(X, [crypto]) of true -> {X, V(X)}; false -> {X, "0.1.0"} end || X <- Apps],
    ok = file:write_file("rel/" ++ Name ++ ".rel", io_lib:format("~p.~n", [{release, {Name, "1"}, {erts, Erts}, Entries}])).

short({ok, _, _}) -> ok;
short({error, systools_make, {duplicate_modules, Dups}}) -> {duplicate_modules, length(Dups), [M || {{M, _, _}, _} <- Dups]};
short(Other) -> Other.

boot(Rel, Eval) ->
    os:cmd("erl -boot " ++ Rel ++ " -mode embedded -noshell -eval '" ++ Eval ++ "' 2>&1 | head -1").

rm(Dir) -> os:cmd("rm -rf " ++ Dir).
