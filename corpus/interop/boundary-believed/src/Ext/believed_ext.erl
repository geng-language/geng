-module(believed_ext).
-export([any_term/1, reply/3, dict/1]).

%% Terms an Erlang implementation could hand back, by name.
term(<<"a string">>) -> <<"hello">>;
term(<<"an int">>) -> 5;
term(<<"a list">>) -> "hello".

any_term(Which) -> term(Which).

reply(Which, Succeed, _Fail) -> Succeed(term(Which)), none.

%% A `Dict` is Geng's own red-black tree (D367): a node is D443's flat tuple,
%% `{rBNode_gren_builtin, Color, Key, Left, Right, Value}`.
dict(<<"a map">>) -> #{<<"a">> => 1, <<"b">> => 2};
dict(<<"in order">>) -> node(black, <<"b">>, 2, node(red, <<"a">>, 1, empty(), empty()), empty());
%% `c` sits left of `b`, where no insertion puts it.
dict(<<"out of order">>) -> node(black, <<"b">>, 2, node(red, <<"c">>, 3, empty(), empty()), empty()).

node(Color, K, V, L, R) ->
    {rBNode_gren_builtin, Color, K, L, R, V}.

empty() -> rBEmpty_gren_builtin.
