// docs/pre-m3-js.md §JS4: D443's question asked on JavaScript. A red-black
// insert (Okasaki's balance) and a fold, 200,000 keys, over two nodes:
//
//   nested  { $: 'N', a: { color, key, left, right, value } }, which is how
//           Geng and stock Gren both emit core's RBNode_gren_builtin
//   flat    { $: 'N', color, key, left, right, value }, D443's shape
//
//   node flat-nodes.js nested|flat      (median of 7 runs after 3 warm-ups)
const E = {$:'E'};
function mkN(c,k,l,r,v){return {$:'N',a:{color:c,key:k,left:l,right:r,value:v}};}
function insN(t,k,v){ if(t.$==='E') return mkN(0,k,E,E,v); const n=t.a;
  if(k<n.key) return balN(n.color,n.key,insN(n.left,k,v),n.right,n.value);
  if(k>n.key) return balN(n.color,n.key,n.left,insN(n.right,k,v),n.value);
  return mkN(n.color,k,n.left,n.right,v);}
function red(t){return t.$==='N'&&t.a.color===0;}
function balN(c,k,l,r,v){
  if(c===1){
    if(red(l)&&red(l.a.left)){const x=l.a.left.a;return mkN(0,l.a.key,mkN(1,x.key,x.left,x.right,x.value),mkN(1,k,l.a.right,r,v),l.a.value);}
    if(red(l)&&red(l.a.right)){const y=l.a.right.a;return mkN(0,y.key,mkN(1,l.a.key,l.a.left,y.left,l.a.value),mkN(1,k,y.right,r,v),y.value);}
    if(red(r)&&red(r.a.left)){const y=r.a.left.a;return mkN(0,y.key,mkN(1,k,l,y.left,v),mkN(1,r.a.key,y.right,r.a.right,r.a.value),y.value);}
    if(red(r)&&red(r.a.right)){const z=r.a.right.a;return mkN(0,r.a.key,mkN(1,k,l,r.a.left,v),mkN(1,z.key,z.left,z.right,z.value),r.a.value);}
  }
  return mkN(c,k,l,r,v);}
function foldN(t,acc){ if(t.$==='E') return acc; const n=t.a; return foldN(n.right, foldN(n.left,acc)+n.value);}
function mkF(c,k,l,r,v){return {$:'N',color:c,key:k,left:l,right:r,value:v};}
function insF(t,k,v){ if(t.$==='E') return mkF(0,k,E,E,v);
  if(k<t.key) return balF(t.color,t.key,insF(t.left,k,v),t.right,t.value);
  if(k>t.key) return balF(t.color,t.key,t.left,insF(t.right,k,v),t.value);
  return mkF(t.color,k,t.left,t.right,v);}
function redF(t){return t.$==='N'&&t.color===0;}
function balF(c,k,l,r,v){
  if(c===1){
    if(redF(l)&&redF(l.left)){const x=l.left;return mkF(0,l.key,mkF(1,x.key,x.left,x.right,x.value),mkF(1,k,l.right,r,v),l.value);}
    if(redF(l)&&redF(l.right)){const y=l.right;return mkF(0,y.key,mkF(1,l.key,l.left,y.left,l.value),mkF(1,k,y.right,r,v),y.value);}
    if(redF(r)&&redF(r.left)){const y=r.left;return mkF(0,y.key,mkF(1,k,l,y.left,v),mkF(1,r.key,y.right,r.right,r.value),y.value);}
    if(redF(r)&&redF(r.right)){const z=r.right;return mkF(0,r.key,mkF(1,k,l,r.left,v),mkF(1,z.key,z.left,z.right,z.value),r.value);}
  }
  return mkF(c,k,l,r,v);}
function foldF(t,acc){ if(t.$==='E') return acc; return foldF(t.right, foldF(t.left,acc)+t.value);}
function blk(t,f){return t.$==='E'?t:f(t);}
const which=process.argv[2], N=200000;
const keys=[];let s=12345;for(let i=0;i<N;i++){s=(s*1103515245+12345)&0x7fffffff;keys.push(s%1000000);}
function run(){ let t=E;
  if(which==='nested'){for(const k of keys){t=insN(t,k,1);t=blk(t,x=>mkN(1,x.a.key,x.a.left,x.a.right,x.a.value));}return foldN(t,0);}
  else{for(const k of keys){t=insF(t,k,1);t=blk(t,x=>mkF(1,x.key,x.left,x.right,x.value));}return foldF(t,0);} }
for(let i=0;i<3;i++)run();
const ts=[];for(let i=0;i<7;i++){const a=process.hrtime.bigint();run();ts.push(Number(process.hrtime.bigint()-a)/1e6);}
ts.sort((a,b)=>a-b);console.log(which,'median ms',ts[3].toFixed(1));
