// dict_t.js checked against its own premise (docs/m3-inplace.md §IP3): a
// transient that starts from a `Dict` something else still holds leaves that
// `Dict` as it was. `node check.js`.
var fs = require('fs');
var path = require('path');
var $core$$Dict$Red = { $: 'Red' }, $core$$Dict$Black = { $: 'Black' };
var $core$$Dict$RBEmpty_gren_builtin = { $: 'RBEmpty_gren_builtin' };
var $core$$Maybe$Nothing = { $: 'Nothing' };
var LT = { $: 'LT' }, EQ = { $: 'EQ' }, GT = { $: 'GT' };
function cmp(a, b) { return a < b ? LT : a > b ? GT : EQ; }
eval(fs.readFileSync(path.join(__dirname, 'dict_t.js'), 'utf8').replace(/T_CMP/g, 'cmp').replace(/\bT_/g, 't_'));

function keys(d, out) { if (d.$ === 'RBEmpty_gren_builtin') return out; keys(d.left, out); out.push(d.key + ':' + d.value); keys(d.right, out); return out; }
function check(d) { // red-black invariants; answers black height
  if (d.$ === 'RBEmpty_gren_builtin') return 1;
  if (d.color.$ === 'Red' && ((d.left.color||{}).$ === 'Red' || (d.right.color||{}).$ === 'Red')) throw 'red red';
  var l = check(d.left), r = check(d.right); if (l !== r) throw 'black height';
  return l + (d.color.$ === 'Black' ? 1 : 0);
}
function loop(d, from, to, f) { var o = geng_t_enter(); for (var i = from; i <= to; i++) d = f(i, d); geng_t_owner = o; return d; }
var rnd = 12345; function next() { rnd = (rnd * 1103 + 12345) % 1000003; return rnd; }
var base = loop($core$$Dict$RBEmpty_gren_builtin, 1, 2000, function (i, d) { return t_set(next() % 5000, i, d); });
check(base); var before = JSON.stringify(keys(base, []));
var grown = loop(base, 1, 3000, function (i, d) { return t_set(next() % 7000, -i, d); });
var bumped = loop(base, 1, 3000, function (i, d) { return t_update(next() % 5000, function (m) { return m.$ === 'Just' ? { $: 'Just', a: m.a + 1 } : { $: 'Just', a: 0 }; }, d); });
check(grown); check(bumped); check(base);
if (JSON.stringify(keys(base, [])) !== before) throw 'base changed';
// grown against a model
var model = new Map(); rnd = 12345; for (var i = 1; i <= 2000; i++) model.set(next() % 5000, i);
var m2 = new Map(model); for (var i = 1; i <= 3000; i++) m2.set(next() % 7000, -i);
var want = [...m2.entries()].sort((a, b) => a[0] - b[0]).map(e => e[0] + ':' + e[1]);
if (JSON.stringify(keys(grown, [])) !== JSON.stringify(want)) throw 'grown wrong';
console.log('ok', keys(base, []).length, keys(grown, []).length, keys(bumped, []).length);
