package geng;

import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicLong;

/**
 * The primitives that are not one instruction, each named as Core names it, and the program's entry.
 * A primitive that answers a Bool answers Java's, and the caller makes Geng's tag of it. Held to
 * Android's API 26 (Dnene247): nothing here is newer than Java 8.
 */
public final class Rt {
  private Rt() {}

  // ENTRY

  /** Runs the program on a thread with a 1 GiB stack, as native has (D489). */
  public static void start(Runnable program) throws InterruptedException {
    int[] status = {0};
    Thread t = new Thread(null, () -> {
      try { program.run(); }
      catch (Crash e) { System.err.println("geng: " + e.getMessage()); status[0] = 1; }
      catch (StackOverflowError e) { System.err.println("geng: the stack is exhausted"); status[0] = 1; }
      // Anything else is this backend's fault, and its trace says where.
      catch (Throwable e) { e.printStackTrace(); status[0] = 1; }
    }, "geng", 1L << 30);
    t.start();
    t.join();
    System.out.flush();
    if (status[0] != 0) System.exit(status[0]);
  }
  public static void print(int v) { System.out.println(v); }
  public static void print(double v) { System.out.println(v); }
  public static void print(Object v) { byte[] b = (v + "\n").getBytes(StandardCharsets.UTF_8); System.out.write(b, 0, b.length); }

  public static Crash crash(String why) { return new Crash(why); }
  public static Crash todo(String where, Object message) { return new Crash(where + ": " + message); }

  // INTEGERS: total, as D27 has them. MIN / -1 wraps in Java already.

  public static int i32_div(int a, int b) { return b == 0 ? 0 : a / b; }
  public static int i32_rem(int a, int b) { return b == 0 ? a : a % b; }
  public static int u32_div(int a, int b) { return b == 0 ? 0 : Integer.divideUnsigned(a, b); }
  public static int u32_rem(int a, int b) { return b == 0 ? a : Integer.remainderUnsigned(a, b); }
  public static long i64_div(long a, long b) { return b == 0 ? 0 : a / b; }
  public static long i64_rem(long a, long b) { return b == 0 ? a : a % b; }
  public static long u64_div(long a, long b) { return b == 0 ? 0 : Long.divideUnsigned(a, b); }
  public static long u64_rem(long a, long b) { return b == 0 ? a : Long.remainderUnsigned(a, b); }

  // FLOATS

  public static boolean f64_isnan(double a) { return Double.isNaN(a); }
  public static boolean f64_isinf(double a) { return Double.isInfinite(a); }
  public static double f64_trunc(double a) { return a < 0 ? Math.ceil(a) : Math.floor(a); }
  public static long f64_bits(double a) { return Double.doubleToRawLongBits(a); }
  public static double f64_from_decimal(Object s) { return Double.parseDouble((String) s); }

  // STRINGS: UTF-16, an offset a code unit, as on JavaScript (D8). What a string is, is Str's to say.

  public static Object str_append(Object a, Object b) { return Str.append(a, b); }
  public static Object str_append_u(Object a, Object b) { return Str.append(a, b); }
  public static Object str_append_uu(Object a, Object b) { return Str.append(a, b); }
  public static boolean str_eq(Object a, Object b) { return a == b || Str.units(a) == Str.units(b) && Str.of(a).equals(Str.of(b)); }
  /** Codepoint order: a surrogate is above every other unit. */
  public static int str_cmp(Object a, Object b) {
    String x = Str.of(a), y = Str.of(b);
    int n = Math.min(x.length(), y.length());
    for (int i = 0; i < n; i++) {
      char c = x.charAt(i), d = y.charAt(i);
      if (c != d) return order(c) < order(d) ? -1 : 1;
    }
    return Integer.compare(x.length(), y.length());
  }
  private static int order(char c) { return c < 0xD800 ? c : c < 0xE000 ? c + 0x10000 : c; }
  public static int str_length(Object s) { String x = Str.of(s); return x.codePointCount(0, x.length()); }
  public static int str_end(Object s) { return Str.units(s); }
  public static int str_char_at(Object s, int at) { return Str.of(s).codePointAt(at); }
  public static int str_next(Object s, int at) { return at + (Character.isHighSurrogate(Str.of(s).charAt(at)) ? 2 : 1); }
  public static Object str_slice(Object s, int from, int to) { return Str.of(s).substring(from, to); }
  public static int str_find(Object s, Object needle, int from) {
    String x = Str.of(s);
    return x.indexOf(Str.of(needle), Math.max(0, Math.min(from, x.length())));
  }
  public static int str_offset_to_index(Object s, int at) { return Str.of(s).codePointCount(0, at); }
  public static Object str_from_codepoints(Object cs) { int[] a = (int[]) Arr.of(cs); return new String(a, 0, a.length); }
  public static Object str_join(Object sep, Object items) {
    StringBuilder b = new StringBuilder();
    String between = Str.of(sep);
    Object[] a = (Object[]) Arr.of(items);
    for (int i = 0; i < a.length; i++) { if (i > 0) b.append(between); b.append(Str.of(a[i])); }
    return b.toString();
  }
  public static Object str_to_utf8(Object s) { return Str.of(s).getBytes(StandardCharsets.UTF_8); }
  public static Object str_foldl_P(Object s, Object acc, Object f) {
    String x = Str.of(s);
    for (int i = 0; i < x.length();) { int c = x.codePointAt(i); acc = ((Fn) f).ap_I4P_P(c, acc); i += Character.charCount(c); }
    return acc;
  }
  public static int bytes_length(Object b) { return ((byte[]) b).length; }

  // ARRAYS. What an array is, is Arr's to say; a Java array here has only the elements it was made for.

  /** A Java array the emitted code made, as a value. */
  public static Object arr_made(Object items) { return Arr.made(items); }
  public static int arr_length(Object a) { return Arr.length(a); }
  public static Object arr_slice(Object a, int from, int to) { return Arr.slice(a, from, to); }
  public static Object arr_append(Object a, Object b) { return Arr.append(a, b); }
  public static Object arr_append_u(Object a, Object b) { return Arr.append(a, b); }
  public static Object arr_append_uu(Object a, Object b) { return Arr.append(a, b); }
  public static int arr_get_I1(Object a, int i) { return Arr.getI4(a, i); }
  public static int arr_get_I2(Object a, int i) { return Arr.getI4(a, i); }
  public static int arr_get_I4(Object a, int i) { return Arr.getI4(a, i); }
  public static int arr_get_U(Object a, int i) { return Arr.getI4(a, i); }
  public static long arr_get_I8(Object a, int i) { return Arr.getI8(a, i); }
  public static float arr_get_F4(Object a, int i) { return Arr.getF4(a, i); }
  public static double arr_get_F8(Object a, int i) { return Arr.getF8(a, i); }
  public static Object arr_get_P(Object a, int i) { return Arr.getP(a, i); }
  public static Object arr_set_I1(Object a, int i, int v) { int[] it = (int[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_set_I2(Object a, int i, int v) { int[] it = (int[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_set_I4(Object a, int i, int v) { int[] it = (int[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_set_U(Object a, int i, int v) { int[] it = (int[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_set_I8(Object a, int i, long v) { long[] it = (long[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_set_F4(Object a, int i, float v) { float[] it = (float[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_set_F8(Object a, int i, double v) { double[] it = (double[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_set_P(Object a, int i, Object v) { Object[] it = (Object[]) Arr.copy(a); it[i] = v; return Arr.made(it); }

  /** C7's transient: a buffer, how much of it is live, and whether an Array has it now. */
  static final class Tr {
    Object items; int live; boolean frozen;
    Tr(Object items, int live, boolean frozen) { this.items = items; this.live = live; this.frozen = frozen; }
  }
  private static int[] ints(Tr t, int reach) {
    int[] a = (int[]) t.items;
    if (t.frozen || reach > a.length) { t.items = a = Arrays.copyOf(a, room(a.length, reach)); t.frozen = false; }
    return a;
  }
  private static long[] longs(Tr t, int reach) {
    long[] a = (long[]) t.items;
    if (t.frozen || reach > a.length) { t.items = a = Arrays.copyOf(a, room(a.length, reach)); t.frozen = false; }
    return a;
  }
  private static float[] floats(Tr t, int reach) {
    float[] a = (float[]) t.items;
    if (t.frozen || reach > a.length) { t.items = a = Arrays.copyOf(a, room(a.length, reach)); t.frozen = false; }
    return a;
  }
  private static double[] doubles(Tr t, int reach) {
    double[] a = (double[]) t.items;
    if (t.frozen || reach > a.length) { t.items = a = Arrays.copyOf(a, room(a.length, reach)); t.frozen = false; }
    return a;
  }
  private static Object[] objects(Tr t, int reach) {
    Object[] a = (Object[]) t.items;
    if (t.frozen || reach > a.length) { t.items = a = Arrays.copyOf(a, room(a.length, reach)); t.frozen = false; }
    return a;
  }
  static int room(int have, int reach) {
    if (reach < 0) throw new Crash("an Array longer than 2^31 - 1");
    return reach <= have ? have : (int) Math.min(Integer.MAX_VALUE - 8, Math.max(8L, Math.max((long) have * 2, reach)));
  }
  public static int tr_length(Object t) { return ((Tr) t).live; }
  /** A transient of an array writes to a copy of it, made at the first write. */
  public static Object tr_from_array(Object a) { Object x = Arr.of(a); return new Tr(x, java.lang.reflect.Array.getLength(x), true); }
  public static Object tr_to_array(Object o) {
    Tr t = (Tr) o;
    if (t.live == java.lang.reflect.Array.getLength(t.items)) { t.frozen = true; return Arr.made(t.items); }
    return Arr.made(Arr.part(t.items, 0, t.live));
  }

  public static Object tr_new_I1(int n) { return new Tr(new int[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_I1(int n) { if (n < 0) throw new Crash("an Array longer than 2^31 - 1"); return tr_new_I1(n); }
  public static int tr_get_I1(Object t, int i) { return ((int[]) ((Tr) t).items)[i]; }
  public static Object tr_push_I1(Object o, int v) { Tr t = (Tr) o; ints(t, t.live + 1)[t.live++] = v; return t; }
  public static Object tr_set_I1(Object o, int i, int v) { Tr t = (Tr) o; ints(t, t.live)[i] = v; return t; }
  public static Object tr_fill_I1(Object o, int i, int n, int v) {
    Tr t = (Tr) o; if (n <= 0) return t;
    Arrays.fill(ints(t, Math.max(t.live, i + n)), i, i + n, v); t.live = Math.max(t.live, i + n); return t;
  }

  public static Object tr_new_I2(int n) { return new Tr(new int[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_I2(int n) { if (n < 0) throw new Crash("an Array longer than 2^31 - 1"); return tr_new_I2(n); }
  public static int tr_get_I2(Object t, int i) { return ((int[]) ((Tr) t).items)[i]; }
  public static Object tr_push_I2(Object o, int v) { Tr t = (Tr) o; ints(t, t.live + 1)[t.live++] = v; return t; }
  public static Object tr_set_I2(Object o, int i, int v) { Tr t = (Tr) o; ints(t, t.live)[i] = v; return t; }
  public static Object tr_fill_I2(Object o, int i, int n, int v) {
    Tr t = (Tr) o; if (n <= 0) return t;
    Arrays.fill(ints(t, Math.max(t.live, i + n)), i, i + n, v); t.live = Math.max(t.live, i + n); return t;
  }

  public static Object tr_new_I4(int n) { return new Tr(new int[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_I4(int n) { if (n < 0) throw new Crash("an Array longer than 2^31 - 1"); return tr_new_I4(n); }
  public static int tr_get_I4(Object t, int i) { return ((int[]) ((Tr) t).items)[i]; }
  public static Object tr_push_I4(Object o, int v) { Tr t = (Tr) o; ints(t, t.live + 1)[t.live++] = v; return t; }
  public static Object tr_set_I4(Object o, int i, int v) { Tr t = (Tr) o; ints(t, t.live)[i] = v; return t; }
  public static Object tr_fill_I4(Object o, int i, int n, int v) {
    Tr t = (Tr) o; if (n <= 0) return t;
    Arrays.fill(ints(t, Math.max(t.live, i + n)), i, i + n, v); t.live = Math.max(t.live, i + n); return t;
  }

  public static Object tr_new_U(int n) { return new Tr(new int[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_U(int n) { if (n < 0) throw new Crash("an Array longer than 2^31 - 1"); return tr_new_U(n); }
  public static int tr_get_U(Object t, int i) { return ((int[]) ((Tr) t).items)[i]; }
  public static Object tr_push_U(Object o, int v) { Tr t = (Tr) o; ints(t, t.live + 1)[t.live++] = v; return t; }
  public static Object tr_set_U(Object o, int i, int v) { Tr t = (Tr) o; ints(t, t.live)[i] = v; return t; }
  public static Object tr_fill_U(Object o, int i, int n, int v) {
    Tr t = (Tr) o; if (n <= 0) return t;
    Arrays.fill(ints(t, Math.max(t.live, i + n)), i, i + n, v); t.live = Math.max(t.live, i + n); return t;
  }

  public static Object tr_new_I8(int n) { return new Tr(new long[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_I8(int n) { if (n < 0) throw new Crash("an Array longer than 2^31 - 1"); return tr_new_I8(n); }
  public static long tr_get_I8(Object t, int i) { return ((long[]) ((Tr) t).items)[i]; }
  public static Object tr_push_I8(Object o, long v) { Tr t = (Tr) o; longs(t, t.live + 1)[t.live++] = v; return t; }
  public static Object tr_set_I8(Object o, int i, long v) { Tr t = (Tr) o; longs(t, t.live)[i] = v; return t; }
  public static Object tr_fill_I8(Object o, int i, int n, long v) {
    Tr t = (Tr) o; if (n <= 0) return t;
    Arrays.fill(longs(t, Math.max(t.live, i + n)), i, i + n, v); t.live = Math.max(t.live, i + n); return t;
  }

  public static Object tr_new_F4(int n) { return new Tr(new float[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_F4(int n) { if (n < 0) throw new Crash("an Array longer than 2^31 - 1"); return tr_new_F4(n); }
  public static float tr_get_F4(Object t, int i) { return ((float[]) ((Tr) t).items)[i]; }
  public static Object tr_push_F4(Object o, float v) { Tr t = (Tr) o; floats(t, t.live + 1)[t.live++] = v; return t; }
  public static Object tr_set_F4(Object o, int i, float v) { Tr t = (Tr) o; floats(t, t.live)[i] = v; return t; }
  public static Object tr_fill_F4(Object o, int i, int n, float v) {
    Tr t = (Tr) o; if (n <= 0) return t;
    Arrays.fill(floats(t, Math.max(t.live, i + n)), i, i + n, v); t.live = Math.max(t.live, i + n); return t;
  }

  public static Object tr_new_F8(int n) { return new Tr(new double[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_F8(int n) { if (n < 0) throw new Crash("an Array longer than 2^31 - 1"); return tr_new_F8(n); }
  public static double tr_get_F8(Object t, int i) { return ((double[]) ((Tr) t).items)[i]; }
  public static Object tr_push_F8(Object o, double v) { Tr t = (Tr) o; doubles(t, t.live + 1)[t.live++] = v; return t; }
  public static Object tr_set_F8(Object o, int i, double v) { Tr t = (Tr) o; doubles(t, t.live)[i] = v; return t; }
  public static Object tr_fill_F8(Object o, int i, int n, double v) {
    Tr t = (Tr) o; if (n <= 0) return t;
    Arrays.fill(doubles(t, Math.max(t.live, i + n)), i, i + n, v); t.live = Math.max(t.live, i + n); return t;
  }

  public static Object tr_new_P(int n) { return new Tr(new Object[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_P(int n) { if (n < 0) throw new Crash("an Array longer than 2^31 - 1"); return tr_new_P(n); }
  public static Object tr_get_P(Object t, int i) { return ((Object[]) ((Tr) t).items)[i]; }
  public static Object tr_push_P(Object o, Object v) { Tr t = (Tr) o; objects(t, t.live + 1)[t.live++] = v; return t; }
  public static Object tr_set_P(Object o, int i, Object v) { Tr t = (Tr) o; objects(t, t.live)[i] = v; return t; }
  public static Object tr_fill_P(Object o, int i, int n, Object v) {
    Tr t = (Tr) o; if (n <= 0) return t;
    Arrays.fill(objects(t, Math.max(t.live, i + n)), i, i + n, v); t.live = Math.max(t.live, i + n); return t;
  }

  /** The last argument is native's adapter, which a call here has no use for. */
  public static Object tr_generate_I4(Object o, int first, int n, Object f, Object adapter) {
    Tr t = (Tr) o; if (n <= 0) return t;
    int live = t.live; int[] a = ints(t, live + n); Fn g = (Fn) f;
    for (int k = 0; k < n; k++) a[live + k] = g.ap_I4_I4(first + k);
    t.live = live + n; return t;
  }

  // DICT: an owner for each loop that writes nodes in place (D582), 0 once they are spent.

  private static final AtomicLong owners = new AtomicLong();
  public static int dict_owner() { long n = owners.incrementAndGet(); return n <= Integer.MAX_VALUE ? (int) n : 0; }
}
