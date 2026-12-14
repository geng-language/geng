%% Log's externs on the BEAM (geng-lang m2-beam-toptier.md D441): a line is a
%% `logger` report, so a release's `sys.config` sets its levels, handlers and
%% formatters as it does for every Erlang library's.
%%
%% The report holds the message and each field under its key, as an atom, since
%% that is what an Erlang handler expects of a report's keys; a key is a fixed
%% name for that reason (`Log.Field`'s documentation). A field's value is the
%% term a structured handler renders as what it is: a binary, an integer, a
%% float, `true` or `false`. The metadata puts the line in the domain `[geng]`
%% and gives it a `report_cb`, so a text formatter writes
%% `message key=value ...` rather than the map.

-module(geng_log).
-export([enabled/3, log/6, set_level/3, format/1]).

%% D476 · these rows answer before they return in a tree of one, so it runs
%% them in place (geng-lang m2-beam-toptier.md §TT46).
-geng_direct([{enabled, 3}, {log, 6}, {set_level, 3}]).

%% Whether `logger` keeps a line at this level from here, asked before the
%% line is built.
enabled(Level, Succeed, _Fail) ->
    Succeed(logger:allow(level(Level), ?MODULE)),
    none.

log(Level, Message, Fields, _Rendered, Succeed, _Fail) ->
    Report = maps:from_list([{message, Message} | [field(F) || F <- erlang:tuple_to_list(Fields)]]),
    logger:log(level(Level), Report, #{domain => [geng], report_cb => fun ?MODULE:format/1}),
    Succeed(#{}),
    none.

set_level(Level, Succeed, _Fail) ->
    ok = logger:set_primary_config(level, level(Level)),
    Succeed(#{}),
    none.

%% A `Field` is D443's flat tuple: key, then value.
field({field, Key, Value}) ->
    {erlang:binary_to_atom(Key, utf8), value(Value)}.

value({text, Text}) -> Text;
value({whole, N}) -> N;
value({real, X}) -> X;
value({truth, B}) -> B.

level(<<"emergency">>) -> emergency;
level(<<"alert">>) -> alert;
level(<<"critical">>) -> critical;
level(<<"error">>) -> error;
level(<<"warning">>) -> warning;
level(<<"notice">>) -> notice;
level(<<"info">>) -> info;
level(<<"debug">>) -> debug.

%% The line a text formatter writes: the message, then each field.
format(#{message := Message} = Report) ->
    Fields = [[" ", erlang:atom_to_binary(K, utf8), "=", text(V)] || {K, V} <- lists:sort(maps:to_list(maps:remove(message, Report)))],
    {"~ts~ts", [Message, Fields]}.

text(V) when is_binary(V) -> V;
text(V) -> io_lib:format("~0tp", [V]).
