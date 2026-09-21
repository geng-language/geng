#!/usr/bin/env escript
%% §FD2: Erlang's math module over the same inputs. A non-finite input
%% cannot be bound (warts.md A1) and is reported rather than crashing, and a
%% domain error raises, which is reported too.
main([Fn]) -> F=list_to_atom(Fn), loop(F).
fl(W) -> case <<W:64>> of <<D/float>> -> D; _ -> nonfinite end.
loop(F) -> case io:get_line("") of eof -> ok; L ->
  Ws=[list_to_integer(W,16)||W<-string:lexemes(string:trim(L)," ")],
  Ds=[fl(W) || W<-Ws],
  R = case lists:member(nonfinite,Ds) of true -> "nonfinite"; false ->
        try apply(math,F,Ds) of V -> <<B:64>> = <<V/float>>, io_lib:format("~16.16.0b",[B]) catch _:_ -> "raise" end end,
  io:put_chars([R,"\n"]), loop(F) end.
