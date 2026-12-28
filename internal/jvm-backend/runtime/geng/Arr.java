package geng;

import java.lang.reflect.Array;

/**
 * What an array is: Java's own, or a view of part of one, which a slice and an append answer, so
 * that a slice is O(1) and a push O(1) amortized, as Array's documentation has it.
 */
final class Arr {
  private Arr() {}

  static final class View {
    final Object block;
    final int from, length;
    /** Null where the block is an array of its own, which has no room. */
    final Room room;
    View(Object block, int from, int length, Room room) { this.block = block; this.from = from; this.length = length; this.room = room; }
  }

  /** The room around what a growing array has written: items front up to used are some array's. */
  static final class Room {
    int front, used;
    Room(int front, int used) { this.front = front; this.used = used; }
  }

  static Object made(Object items) { return items; }
  /** The elements as a Java array nobody writes. */
  static Object of(Object a) { return a instanceof View ? copy(a) : a; }
  static Object copy(Object a) { return part(block(a), from(a), length(a)); }
  static int length(Object a) { return a instanceof View ? ((View) a).length : Array.getLength(a); }
  static Object block(Object a) { return a instanceof View ? ((View) a).block : a; }
  static int from(Object a) { return a instanceof View ? ((View) a).from : 0; }
  private static Room room(Object a) { return a instanceof View ? ((View) a).room : null; }

  static int getI1(Object a, int i) {
    if (a instanceof byte[]) return ((byte[]) a)[i];
    View v = (View) a;
    return ((byte[]) v.block)[v.from + i];
  }
  static int getI2(Object a, int i) {
    if (a instanceof short[]) return ((short[]) a)[i];
    View v = (View) a;
    return ((short[]) v.block)[v.from + i];
  }
  static int getI4(Object a, int i) {
    if (a instanceof int[]) return ((int[]) a)[i];
    View v = (View) a;
    return ((int[]) v.block)[v.from + i];
  }
  static long getI8(Object a, int i) {
    if (a instanceof long[]) return ((long[]) a)[i];
    View v = (View) a;
    return ((long[]) v.block)[v.from + i];
  }
  static float getF4(Object a, int i) {
    if (a instanceof float[]) return ((float[]) a)[i];
    View v = (View) a;
    return ((float[]) v.block)[v.from + i];
  }
  static double getF8(Object a, int i) {
    if (a instanceof double[]) return ((double[]) a)[i];
    View v = (View) a;
    return ((double[]) v.block)[v.from + i];
  }
  static Object getP(Object a, int i) {
    if (a instanceof Object[]) return ((Object[]) a)[i];
    View v = (View) a;
    return ((Object[]) v.block)[v.from + i];
  }

  /**
   * A view, or a copy where it would be of four or fewer or would keep over four times itself alive
   * (docs/m3-pushlast.md PL13), which leaves a walk by popFirst linear.
   */
  static Object slice(Object a, int from, int to) {
    int n = to - from, all = length(a);
    if (n == all) return a;
    Object block = block(a);
    int at = from(a) + from;
    if (n > 4 && (long) n * 4 >= Array.getLength(block)) return new View(block, at, n, room(a));
    return made(part(block, at, n));
  }

  /** The shorter written into the longer's room, where the longer ends or starts where that is; or both into a new buffer. */
  static Object append(Object a, Object b) {
    int x = length(a), y = length(b);
    if (x == 0) return b;
    if (y == 0) return a;
    int n = sum(x, y), af = from(a), bf = from(b);
    Object ab = block(a), bb = block(b);
    Room r = room(a);
    if (r != null) synchronized (r) {
      if (r.used == af + x && y <= Array.getLength(ab) - r.used) {
        System.arraycopy(bb, bf, ab, r.used, y);
        r.used += y;
        return new View(ab, af, n, r);
      }
    }
    r = room(b);
    if (r != null) synchronized (r) {
      if (r.front == bf && x <= bf) {
        System.arraycopy(ab, af, bb, bf - x, x);
        r.front -= x;
        return new View(bb, bf - x, n, r);
      }
    }
    int size = n < 4 ? 8 : (int) Math.min(Integer.MAX_VALUE - 8, 2L * n), spare = size - n;
    int front = x >= y ? spare / 4 : spare - spare / 4;
    Object it = like(ab, size);
    System.arraycopy(ab, af, it, front, x);
    System.arraycopy(bb, bf, it, front + x, y);
    return new View(it, front, n, new Room(front, front + n));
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
