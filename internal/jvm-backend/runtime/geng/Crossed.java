package geng;

/** The types of a library that have a class of their own, by number. A library has its own class of this name in place of this one, which is a program's, and knows none. */
public final class Crossed {
  private Crossed() {}
  public static Class<?> type(int n) { throw new AssertionError(); }
  public static Object wrap(int n, Object it) { throw new AssertionError(); }
  public static Object function(int n, Object it) { throw new AssertionError(); }
}
