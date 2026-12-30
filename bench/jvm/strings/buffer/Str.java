package geng;

/**
 * What a string is: Java's own, or the first units of a buffer that may hold
 * more, as native's are (D703). An append to what ends where the buffer does
 * writes there, and any other append starts a buffer.
 */
final class Str {
  private Str() {}
  private static final int SHORT = Integer.getInteger("geng.short", 256);

  static final class View {
    final StringBuilder buffer;
    final int length;
    private volatile String flat;
    View(StringBuilder buffer, int length) { this.buffer = buffer; this.length = length; }
    @Override public String toString() {
      String f = flat;
      if (f == null) synchronized (buffer) { flat = f = buffer.substring(0, length); }
      return f;
    }
  }

  static String of(Object s) { return s instanceof String ? (String) s : s.toString(); }
  static int units(Object s) { return s instanceof String ? ((String) s).length() : ((View) s).length; }
  static Object append(Object a, Object b) {
    int x = units(a), y = units(b);
    if (x == 0) return b;
    if (y == 0) return a;
    int n = x + y;
    if (n < 0) throw new Crash("a String longer than 2^31 - 1");
    String more = of(b);
    if (a instanceof View) {
      View v = (View) a;
      synchronized (v.buffer) {
        if (v.buffer.length() == x) { v.buffer.append(more); return new View(v.buffer, n); }
      }
    } else if (n < SHORT) return ((String) a).concat(more);
    return new View(new StringBuilder(n * 2).append(of(a)).append(more), n);
  }

  static String whole(Object s) { return of(s); }
  static int from(Object s) { return 0; }
  static Object slice(Object s, int from, int to) { return of(s).substring(from, to); }
}
