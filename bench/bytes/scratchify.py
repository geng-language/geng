import sys
src, dst = sys.argv[1], sys.argv[2]
s=open(src).read()
pairs={'(new Float32Array((new Uint32Array([ ':'_f32FromBits(','(new Float64Array((new BigUint64Array([ ':'_f64FromBits(','(new Uint32Array((new Float32Array([ ':'_f32Bits(','(new BigUint64Array((new Float64Array([ ':'_f64Bits('}
n=0
for a,b in pairs.items(): n+=s.count(a); s=s.replace(a,b)
assert s.count(' ])).buffer))[0]')==n
s=s.replace(' ])).buffer))[0]',')')
h='''
var _S64 = new Float64Array(1), _S64u = new BigUint64Array(_S64.buffer), _S32 = new Float32Array(1), _S32u = new Uint32Array(_S32.buffer);
function _f32FromBits(x) { _S32u[0] = x; return _S32[0]; }
function _f64FromBits(x) { _S64u[0] = x; return _S64[0]; }
function _f32Bits(x) { _S32[0] = x; return _S32u[0]; }
function _f64Bits(x) { _S64[0] = x; return _S64u[0]; }
'''
i=s.index('\n')+1; s=s[:i]+h+s[i:]
open(dst,'w').write(s)
print(n, 'float bits sites')
