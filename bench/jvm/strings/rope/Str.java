package geng;

/**
 * What a string is: Java's own, or two strings not yet put together, as V8's
 * ropes are. The first read of its characters puts it together, once.
 */
final class Str {
  private Str() {}
  /** Below this many units an append copies. V8 has 13; here that made short strings 40% slower, and 64 or more did not. */
  private static final int SHORT = Integer.getInteger("geng.short", 256);

  static final class Rope {
    final int length;
    /** flat is written after the parts are read and before they are let go, so any thread sees one or the other. */
    private volatile String flat;
    private Object left, right;
    Rope(Object left, Object right, int length) { this.left = left; this.right = right; this.length = length; }

    @Override public String toString() {
      String f = flat;
      if (f != null) return f;
      synchronized (this) {
        if (flat == null) { flat = together(); left = right = null; }
        return flat;
      }
    }
    /** From the end to the start, so that a loop's rope, deep on its left, needs a stack of one. */
    private String together() {
      char[] out = new char[length];
      int at = length;
      java.util.ArrayDeque<Object> todo = new java.util.ArrayDeque<>();
      todo.push(left); todo.push(right);
      while (!todo.isEmpty()) {
        Object it = todo.pop();
        String s = null;
        if (it instanceof String) s = (String) it;
        else {
          Rope r = (Rope) it;
          s = r.flat;
          if (s == null) synchronized (r) {
            s = r.flat;
            if (s == null) { todo.push(r.left); todo.push(r.right); }
          }
        }
        if (s != null) { at -= s.length(); s.getChars(0, s.length(), out, at); }
      }
      return new String(out);
    }
  }

  static String of(Object s) { return s instanceof String ? (String) s : s.toString(); }
  static int units(Object s) { return s instanceof String ? ((String) s).length() : ((Rope) s).length; }
  static Object append(Object a, Object b) {
    int x = units(a), y = units(b);
    if (x == 0) return b;
    if (y == 0) return a;
    int n = x + y;
    if (n < 0) throw new Crash("a String longer than 2^31 - 1");
    if (n < SHORT) return of(a).concat(of(b));
    return new Rope(a, b, n);
  }
}
