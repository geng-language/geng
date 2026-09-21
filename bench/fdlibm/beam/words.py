# §FD3: app@Fdlibm.erl with highWord, lowWord and withHighWord answered by binary
# syntax on a float, which is what a word primitive's Erlang would be, written
# out as app@FdlibmWords.erl. The atoms for NaN and the infinities still take
# the compiled path.
import re

s = open("app.ebin/app@Fdlibm.erl").read()
s = s.replace("-module(app@Fdlibm).", "-module(app@FdlibmWords).").replace("app@Fdlibm:", "app@FdlibmWords:")
high = "core@UInt64:toIntWrap(core@Bitwise:'$i$Bits$UInt64$shiftRightZfBy'(32, core@Math:toBits(Va0_x)))."
low = "core@UInt64:toIntWrap(core@Math:toBits(Va0_x))."
assert high in s and low in s
s = s.replace(high, "case Va0_x of X when erlang:is_float(X) -> <<H:32/signed, _:32>> = <<X/float>>, H; _ -> " + high[:-1] + " end.")
s = s.replace(low, "case Va0_x of X when erlang:is_float(X) -> <<_:32, L:32/signed>> = <<X/float>>, L; _ -> " + low[:-1] + " end.")
m = re.search(r"withHighWord\(Va0_hi, Va1_x\) ->\n.*?\.\n", s, re.S)
s = s.replace(m.group(0), "withHighWord(Va0_hi, Va1_x) when erlang:is_float(Va1_x) ->\n    <<_:32, L:32>> = <<Va1_x/float>>, <<Y/float>> = <<Va0_hi:32, L:32>>, Y;\n" + m.group(0))
open("app@FdlibmWords.erl", "w").write(s)
