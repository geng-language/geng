// D518's `Dict` transient by hand on JavaScript (docs/m3-inplace.md §IP3),
// dict_t.h case for case over the node the JavaScript backend emits:
// { $, color, key, left, right, value }, with `o`, the owner, added to every
// node so that persistent and transient nodes keep one shape (§IP4). `patch.py`
// inserts it after `$core$$Dict$balance`, once per program, with T_ replaced
// by the program's prefix and T_CMP by the key's `compare`.

var geng_t_counter = 0;
var geng_t_owner = 0;
function geng_t_enter() {
	var outer = geng_t_owner;
	geng_t_owner = ++geng_t_counter;
	return outer;
}

function T_new(color, key, value, left, right) {
	return { $: 'RBNode_gren_builtin', color: color, key: key, left: left, right: right, value: value, o: geng_t_owner };
}

function T_edit(n) {
	return n.o === geng_t_owner ? n : T_new(n.color, n.key, n.value, n.left, n.right);
}

function T_red(d) {
	return d.$ === 'RBNode_gren_builtin' && d.color.$ === 'Red';
}

function T_balance(n, left, right) {
	if (T_red(right)) {
		if (T_red(left)) {
			var l = T_edit(left), r = T_edit(right), top = T_edit(n);
			l.color = $core$$Dict$Black;
			r.color = $core$$Dict$Black;
			top.color = $core$$Dict$Red;
			if (top.left !== l) top.left = l;
			if (top.right !== r) top.right = r;
			return top;
		}
		var color = n.color;
		var r = T_edit(right), below = T_edit(n);
		var rLeft = r.left;
		below.color = $core$$Dict$Red;
		if (below.left !== left) below.left = left;
		if (below.right !== rLeft) below.right = rLeft;
		r.color = color;
		if (r.left !== below) r.left = below;
		return r;
	}
	if (T_red(left) && T_red(left.left)) {
		var l = T_edit(left);
		var ll = T_edit(l.left);
		var below = T_edit(n);
		var lRight = l.right;
		ll.color = $core$$Dict$Black;
		below.color = $core$$Dict$Black;
		if (below.left !== lRight) below.left = lRight;
		if (below.right !== right) below.right = right;
		l.color = $core$$Dict$Red;
		if (l.left !== ll) l.left = ll;
		if (l.right !== below) l.right = below;
		return l;
	}
	if (n.left === left && n.right === right) return n;
	var top = T_edit(n);
	if (top.left !== left) top.left = left;
	if (top.right !== right) top.right = right;
	return top;
}

function T_setHelp(key, value, dict) {
	if (dict.$ === 'RBEmpty_gren_builtin') {
		return T_new($core$$Dict$Red, key, value, $core$$Dict$RBEmpty_gren_builtin, $core$$Dict$RBEmpty_gren_builtin);
	}
	var c = T_CMP(key, dict.key).$;
	if (c === 'LT') return T_balance(dict, T_setHelp(key, value, dict.left), dict.right);
	if (c === 'GT') return T_balance(dict, dict.left, T_setHelp(key, value, dict.right));
	var e = T_edit(dict);
	e.value = value;
	return e;
}

function T_set(key, value, dict) {
	var r = T_setHelp(key, value, dict);
	if (r.color.$ === 'Red') {
		r = T_edit(r);
		r.color = $core$$Dict$Black;
	}
	return r;
}

var T_unchanged = {}, T_removed = {};

function T_updateHelp(key, alter, dict) {
	if (dict.$ === 'RBEmpty_gren_builtin') {
		var found = alter($core$$Maybe$Nothing);
		if (found.$ !== 'Just') return T_unchanged;
		return T_new($core$$Dict$Red, key, found.a, $core$$Dict$RBEmpty_gren_builtin, $core$$Dict$RBEmpty_gren_builtin);
	}
	var c = T_CMP(key, dict.key).$;
	if (c === 'LT') {
		var l = T_updateHelp(key, alter, dict.left);
		if (l === T_unchanged || l === T_removed) return l;
		return T_balance(dict, l, dict.right);
	}
	if (c === 'GT') {
		var r = T_updateHelp(key, alter, dict.right);
		if (r === T_unchanged || r === T_removed) return r;
		return T_balance(dict, dict.left, r);
	}
	var found = alter({ $: 'Just', a: dict.value });
	if (found.$ !== 'Just') return T_removed;
	var e = T_edit(dict);
	e.value = found.a;
	return e;
}

function T_update(key, alter, dict) {
	var r = T_updateHelp(key, alter, dict);
	if (r === T_unchanged) return dict;
	if (r === T_removed) throw new Error('a transient removal (not in the prototype)');
	if (r.color.$ === 'Red') {
		r = T_edit(r);
		r.color = $core$$Dict$Black;
	}
	return r;
}
