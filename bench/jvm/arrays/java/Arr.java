package geng;

import java.lang.reflect.Array;

/**
 * What an array is: Java's own. An append and a slice copy, and nothing is converted for Java.
 */
final class Arr {
  private Arr() {}

  static Object made(Object items) { return items; }
  /** The elements as a Java array nobody writes. */
  static Object of(Object a) { return a; }
  static Object copy(Object a) { return part(a, 0, length(a)); }
  static Object block(Object a) { return a; }
  static int from(Object a) { return 0; }
  static int length(Object a) { return Array.getLength(a); }
  static int getI1(Object a, int i) { return ((byte[]) a)[i]; }
  static int getI2(Object a, int i) { return ((short[]) a)[i]; }
  static int getI4(Object a, int i) { return ((int[]) a)[i]; }
  static long getI8(Object a, int i) { return ((long[]) a)[i]; }
  static float getF4(Object a, int i) { return ((float[]) a)[i]; }
  static double getF8(Object a, int i) { return ((double[]) a)[i]; }
  static Object getP(Object a, int i) { return ((Object[]) a)[i]; }

  static Object slice(Object a, int from, int to) { return to - from == length(a) ? a : part(a, from, to - from); }
  static Object append(Object a, Object b) {
    int x = length(a), y = length(b);
    if (x == 0) return b;
    if (y == 0) return a;
    Object it = like(a, sum(x, y));
    System.arraycopy(a, 0, it, 0, x);
    System.arraycopy(b, 0, it, x, y);
    return it;
  }

  /** A new Java array of some of another's elements. */
  static Object part(Object block, int from, int n) {
    Object it = like(block, n);
    System.arraycopy(block, from, it, 0, n);
    return it;
  }
  static Object like(Object block, int n) {
    if (block instanceof Object[]) return new Object[n];
    if (block instanceof int[]) return new int[n];
    if (block instanceof byte[]) return new byte[n];
    if (block instanceof short[]) return new short[n];
    if (block instanceof double[]) return new double[n];
    if (block instanceof long[]) return new long[n];
    return new float[n];
  }
  private static int sum(int x, int y) {
    if (x + y < 0) throw new Crash("an Array longer than 2^31 - 1");
    return x + y;
  }
}
