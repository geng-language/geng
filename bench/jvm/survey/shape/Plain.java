public final class Plain {
  static abstract class F2 { abstract int ap(int a, int b); }
  static class Tree { final int tag; Tree(int t) { tag = t; } static final Tree LEAF = new Tree(0); }
  static final class Node extends Tree { final int key; final Object value; final Tree l, r;
    Node(int k, Object v, Tree l, Tree r) { super(1); key = k; value = v; this.l = l; this.r = r; } }
  static Tree insert(int k, Object v, Tree t) {
    if (t.tag == 0) return new Node(k, v, Tree.LEAF, Tree.LEAF);
    Node n = (Node) t;
    if (k < n.key) return new Node(n.key, n.value, insert(k, v, n.l), n.r);
    if (k > n.key) return new Node(n.key, n.value, n.l, insert(k, v, n.r));
    return new Node(k, v, n.l, n.r);
  }
  static int sum(Tree t) { if (t.tag == 0) return 0; Node n = (Node) t; return ((Integer) n.value) + sum(n.l) + sum(n.r); }
  static int fold(F2 f, int z, int[] xs) { int acc = z, i = 0; while (true) { if (i == xs.length) return acc; acc = f.ap(acc, xs[i]); i++; } }
  public static void main(String[] a) {
    Tree t = Tree.LEAF; for (int i = 0; i < 1000; i++) t = insert(i * 7919 % 1000, i, t);
    final int k = a.length;
    System.out.println(new StringBuilder("sum ").append(sum(t)).append(" fold ").append(fold(new F2() { int ap(int x, int y) { return x + y + k; } }, 0, new int[]{1, 2, 3})).toString());
  }
}
