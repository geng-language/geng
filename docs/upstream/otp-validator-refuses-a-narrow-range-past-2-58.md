# `erlc` fails its own consistency check for a narrow range of large numbers

**Repository:** `erlang/otp`
**Found against:** Erlang/OTP 28.5.0.11; the same on 29.2.1, the latest release, and on 27.3.4.21
**Filed:** 2027-01-02, as [otp#12578](https://github.com/erlang/otp/issues/12578).

The text below is in the form of `erlang/otp`'s bug report. Its title:

> [erlc] bad_typed_register for a narrow range of large numbers tested with is_integer, since 28.5.0.7

---

**Describe the bug**

The compiler fails an internal consistency check (`bad_typed_register`) on
arithmetic with a number it knows to be in a narrow range far from zero, where an
`is_integer/1` test and a comparison guard have both been passed over.

**To Reproduce**

Compile this module with `erlc bug.erl`:

```erlang
-module(bug).
-export([f/1]).

f(B) when B >= 7, B =< 15 ->
    W = B - 9223372036854775807,
    if
        is_integer(W), W < 0 -> ok;
        true -> W + 1
    end.
```

Output:

```
bug:1: function f/1+15:
  Internal consistency check failed - please report this bug.
  Instruction: {gc_bif,'+',
                       {f,0},
                       1,
                       [{tr,{x,0},
                            {t_number,{-9223372036854775800,
                                       -9223372036854775792}}},
                        {integer,1}],
                       {x,0}}
  Error:       {bad_typed_register,
                   {t_float,{-9.223372036854776e18,-9.223372036854776e18}},
                   {t_number,{-9223372036854775800,-9223372036854775792}}}:
```

**Expected behavior**

The module compiles. 28.5.0.6 compiles it.

**Affected versions**

Releases run as released:

| Version | Result |
|---|---|
| 29.2.1 | fails |
| 29.0-rc1 | compiles |
| 28.5.0.11 | fails |
| 28.0, 28.5.0.5, 28.5.0.6 | compiles |
| 27.3.4.21 | fails |
| 26.2.5.6, 27.2, 27.3.4.17 | compiles |

On the 28 line it starts with 28.5.0.7, and with 9e3778ba75 ("Ensure quick
convergence in value range analysis", for #11534): 28.5.0.6 with only
`beam_call_types` taken from that commit's merge, c62acf9a21, fails. (28.5.0.7 and
that mix were tried as compiler modules built from source and run on 28.5.0.11,
not as releases.)

**Additional context**

`B` is a number from 7 to 15 that nothing says is an integer, so it may be a
float. In the last clause the validator has `W` as a float, and the instruction
says it is a number.

It seems to need both ends of `W`'s range to be the same float once converted. With
`B` from 7 to 15, on 29.2.1:

| `W` | Result |
|---|---|
| `B - 72057594037927936` (2^56) | compiles |
| `B - 144115188075855872` (2^57) | compiles |
| `B - 288230376151711744` (2^58) | fails |
| `B - 1152921504606846976` (2^60) | fails |
| `B - 9223372036854775807` (2^63 - 1) | fails |

and with `B - 9223372036854775807`, `B` up to 255 fails and up to 1023 compiles.

It also compiles with `is_integer(B)` in the function's guard, and with either of
the two tests in the `if` alone.

#12287 and #12167 look related and are not the same: those are `bad_arg_type` on
`master`, and released versions compile their examples.

It was found in generated code, by a random test of a compiler that emits Erlang.
