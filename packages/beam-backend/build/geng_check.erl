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
%% with `EBIN` first on the code path as a program built here sees it.
%%
%% Every problem is written on standard error, one a line group, and the status
%% is 1 if there was any, so `geng make` can say the build stopped here without
%% saying again what this said.

-module(geng_check).
-export([main/1]).

main(Args) ->
    {[Ebin | Ext], ["--" | Words]} = lists:splitwith(fun(A) -> A =/= "--" end, Args),
    Shadowing = [M || M <- Ext, code:which(list_to_atom(M)) =/= non_existing],
    true = code:add_patha(Ebin),
    %% A row that calls a module the build shadows is not reported again: the
    %% module OTP loads is its own, and that is the problem already written.
    Calls = [C || C = {_, M, _, _} <- calls(Words), not lists:member(atom_to_list(M), Shadowing)],
    Missing = [P || P <- [call(C) || C <- Calls], P =/= ok],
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

call({Extern, Module, Function, Arity}) ->
    case code:ensure_loaded(Module) of
        {module, Module} ->
            case erlang:function_exported(Module, Function, Arity) of
                true -> ok;
                false -> no_function(Extern, Module, Function, Arity)
            end;
        {error, _} ->
            io_lib:format(
                "The extern ~s calls ~s:~s/~b,~n"
                "and there is no module ~s: no package has src/Ext/~s.erl,~n"
                "and Erlang/OTP has no module by that name.~n",
                [Extern, Module, Function, Arity, Module, Module])
    end.

no_function(Extern, Module, Function, Arity) ->
    Same = lists:sort([A || {F, A} <- Module:module_info(exports), F =:= Function]),
    Has = case Same of
        [] -> io_lib:format("no ~s at any arity", [Function]);
        _ -> io_lib:format("~s at ~s and no other", [Function, arities(Same)])
    end,
    io_lib:format(
        "The extern ~s calls ~s:~s/~b,~n"
        "and ~s exports ~s.~n"
        "A Task extern's Erlang function takes its arguments and then a Succeed~n"
        "and a Fail; an @externPure's takes its arguments (D387).~n",
        [Extern, Module, Function, Arity, whose(Module), Has]).

%% Erlang/OTP's module, or the build's own, which is what an author can act
%% on; a path would name one machine's installation.
whose(Module) ->
    case code:which(Module) of
        Path when is_list(Path) ->
            case lists:prefix(code:lib_dir(), Path) of
                true -> io_lib:format("Erlang/OTP's ~s", [Module]);
                false -> io_lib:format("src/Ext/~s.erl", [Module])
            end;
        _ ->
            io_lib:format("Erlang/OTP's ~s", [Module])
    end.

arities(As) ->
    lists:join(" and ", [integer_to_list(A) || A <- As]).
