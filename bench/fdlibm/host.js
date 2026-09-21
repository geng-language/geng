// §FD2: the host's Math.* over the same inputs.
const fs=require('fs');const fn=process.argv[2];const lines=fs.readFileSync(0,'utf8').trim().split('\n');
const dv=new DataView(new ArrayBuffer(8));const d=h=>{dv.setBigUint64(0,BigInt('0x'+h));return dv.getFloat64(0)};
const f={sin:Math.sin,cos:Math.cos,tan:Math.tan,atan:Math.atan,asin:Math.asin,acos:Math.acos,log:Math.log,log10:Math.log10,pow:Math.pow,atan2:Math.atan2}[fn];
let out=[];for(const l of lines){const p=l.split(' ');const r=p.length>1?f(d(p[0]),d(p[1])):f(d(p[0]));dv.setFloat64(0,r);out.push(dv.getBigUint64(0).toString(16).padStart(16,'0'));}
console.log(out.join('\n'));
