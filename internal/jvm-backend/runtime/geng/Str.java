package geng;

/**
 * What a string is: Java's own; or two strings not yet put together, as V8's
 * ropes are, which the first read of its characters puts together, once; or
 * part of one of Java's, so that a walk by popFirst does not copy what is left
 * at every step.
 */
final class Str {
  private Str() {}
  /** Below this many units an append copies. V8 has 13; here that made short strings 40% slower, and 64 or more did not. */
  private static final int SHORT = Integer.getInteger("geng.short", 256);

  /** One that is not Java's own. */
  abstract static class Held {
    final int length;
    Held(int length) { this.length = length; }
  }

  static final class Part extends Held {
    final String whole;
    final int from;
    /** Any thread may write it, and each writes the same. */
    private String flat;
    Part(String whole, int from, int length) { super(length); this.whole = whole; this.from = from; }
    @Override public String toString() {
      String f = flat;
      if (f == null) flat = f = whole.substring(from, from + length);
      return f;
    }
  }

  static final class Rope extends Held {
    /** flat is written after the parts are read and before they are let go, so any thread sees one or the other. */
    private volatile String flat;
    private Object left, right;
    Rope(Object left, Object right, int length) { super(length); this.left = left; this.right = right; }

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
        else if (it instanceof Part) { Part p = (Part) it; at -= p.length; p.whole.getChars(p.from, p.from + p.length, out, at); }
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
  static int units(Object s) { return s instanceof String ? ((String) s).length() : ((Held) s).length; }

  /** The string of Java's that a string's characters are in, and where they start there. */
  static String whole(Object s) { return s instanceof String ? (String) s : s instanceof Part ? ((Part) s).whole : s.toString(); }
  static int from(Object s) { return s instanceof Part ? ((Part) s).from : 0; }
  /** By an array's rule (Arr): a short one is copied, and one that would keep over four times itself. */
  static Object slice(Object s, int from, int to) {
    int n = to - from;
    if (n == units(s)) return s;
    String whole = whole(s);
    int at = from(s) + from;
    return n >= SHORT && (long) n * 4 >= whole.length() ? new Part(whole, at, n) : whole.substring(at, at + n);
  }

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
