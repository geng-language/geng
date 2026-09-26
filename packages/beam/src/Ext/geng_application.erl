%% `Beam.Application`'s extern (geng-lang m2-beam-toptier.md §TT3): a key of
%% an application's environment, as the term it is. The Geng side checks it
%% against the type the program asked for (`Inbound`, D419).
%%
%% An empty application name means the calling process's own, which is the
%% application whose group leader it has.

-module(geng_application).
-export([get_env/4]).

%% D476 · these rows answer before they return in a tree of one, so it runs
%% them in place (geng-lang m2-beam-toptier.md §TT46).
-geng_direct([{get_env, 4}]).

get_env(<<>>, Key, Succeed, Fail) ->
    case application:get_application() of
        {ok, App} -> get_env(App, Key, Succeed, Fail);
        undefined -> Fail(noApplication), none
    end;
get_env(App, Key, Succeed, Fail) when is_binary(App) ->
    get_env(erlang:binary_to_atom(App, utf8), Key, Succeed, Fail);
get_env(App, Key, Succeed, Fail) ->
    case application:get_env(App, erlang:binary_to_atom(Key, utf8)) of
        {ok, Value} -> Succeed(Value);
        undefined -> Fail({notSet, Key})
    end,
    none.
