package geng;

/** What a string is: Java's own. An append copies, and nothing is converted for Java. */
final class Str {
  private Str() {}

  static String of(Object s) { return (String) s; }
  static int units(Object s) { return ((String) s).length(); }
  static Object append(Object a, Object b) { return ((String) a).concat((String) b); }
}
