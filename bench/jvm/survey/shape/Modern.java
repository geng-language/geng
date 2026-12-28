import java.util.function.*;
public final class Modern {
  sealed interface Tree permits Leaf, Node {}
  record Leaf() implements Tree { static final Leaf I = new Leaf(); }
  record Node(int key, Object value, Tree l, Tree r) implements Tree {}
  static Tree insert(int k, Object v, Tree t) {
    return switch (t) {
      case Leaf x -> new Node(k, v, Leaf.I, Leaf.I);
      case Node n -> k < n.key ? new Node(n.key, n.value, insert(k, v, n.l), n.r)
                   : k > n.key ? new Node(n.key, n.value, n.l, insert(k, v, n.r)) : new Node(k, v, n.l, n.r);
    };
  }
  static int sum(Tree t) { return t instanceof Node(int k, Object v, Tree l, Tree r) ? ((Integer) v) + sum(l) + sum(r) : 0; }
  static int fold(IntBinaryOperator f, int z, int[] xs) { int acc = z, i = 0; while (true) { if (i == xs.length) return acc; acc = f.applyAsInt(acc, xs[i]); i++; } }
  public static void main(String[] a) {
    Tree t = Leaf.I; for (int i = 0; i < 1000; i++) t = insert(i * 7919 % 1000, i, t);
    int k = a.length; System.out.println("sum " + sum(t) + " fold " + fold((x, y) -> x + y + k, 0, new int[]{1, 2, 3}));
  }
}
