%% D413 · what an `erlang` extern row names is there (`docs/m2-beam.md` §BM32).
%%
%% A row names a module of the build's own `src/Ext` or a module of Erlang/OTP,
%% and the front end cannot tell which, or that it is neither: only a node with
%% the toolchain's code path and the build's modules on it can. So a build runs
%% this, with the toolchain's `escript`, once `erlc` has written the modules:
%%
%%     escript geng_check.erl EBIN EXT... -- EXTERN MODULE FUNCTION ARITY ...
%%
%% `EXT` is every module a package's `src/Ext` compiled into `EBIN`. Each must
%% be a name OTP does not already have, since the build's module would shadow
%% OTP's for every caller in the node, not only the program's. Then each call,
%% four words, must be a function its module exports at that arity, looked up
%% in `EBIN` first as a program built here sees it.
%%
%% **No module of the build's is loaded**: their exports are read from the
%% `.beam` files with `beam_lib`, which runs nothing, and `EBIN` never goes on
%% this node's code path. Loading one ran its `-on_load` function on the machine
%% doing the build, so a dependency's `src/Ext` could run any code at build
%% time, which a JavaScript or a native build never does (a security review's
%% T1); and with `EBIN` on the path, a module that shadows OTP's was loaded in
%% OTP's place for the checker's own calls.
%%
%% Every problem is written on standard error, one a line group, and the status
%% is 1 if there was any, so `geng make` can say the build stopped here without
%% saying again what this said.

-module(geng_check).
-export([main/1]).

main(Args) ->
    {[Ebin | Ext], ["--" | Words]} = lists:splitwith(fun(A) -> A =/= "--" end, Args),
    Shadowing = [M || M <- Ext, code:which(list_to_atom(M)) =/= non_existing],
    %% A row that calls a module the build shadows is not reported again: the
    %% module OTP loads is its own, and that is the problem already written.
    Calls = [C || C = {_, M, _, _} <- calls(Words), not lists:member(atom_to_list(M), Shadowing)],
    Missing = [P || P <- [call(Ebin, Ext, C) || C <- Calls], P =/= ok],
    case [shadow(M) || M <- Shadowing] ++ Missing of
        [] -> halt(0);
        Problems ->
            [io:put_chars(standard_error, [P, "\n"]) || P <- Problems],
            halt(1)
    end.

calls([Extern, Module, Function, Arity | Rest]) ->
    [{Extern, list_to_atom(Module), list_to_atom(Function), list_to_integer(Arity)} | calls(Rest)];
calls([]) ->
    [].

shadow(Module) ->
    io_lib:format(
        "src/Ext/~s.erl has the name of an Erlang/OTP module, and would replace~n"
        "OTP's for everything in the node that calls it.~n",
        [Module]).

call(Ebin, Ext, {Extern, Module, Function, Arity}) ->
    case exports(Ebin, Ext, Module) of
        {ok, Exports} ->
            case lists:member({Function, Arity}, Exports) of
                true -> ok;
                false -> no_function(Extern, Module, Function, Arity, Exports, whose(Ext, Module))
            end;
        error ->
            io_lib:format(
                "The extern ~s calls ~s:~s/~b,~n"
                "and there is no module ~s: no package has src/Ext/~s.erl,~n"
                "and Erlang/OTP has no module by that name.~n",
                [Extern, Module, Function, Arity, Module, Module])
    end.

%% What a module exports: the build's own read from its `.beam` file, which
%% loads nothing; OTP's loaded and asked, since it is OTP's code.
exports(Ebin, Ext, Module) ->
    case lists:member(atom_to_list(Module), Ext) of
        true ->
            case beam_lib:chunks(filename:join(Ebin, atom_to_list(Module) ++ ".beam"), [exports]) of
                {ok, {_, [{exports, Exports}]}} -> {ok, Exports};
                _ -> error
            end;
        false ->
            case code:ensure_loaded(Module) of
                {module, Module} -> {ok, Module:module_info(exports)};
                {error, _} -> error
            end
    end.

no_function(Extern, Module, Function, Arity, Exports, Whose) ->
    Same = lists:sort([A || {F, A} <- Exports, F =:= Function]),
    Has = case Same of
        [] -> io_lib:format("no ~s at any arity", [Function]);
        _ -> io_lib:format("~s at ~s and no other", [Function, arities(Same)])
    end,
    io_lib:format(
        "The extern ~s calls ~s:~s/~b,~n"
        "and ~s exports ~s.~n"
        "A Task extern's Erlang function takes its arguments and then a Succeed~n"
        "and a Fail; an @externPure's takes its arguments (D387).~n",
        [Extern, Module, Function, Arity, Whose, Has]).

%% Erlang/OTP's module, or the build's own, which is what an author can act
%% on; a path would name one machine's installation.
whose(Ext, Module) ->
    case lists:member(atom_to_list(Module), Ext) of
        true -> io_lib:format("src/Ext/~s.erl", [Module]);
        false -> io_lib:format("Erlang/OTP's ~s", [Module])
    end.

arities(As) ->
    lists:join(" and ", [integer_to_list(A) || A <- As]).
