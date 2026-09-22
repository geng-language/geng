-module(believed_ext).
-export([any_term/1, reply/3, dict/1]).

%% Terms an Erlang implementation could hand back, by name.
term(<<"a string">>) -> <<"hello">>;
term(<<"an int">>) -> 5;
term(<<"a list">>) -> "hello".

any_term(Which) -> term(Which).

reply(Which, Succeed, _Fail) -> Succeed(term(Which)), none.

%% A `Dict` is Geng's own red-black tree (D367): a node is
%% `{rBNode_gren_builtin, #{color, key, value, left, right}}`.
dict(<<"a map">>) -> #{<<"a">> => 1, <<"b">> => 2};
dict(<<"in order">>) -> node(black, <<"b">>, 2, node(red, <<"a">>, 1, empty(), empty()), empty());
%% `c` sits left of `b`, where no insertion puts it.
dict(<<"out of order">>) -> node(black, <<"b">>, 2, node(red, <<"c">>, 3, empty(), empty()), empty()).

node(Color, K, V, L, R) ->
    {rBNode_gren_builtin, #{color => Color, key => K, value => V, left => L, right => R}}.

empty() -> rBEmpty_gren_builtin.
