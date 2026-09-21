-module(driver).
-export([main/0]).

%% Hands a library's roots the terms F3 is about, and calls the roots that
%% reach its erlang externs, one row each.
main() ->
    B = 'app@Boundary',
    S = #{count => 0, log => {}},
    Rows = [
        {"int 7", fun() -> B:int(7) end},
        {"int 2^40", fun() -> B:int(1 bsl 40) end},
        {"int 2^31", fun() -> B:int(1 bsl 31) end},
        {"int 1.5", fun() -> B:int(1.5) end},
        {"int a binary", fun() -> B:int(<<"7">>) end},
        {"uint32 -1", fun() -> B:uint32(-1) end},
        {"int8 200", fun() -> B:int8(200) end},
        {"uint8 -1", fun() -> B:uint8(-1) end},
        {"int16 70000", fun() -> B:int16(70000) end},
        {"uint16 70000", fun() -> B:uint16(70000) end},
        {"int64 2^63", fun() -> B:int64(1 bsl 63) end},
        {"uint64 -1", fun() -> B:uint64(-1) end},
        {"float 1.5", fun() -> B:float(1.5) end},
        {"float nan", fun() -> B:float(nan) end},
        {"float 1", fun() -> B:float(1) end},
        {"float32 0.1", fun() -> B:float32(0.1) end},
        {"float32 an atom", fun() -> B:float32(foo) end},
        {"bool true", fun() -> B:bool(true) end},
        {"bool 1", fun() -> B:bool(1) end},
        {"char 65", fun() -> B:char(65) end},
        {"char 0xD800", fun() -> B:char(16#D800) end},
        {"char 0x110000", fun() -> B:char(16#110000) end},
        {"string caf\\u00e9", fun() -> B:string(<<"caf", 233/utf8>>) end},
        {"string latin-1", fun() -> B:string(<<255, 254, 65>>) end},
        {"string a charlist", fun() -> B:string("abc") end},
        {"bytes <<1, 2>>", fun() -> B:bytes(<<1, 2>>) end},
        {"bytes a list", fun() -> B:bytes([1, 2]) end},
        {"unit anything", fun() -> B:unit(anything) end},
        {"ints {2^32 + 1, 2}", fun() -> B:ints({(1 bsl 32) + 1, 2}) end},
        {"ints a list", fun() -> B:ints([1]) end},
        {"ints {1, a binary}", fun() -> B:ints({1, <<"x">>}) end},
        {"maybe {just, 2^32}", fun() -> B:'maybe'({just, 1 bsl 32}) end},
        {"maybe undefined", fun() -> B:'maybe'(undefined) end},
        {"msg {add, 1}", fun() -> B:msg({add, 1}) end},
        {"msg {subtract, 1}", fun() -> B:msg({subtract, 1}) end},
        {"msg {add, 1.5}", fun() -> B:msg({add, 1.5}) end},
        {"msg {add, 1, 2}", fun() -> B:msg({add, 1, 2}) end},
        {"msg named without by", fun() -> B:msg({named, #{label => <<"l">>}}) end},
        {"point with an extra field", fun() -> B:point(#{x => 1, y => 2, z => 3}) end},
        {"update {add, 2^40}", fun() -> B:update({add, 1 bsl 40}, S) end},
        {"update a log that is a list", fun() -> B:update(reset, S#{log => []}) end},
        {"update curried", fun() -> ((B:update())({add, 1.5}))(S) end},
        {"twice doubling", fun() -> B:twice(fun(X) -> X * 2 end) end},
        {"twice 2^40", fun() -> B:twice(fun(_) -> 1 bsl 40 end) end},
        {"twice a binary", fun() -> B:twice(fun(_) -> <<"x">> end) end},
        {"twice a fun/2", fun() -> B:twice(fun(X, _) -> X end) end},
        {"give 7", fun() -> B:give(<<"7">>) end},
        {"give 2^40", fun() -> B:give(<<"2^40">>) end},
        {"give 1.5", fun() -> B:give(<<"1.5">>) end},
        {"give latin-1 as its argument", fun() -> B:give(<<255>>) end},
        {"callWith", fun() -> B:callWith(fun(X) -> X end) end},
        {"task 7", fun() -> geng_rt:run(B:task(<<"7">>)) end},
        {"task 2^40", fun() -> geng_rt:run(B:task(<<"2^40">>)) end},
        {"task a binary", fun() -> geng_rt:run(B:task(<<"a binary">>)) end},
        {"taskFailing 7", fun() -> geng_rt:run(B:taskFailing(<<"7">>)) end},
        {"taskFailing 1.5", fun() -> geng_rt:run(B:taskFailing(<<"1.5">>)) end},
        {"emitted 7", fun() -> geng_rt:run(B:emitted(<<"7">>)) end},
        {"emitted a binary", fun() -> geng_rt:run(B:emitted(<<"a binary">>)) end}
    ],
    [show(Name, Row) || {Name, Row} <- Rows],
    erlang:halt(0).

show(Name, Row) ->
    try Row() of
        V -> io:format("~s = ~0kp~n", [Name, V])
    catch
        error:{geng_boundary, Where, Given, Says} ->
            io:format("~s = crash at ~s: ~s is not ~s~n", [Name, Where, given(Given), Says]);
        Class:Reason ->
            io:format("~s = ~p ~0P~n", [Name, Class, Reason, 8])
    end.

%% A fun prints with its address, which is not the same from build to build.
%% A binary that is not printable ASCII prints as its bytes, which is what the
%% row is about when it is not UTF-8.
given(G) when is_function(G) -> "a fun";
given(G) when is_binary(G) ->
    case lists:all(fun(C) -> C >= 32 andalso C < 127 end, binary_to_list(G)) of
        true -> io_lib:format("~0p", [G]);
        false -> io_lib:format("~w", [G])
    end;
given(G) -> io_lib:format("~0kp", [G]).
