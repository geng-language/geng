%% D433 · a build's OTP application resource file (`docs/m2-otp-app.md` §OA8).
%%
%% A `beam` build is one OTP application (D435): every module it wrote, the
%% emitted ones, the runtime's and each package's `src/Ext`, under the name and
%% version its manifest gives (D432). A build runs this with the toolchain's
%% `escript` once `erlc` has written the modules:
%%
%%     escript geng_appfile.erl EBIN SRC NAME VSN START TREE
%%
%% It writes `EBIN/NAME.app` and `SRC/NAME.app.src`. Every Geng application's
%% start module is the runtime's `geng_app` (D434), and `START` is what it
%% starts, the application's `geng_start` environment value: `library`, or
%% `main` for a build with a `main`, which `geng_main` runs. `TREE` is `none`,
%% or the module whose `supervisor` value is the application's tree (D436),
%% which must export it, or the manifest named a module that has none.
%%
%% **The applications it needs are computed, not written down** (§OA2.3): each
%% module's imports, every module the build does not have mapped to the
%% application whose `ebin` holds it on this node's code path — OTP's, or one
%% of `erlang-libraries`' on `ERL_LIBS` (D418). `kernel` and `stdlib` always,
%% and `crypto` because `core`'s `Random` row calls it: a release that does not
%% include an application does not have its modules, and in embedded mode a
%% call to one is `undef`.
%%
%% A name OTP or `ERL_LIBS` already has is refused, since the release would
%% have two applications of one name. Problems go to standard error and the
%% status is 1, so `geng make` can say the build stopped here without saying
%% again what this said.

-module(geng_appfile).
-export([main/1]).

main([Ebin, Src, Name, Vsn, Start, Tree]) ->
    App = list_to_atom(Name),
    case code:lib_dir(App) of
        {error, bad_name} ->
            write(Ebin, Src, App, Vsn, start(Start), tree(Ebin, Tree));
        Dir ->
            io:put_chars(standard_error,
                io_lib:format(
                    "The application is named ~s, and ~s is already an application~n"
                    "this node can load, at ~s. A release cannot hold two of one name,~n"
                    "so give this one another in geng.toml's [application] name.~n",
                    [Name, Name, Dir])),
            halt(1)
    end.

start("library") -> library;
start("main") -> {main, geng_main}.

tree(_, "none") ->
    none;
tree(Ebin, Module) ->
    M = list_to_atom(Module),
    %% read from the module's `.beam`, which runs nothing: loading it ran its
    %% `-on_load` on the machine doing the build, and with `EBIN` on the code
    %% path a build module named like OTP's was loaded for this script's own
    %% calls (a security review's T1, as `geng_check.erl`)
    Exports = case beam_lib:chunks(filename:join(Ebin, Module ++ ".beam"), [exports]) of
        {ok, {_, [{exports, E}]}} -> E;
        _ -> []
    end,
    case lists:member({supervisor, 0}, Exports) of
        true ->
            {M, geng_supervisor};
        false ->
            io:put_chars(standard_error,
                io_lib:format(
                    "geng.toml's [application] supervisor names the module whose `supervisor`~n"
                    "value is the application's tree, and ~s exposes no~n"
                    "`supervisor : Beam.Supervisor.Supervisor`.~n",
                    [Module])),
            halt(1)
    end.

write(Ebin, Src, App, Vsn, Start, Tree) ->
    Modules = lists:sort([list_to_atom(filename:basename(F, ".beam")) || F <- filelib:wildcard(filename:join(Ebin, "*.beam"))]),
    Needs = needs(Ebin, Modules),
    Keys = [{description, "the Geng application " ++ atom_to_list(App)}, {vsn, Vsn}]
        ++ [{modules, Modules}, {registered, []}, {applications, Needs},
            {mod, {geng_app, []}},
            {env, [{geng_start, Start}, {geng_supervisor, Tree}, {geng_build, build(Ebin, Modules)}]}],
    ok = file:write_file(filename:join(Ebin, atom_to_list(App) ++ ".app"), term({application, App, Keys})),
    %% rebar3 and mix compile from `src`, and fill `modules` in themselves.
    SrcKeys = [K || K = {Key, _} <- Keys, Key =/= modules],
    ok = file:write_file(filename:join(Src, atom_to_list(App) ++ ".app.src"), term({application, App, SrcKeys})),
    halt(0).

%% D440 · the build's identity: a digest over the code of every module it
%% wrote (`beam_lib:md5/1`, which leaves out the compile information and so
%% the path it was built at), which `geng_nodes` compares across nodes.
build(Ebin, Modules) ->
    Digests = [begin {ok, {_, D}} = beam_lib:md5(filename:join(Ebin, atom_to_list(M) ++ ".beam")), D end || M <- Modules],
    binary:encode_hex(erlang:md5(Digests), lowercase).

%% `kernel` and `stdlib` first, then every other application in name order.
needs(Ebin, Modules) ->
    Called = lists:usort(lists:append([imports(Ebin, M) || M <- Modules])) -- Modules,
    Apps = lists:usort(lists:append([application(M) || M <- Called])),
    [kernel, stdlib | Apps -- [kernel, stdlib]].

imports(Ebin, Module) ->
    {ok, {_, [{imports, Imports}]}} =
        beam_lib:chunks(filename:join(Ebin, atom_to_list(Module) ++ ".beam"), [imports]),
    [M || {M, _, _} <- Imports].

%% The application whose `ebin` holds `Module`: the `.app` beside it. A
%% preloaded module is `erts`'s, which no `.app` names; a module the node does
%% not have is D413's to report, and is not guessed at here.
application(Module) ->
    case code:which(Module) of
        Path when is_list(Path) ->
            [list_to_atom(filename:basename(A, ".app")) || A <- filelib:wildcard(filename:join(filename:dirname(Path), "*.app"))];
        _ ->
            []
    end.

term(Term) -> io_lib:format("~p.~n", [Term]).
