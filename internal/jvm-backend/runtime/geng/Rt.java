package geng;

import java.lang.reflect.Array;
import java.math.BigInteger;
import java.nio.ByteBuffer;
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
  public static void start(String[] args, Runnable program) throws InterruptedException {
    given = args;
    int[] status = {0};
    Thread t = new Thread(null, () -> {
      try { program.run(); }
      catch (Ended e) { status[0] = e.status; }
      catch (Crash e) { Core.write(2, e.getMessage() + "\n"); status[0] = 1; }
      catch (StackOverflowError e) { Core.write(2, "stack exhausted: the program recursed deeper than its 1 GiB stack\n"); status[0] = 1; }
      catch (OutOfMemoryError e) { Core.write(2, "out of memory\n"); status[0] = 1; }
      // Anything else is this backend's fault, and its trace says where.
      catch (Throwable e) { e.printStackTrace(); status[0] = 1; }
    }, "geng", 1L << 30);
    t.start();
    t.join();
    // The program is over, whatever a host still holds open (D257).
    System.exit(status[0]);
  }
  private static String[] given = {};
  /** The arguments after the program's name, as Java read them. */
  public static String[] args() { return given; }
  private static int ending;
  /** What the program ends with once its main completes (os's setExitCode). A crash ends it with 1. */
  public static void setStatus(int status) { ending = status; }
  /** To be thrown, on the program's thread, to end it at once. */
  public static RuntimeException ended(int status) { return new Ended(status); }

  /** The root of a program: a main, which is run, or a value, which is printed. */
  public static void print(Object v) {
    if (!(v instanceof Task)) { Core.write(1, v + "\n"); return; }
    int status = Task.run((Task) v);
    if (status == 0) status = ending;
    if (status != 0) throw new Ended(status);
  }
  /** Ends the program with a status of its own. */
  static final class Ended extends RuntimeException {
    private static final long serialVersionUID = 1;
    final int status;
    Ended(int status) { super(null, null, false, false); this.status = status; }
  }
  public static void print(int v) { Core.write(1, v + "\n"); }
  public static void print(double v) { Core.write(1, v + "\n"); }

  public static Crash crash(String why) { return new Crash(why); }
  public static Crash todo(String where, Object message) { return new Crash("Error: " + where + "\n\n" + Str.of(message)); }

  // INTEGERS: total, as D27 has them. MIN / -1 wraps in Java already.

  public static int i32_div(int a, int b) { return b == 0 ? 0 : a / b; }
  public static int i32_rem(int a, int b) { return b == 0 ? a : a % b; }
  public static int u32_div(int a, int b) { return b == 0 ? 0 : Integer.divideUnsigned(a, b); }
  public static int u32_rem(int a, int b) { return b == 0 ? a : Integer.remainderUnsigned(a, b); }
  public static long i64_div(long a, long b) { return b == 0 ? 0 : a / b; }
  public static long i64_rem(long a, long b) { return b == 0 ? a : a % b; }
  public static long u64_div(long a, long b) { return b == 0 ? 0 : Long.divideUnsigned(a, b); }
  public static long u64_rem(long a, long b) { return b == 0 ? a : Long.remainderUnsigned(a, b); }

  public static int i32_clz(int a) { return Integer.numberOfLeadingZeros(a); }
  public static int i32_popcnt(int a) { return Integer.bitCount(a); }
  public static int u32_popcnt(int a) { return Integer.bitCount(a); }
  public static long i64_popcnt(long a) { return Long.bitCount(a); }
  public static long u64_popcnt(long a) { return Long.bitCount(a); }
  public static long i64_not(long a) { return ~a; }
  public static long u64_not(long a) { return ~a; }

  // CONVERSIONS. A value of eight or sixteen bits is held as Java's byte and short are, its sign
  // extended, whether or not its type has one, as native holds it.

  public static int u8_to_i32(int a) { return a & 0xFF; }
  public static int u16_to_i32(int a) { return a & 0xFFFF; }
  public static long u32_to_i64(int a) { return a & 0xFFFFFFFFL; }
  public static long u32_to_u64(int a) { return a & 0xFFFFFFFFL; }
  /** Halved with its last bit kept, so that doubling it rounds once. */
  public static double u64_to_f64(long a) { return a >= 0 ? (double) a : (double) (a >>> 1 | a & 1) * 2; }

  // FLOATS

  public static boolean f64_isnan(double a) { return Double.isNaN(a); }
  public static boolean f64_isinf(double a) { return Double.isInfinite(a); }
  public static double f64_abs(double a) { return Math.abs(a); }
  public static double f64_sqrt(double a) { return Math.sqrt(a); }
  public static double f64_floor(double a) { return Math.floor(a); }
  public static double f64_ceil(double a) { return Math.ceil(a); }
  public static double f64_trunc(double a) { return a < 0 ? Math.ceil(a) : Math.floor(a); }
  public static long f64_bits(double a) { return Double.doubleToRawLongBits(a); }
  public static double f64_from_bits(long a) { return Double.longBitsToDouble(a); }
  public static int f64_high_word(double a) { return (int) (Double.doubleToRawLongBits(a) >>> 32); }
  public static int f64_low_word(double a) { return (int) Double.doubleToRawLongBits(a); }
  public static double f64_from_words(int high, int low) { return Double.longBitsToDouble((long) high << 32 | low & 0xFFFFFFFFL); }
  public static double f64_from_decimal(Object s) { return Double.parseDouble(Str.of(s)); }
  public static boolean f32_isnan(float a) { return Float.isNaN(a); }
  public static boolean f32_isinf(float a) { return Float.isInfinite(a); }
  public static float f32_abs(float a) { return Math.abs(a); }
  /** One rounding, since a double holds more than twice a float's precision. */
  public static float f32_sqrt(float a) { return (float) Math.sqrt(a); }
  public static float f32_floor(float a) { return (float) Math.floor(a); }
  public static float f32_ceil(float a) { return (float) Math.ceil(a); }
  public static float f32_trunc(float a) { return (float) f64_trunc(a); }
  public static int f32_bits(float a) { return Float.floatToRawIntBits(a); }
  public static float f32_from_bits(int a) { return Float.intBitsToFloat(a); }

  // BIGINT (Dgmk30): Java's, whose quotient truncates, whose shift floors and whose bits are two's
  // complement of any width, as Core has them.

  private static final java.util.concurrent.ConcurrentHashMap<String, BigInteger> bigs = new java.util.concurrent.ConcurrentHashMap<>();
  /** A literal, read once. */
  public static Object big(String digits) {
    BigInteger it = bigs.get(digits);
    if (it == null) bigs.put(digits, it = new BigInteger(digits));
    return it;
  }
  public static Object big_add(Object a, Object b) { return ((BigInteger) a).add((BigInteger) b); }
  public static Object big_sub(Object a, Object b) { return ((BigInteger) a).subtract((BigInteger) b); }
  public static Object big_mul(Object a, Object b) { return ((BigInteger) a).multiply((BigInteger) b); }
  public static Object big_neg(Object a) { return ((BigInteger) a).negate(); }
  public static Object big_quot(Object a, Object b) { return ((BigInteger) a).divide((BigInteger) b); }
  public static Object big_rem(Object a, Object b) { return ((BigInteger) a).remainder((BigInteger) b); }
  public static boolean big_eq(Object a, Object b) { return a.equals(b); }
  public static boolean big_lt(Object a, Object b) { return ((BigInteger) a).compareTo((BigInteger) b) < 0; }
  public static Object big_and(Object a, Object b) { return ((BigInteger) a).and((BigInteger) b); }
  public static Object big_or(Object a, Object b) { return ((BigInteger) a).or((BigInteger) b); }
  public static Object big_xor(Object a, Object b) { return ((BigInteger) a).xor((BigInteger) b); }
  public static Object big_shl(Object a, int n) { return ((BigInteger) a).shiftLeft(n); }
  public static Object big_shr(Object a, int n) { return ((BigInteger) a).shiftRight(n); }
  public static Object i32_to_big(int a) { return BigInteger.valueOf(a); }
  public static Object i64_to_big(long a) { return BigInteger.valueOf(a); }
  public static long big_to_i64(Object a) { return ((BigInteger) a).longValue(); }

  // STRINGS: UTF-16, an offset a code unit, as on JavaScript (D8). What a string is, is Str's to say.

  public static Object str_append(Object a, Object b) { return Str.append(a, b); }
  public static Object str_append_u(Object a, Object b) { return Str.append(a, b); }
  public static Object str_append_uu(Object a, Object b) { return Str.append(a, b); }
  /** Where native gives a loop's string a buffer of its own; a rope needs none. */
  public static Object str_fresh(Object a) { return a; }
  public static boolean str_eq(Object a, Object b) { return a == b || Str.units(a) == Str.units(b) && Str.whole(a).regionMatches(Str.from(a), Str.whole(b), Str.from(b), Str.units(a)); }
  /** Codepoint order: a surrogate is above every other unit. */
  public static int str_cmp(Object a, Object b) {
    String x = Str.whole(a), y = Str.whole(b);
    int p = Str.from(a), q = Str.from(b), n = Math.min(Str.units(a), Str.units(b));
    for (int i = 0; i < n; i++) {
      char c = x.charAt(p + i), d = y.charAt(q + i);
      if (c != d) return order(c) < order(d) ? -1 : 1;
    }
    return Integer.compare(Str.units(a), Str.units(b));
  }
  private static int order(char c) { return c < 0xD800 ? c : c < 0xE000 ? c + 0x10000 : c; }
  public static int str_length(Object s) { int from = Str.from(s); return Str.whole(s).codePointCount(from, from + Str.units(s)); }
  public static int str_end(Object s) { return Str.units(s); }
  public static int str_char_at(Object s, int at) { return Str.whole(s).codePointAt(Str.from(s) + at); }
  public static int str_next(Object s, int at) { return at + (Character.isHighSurrogate(Str.whole(s).charAt(Str.from(s) + at)) ? 2 : 1); }
  public static Object str_slice(Object s, int from, int to) { return Str.slice(s, from, to); }
  public static int str_find(Object s, Object needle, int from) {
    // What ends where its whole does is searched there, as each rest of a string split by its first match is.
    int at = Str.from(s), n = Str.units(s);
    if (at > 0 && at + n == Str.whole(s).length()) return Math.max(-1, Str.whole(s).indexOf(Str.of(needle), at + Math.max(0, Math.min(from, n))) - at);
    String x = Str.of(s);
    return x.indexOf(Str.of(needle), Math.max(0, Math.min(from, x.length())));
  }
  public static int str_prev(Object s, int at) { return at - (Character.isLowSurrogate(Str.whole(s).charAt(Str.from(s) + at - 1)) ? 2 : 1); }
  /** The last match that starts at or before from, which may end past it. */
  public static int str_find_last(Object s, Object needle, int from) {
    String x = Str.of(s);
    return x.lastIndexOf(Str.of(needle), Math.max(0, Math.min(from, x.length())));
  }
  public static int str_offset_to_index(Object s, int at) { return Str.whole(s).codePointCount(Str.from(s), Str.from(s) + at); }
  public static Object str_from_codepoints(Object cs) { int[] a = (int[]) Arr.of(cs); return new String(a, 0, a.length); }
  public static Object str_join(Object sep, Object items) {
    StringBuilder b = new StringBuilder();
    String between = Str.of(sep);
    Object[] a = (Object[]) Arr.of(items);
    for (int i = 0; i < a.length; i++) { if (i > 0) b.append(between); b.append(Str.of(a[i])); }
    return b.toString();
  }
  public static Object str_to_utf8(Object s) { return Str.of(s).getBytes(StandardCharsets.UTF_8); }
  public static Object str_from_utf8(Object b) { return new String((byte[]) Arr.block(b), Arr.from(b), Arr.length(b), StandardCharsets.UTF_8); }
  /** Strictly: no surrogate, no form longer than it need be, nothing past U+10FFFF. */
  public static boolean str_utf8_valid(Object it) {
    byte[] b = (byte[]) Arr.block(it);
    int i = Arr.from(it), end = i + Arr.length(it);
    while (i < end) {
      int c = b[i++];
      if (c >= 0) continue;
      c &= 0xFF;
      int more = c < 0xC2 ? 0 : c < 0xE0 ? 1 : c < 0xF0 ? 2 : c < 0xF5 ? 3 : 0;
      if (more == 0 || end - i < more) return false;
      int d = b[i] & 0xFF;
      if (d < (c == 0xE0 ? 0xA0 : c == 0xF0 ? 0x90 : 0x80) || d > (c == 0xED ? 0x9F : c == 0xF4 ? 0x8F : 0xBF)) return false;
      for (int k = 1; k < more; k++) if ((b[i + k] & 0xC0) != 0x80) return false;
      i += more;
    }
    return true;
  }

  public static int str_foldl_I1(Object s, int acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = 0; i < x.length();) { int c = x.codePointAt(i); acc = g.ap_I4I1_I1(c, acc); i += Character.charCount(c); }
    return acc;
  }
  public static int str_foldr_I1(Object s, int acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = x.length(); i > 0;) { int c = x.codePointBefore(i); acc = g.ap_I4I1_I1(c, acc); i -= Character.charCount(c); }
    return acc;
  }

  public static int str_foldl_I2(Object s, int acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = 0; i < x.length();) { int c = x.codePointAt(i); acc = g.ap_I4I2_I2(c, acc); i += Character.charCount(c); }
    return acc;
  }
  public static int str_foldr_I2(Object s, int acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = x.length(); i > 0;) { int c = x.codePointBefore(i); acc = g.ap_I4I2_I2(c, acc); i -= Character.charCount(c); }
    return acc;
  }

  public static int str_foldl_I4(Object s, int acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = 0; i < x.length();) { int c = x.codePointAt(i); acc = g.ap_I4I4_I4(c, acc); i += Character.charCount(c); }
    return acc;
  }
  public static int str_foldr_I4(Object s, int acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = x.length(); i > 0;) { int c = x.codePointBefore(i); acc = g.ap_I4I4_I4(c, acc); i -= Character.charCount(c); }
    return acc;
  }

  public static int str_foldl_U(Object s, int acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = 0; i < x.length();) { int c = x.codePointAt(i); acc = g.ap_I4U_U(c, acc); i += Character.charCount(c); }
    return acc;
  }
  public static int str_foldr_U(Object s, int acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = x.length(); i > 0;) { int c = x.codePointBefore(i); acc = g.ap_I4U_U(c, acc); i -= Character.charCount(c); }
    return acc;
  }

  public static long str_foldl_I8(Object s, long acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = 0; i < x.length();) { int c = x.codePointAt(i); acc = g.ap_I4I8_I8(c, acc); i += Character.charCount(c); }
    return acc;
  }
  public static long str_foldr_I8(Object s, long acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = x.length(); i > 0;) { int c = x.codePointBefore(i); acc = g.ap_I4I8_I8(c, acc); i -= Character.charCount(c); }
    return acc;
  }

  public static float str_foldl_F4(Object s, float acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = 0; i < x.length();) { int c = x.codePointAt(i); acc = g.ap_I4F4_F4(c, acc); i += Character.charCount(c); }
    return acc;
  }
  public static float str_foldr_F4(Object s, float acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = x.length(); i > 0;) { int c = x.codePointBefore(i); acc = g.ap_I4F4_F4(c, acc); i -= Character.charCount(c); }
    return acc;
  }

  public static double str_foldl_F8(Object s, double acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = 0; i < x.length();) { int c = x.codePointAt(i); acc = g.ap_I4F8_F8(c, acc); i += Character.charCount(c); }
    return acc;
  }
  public static double str_foldr_F8(Object s, double acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = x.length(); i > 0;) { int c = x.codePointBefore(i); acc = g.ap_I4F8_F8(c, acc); i -= Character.charCount(c); }
    return acc;
  }

  public static Object str_foldl_P(Object s, Object acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = 0; i < x.length();) { int c = x.codePointAt(i); acc = g.ap_I4P_P(c, acc); i += Character.charCount(c); }
    return acc;
  }
  public static Object str_foldr_P(Object s, Object acc, Object f) {
    String x = Str.of(s); Fn g = (Fn) f;
    for (int i = x.length(); i > 0;) { int c = x.codePointBefore(i); acc = g.ap_I4P_P(c, acc); i -= Character.charCount(c); }
    return acc;
  }

  // BYTES: what an Array UInt8 is, a Java array or a view of one. One being written is its byte[].

  public static int bytes_length(Object b) { return Arr.length(b); }
  public static int bytes_get_u8(Object b, int i) { return Arr.getI1(b, i); }
  public static Object bytes_slice(Object b, int from, int to) { return Arr.slice(b, from, to); }
  public static Object bytes_from_array(Object a) { return Arr.length(a) == 0 ? new byte[0] : a; }
  public static boolean bytes_eq(Object a, Object b) {
    int n = Arr.length(a);
    return a == b || n == Arr.length(b) && ByteBuffer.wrap((byte[]) Arr.block(a), Arr.from(a), n).equals(ByteBuffer.wrap((byte[]) Arr.block(b), Arr.from(b), n));
  }
  /** The first index from from, below stop and the length, whose byte is outside lo to hi; from when there is none to look at. */
  public static int bytes_span_within(Object it, int lo, int hi, int from, int stop) {
    int end = Math.min(stop, Arr.length(it)), i = Math.max(0, from), at = Arr.from(it);
    if (i >= end) return from;
    byte[] b = (byte[]) Arr.block(it);
    while (i < end) { int c = b[at + i] & 0xFF; if (c < lo || c > hi) break; i++; }
    return i;
  }
  public static Object bt_new(int n) { if (n < 0) throw new Crash("Error: Bytes: the result is longer than 2^31 - 1 bytes"); return new byte[n]; }
  public static int bt_length(Object t) { return ((byte[]) t).length; }
  public static Object bt_set_u8(Object t, int i, int v) { ((byte[]) t)[i] = (byte) v; return t; }
  public static Object bt_set_bytes(Object t, int i, Object b) { System.arraycopy(Arr.block(b), Arr.from(b), t, i, Arr.length(b)); return t; }
  public static Object bt_to_bytes(Object t) { return t; }

  // BYTES.OWNED (D1031): bytes nothing else holds. There is nothing here to give back, so they are Bytes.

  public static Object bo_from_builder(Object t) { return bytes_from_array(tr_to_array(t)); }
  public static int bo_length(Object o) { return Arr.length(o); }
  public static int bo_get_u8(Object o, int i) { return Arr.getI1(o, i); }
  public static Object bo_take_first(Object o, int n) { return Arr.slice(o, 0, n); }
  public static Object bo_to_bytes(Object o) { return o; }
  public static Object bo_append_to(Object t, Object o, int from, int to) {
    if (to <= from) return t;
    int at = ((Tr) t).live;
    System.arraycopy(Arr.block(o), Arr.from(o) + from, run((Tr) t, at, to - from, NONE_I1), at, to - from);
    return t;
  }

  // ARRAYS. What an array is, is Arr's to say; a Java array here has only the elements it was made for.

  /** A Java array the emitted code made, as a value. */
  public static Object arr_made(Object items) { return Arr.made(items); }
  /** A long literal of integers (geng/Emit's table): a zigzag in base 128 each, low digits first. */
  private static int[] numbers(Object[] parts) {
    int n = 0, at = 0;
    for (Object part : parts) for (int i = 0; i < ((String) part).length(); i++) if (((String) part).charAt(i) < 128) n++;
    int[] all = new int[n];
    for (Object part : parts) {
      String s = (String) part;
      for (int i = 0; i < s.length();) {
        int z = 0, shift = 0, c;
        do { c = s.charAt(i++); z |= (c & 127) << shift; shift += 7; } while (c >= 128);
        all[at++] = z >>> 1 ^ -(z & 1);
      }
    }
    return all;
  }
  public static Object table_I4(Object[] parts) { return Arr.made(numbers(parts)); }
  public static Object table_I2(Object[] parts) {
    int[] all = numbers(parts); short[] it = new short[all.length];
    for (int i = 0; i < it.length; i++) it[i] = (short) all[i];
    return Arr.made(it);
  }
  public static Object table_I1(Object[] parts) {
    int[] all = numbers(parts); byte[] it = new byte[all.length];
    for (int i = 0; i < it.length; i++) it[i] = (byte) all[i];
    return Arr.made(it);
  }
  public static int arr_length(Object a) { return Arr.length(a); }
  public static Object arr_slice(Object a, int from, int to) { return Arr.slice(a, from, to); }
  public static Object arr_append(Object a, Object b) { return Arr.append(a, b); }
  public static Object arr_append_u(Object a, Object b) { return Arr.append(a, b); }
  public static Object arr_append_uu(Object a, Object b) { return Arr.append(a, b); }
  /** Where native gives a loop's array a buffer of its own. */
  public static Object arr_fresh(Object a) { return a; }
  public static Object arr_remove(Object a, int i) {
    Object block = Arr.block(a);
    int at = Arr.from(a), n = Arr.length(a) - 1;
    Object it = Arr.like(block, n);
    System.arraycopy(block, at, it, 0, i);
    System.arraycopy(block, at + i + 1, it, i, n - i);
    return Arr.made(it);
  }

  public static int arr_get_I1(Object a, int i) { return Arr.getI1(a, i); }
  public static Object arr_set_I1(Object a, int i, int v) { byte[] it = (byte[]) Arr.copy(a); it[i] = (byte) v; return Arr.made(it); }
  public static Object arr_insert_I1(Object a, int i, int v) {
    int n = Arr.length(a);
    byte[] it = new byte[n + 1];
    if (n > 0) {
      System.arraycopy(Arr.block(a), Arr.from(a), it, 0, i);
      System.arraycopy(Arr.block(a), Arr.from(a) + i, it, i + 1, n - i);
    }
    it[i] = (byte) v;
    return Arr.made(it);
  }

  public static int arr_get_I2(Object a, int i) { return Arr.getI2(a, i); }
  public static Object arr_set_I2(Object a, int i, int v) { short[] it = (short[]) Arr.copy(a); it[i] = (short) v; return Arr.made(it); }
  public static Object arr_insert_I2(Object a, int i, int v) {
    int n = Arr.length(a);
    short[] it = new short[n + 1];
    if (n > 0) {
      System.arraycopy(Arr.block(a), Arr.from(a), it, 0, i);
      System.arraycopy(Arr.block(a), Arr.from(a) + i, it, i + 1, n - i);
    }
    it[i] = (short) v;
    return Arr.made(it);
  }

  public static int arr_get_I4(Object a, int i) { return Arr.getI4(a, i); }
  public static Object arr_set_I4(Object a, int i, int v) { int[] it = (int[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_insert_I4(Object a, int i, int v) {
    int n = Arr.length(a);
    int[] it = new int[n + 1];
    if (n > 0) {
      System.arraycopy(Arr.block(a), Arr.from(a), it, 0, i);
      System.arraycopy(Arr.block(a), Arr.from(a) + i, it, i + 1, n - i);
    }
    it[i] = v;
    return Arr.made(it);
  }

  public static int arr_get_U(Object a, int i) { return Arr.getI4(a, i); }
  public static Object arr_set_U(Object a, int i, int v) { int[] it = (int[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_insert_U(Object a, int i, int v) {
    int n = Arr.length(a);
    int[] it = new int[n + 1];
    if (n > 0) {
      System.arraycopy(Arr.block(a), Arr.from(a), it, 0, i);
      System.arraycopy(Arr.block(a), Arr.from(a) + i, it, i + 1, n - i);
    }
    it[i] = v;
    return Arr.made(it);
  }

  public static long arr_get_I8(Object a, int i) { return Arr.getI8(a, i); }
  public static Object arr_set_I8(Object a, int i, long v) { long[] it = (long[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_insert_I8(Object a, int i, long v) {
    int n = Arr.length(a);
    long[] it = new long[n + 1];
    if (n > 0) {
      System.arraycopy(Arr.block(a), Arr.from(a), it, 0, i);
      System.arraycopy(Arr.block(a), Arr.from(a) + i, it, i + 1, n - i);
    }
    it[i] = v;
    return Arr.made(it);
  }

  public static float arr_get_F4(Object a, int i) { return Arr.getF4(a, i); }
  public static Object arr_set_F4(Object a, int i, float v) { float[] it = (float[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_insert_F4(Object a, int i, float v) {
    int n = Arr.length(a);
    float[] it = new float[n + 1];
    if (n > 0) {
      System.arraycopy(Arr.block(a), Arr.from(a), it, 0, i);
      System.arraycopy(Arr.block(a), Arr.from(a) + i, it, i + 1, n - i);
    }
    it[i] = v;
    return Arr.made(it);
  }

  public static double arr_get_F8(Object a, int i) { return Arr.getF8(a, i); }
  public static Object arr_set_F8(Object a, int i, double v) { double[] it = (double[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_insert_F8(Object a, int i, double v) {
    int n = Arr.length(a);
    double[] it = new double[n + 1];
    if (n > 0) {
      System.arraycopy(Arr.block(a), Arr.from(a), it, 0, i);
      System.arraycopy(Arr.block(a), Arr.from(a) + i, it, i + 1, n - i);
    }
    it[i] = v;
    return Arr.made(it);
  }

  public static Object arr_get_P(Object a, int i) { return Arr.getP(a, i); }
  public static Object arr_set_P(Object a, int i, Object v) { Object[] it = (Object[]) Arr.copy(a); it[i] = v; return Arr.made(it); }
  public static Object arr_insert_P(Object a, int i, Object v) {
    int n = Arr.length(a);
    Object[] it = new Object[n + 1];
    if (n > 0) {
      System.arraycopy(Arr.block(a), Arr.from(a), it, 0, i);
      System.arraycopy(Arr.block(a), Arr.from(a) + i, it, i + 1, n - i);
    }
    it[i] = v;
    return Arr.made(it);
  }

  /**
   * C7's transient: a buffer, how much of it is live, and whether an Array has it now. The buffer may be
   * of another element than what is written, or none, where nothing is live yet: an empty Array's element
   * is not always known.
   */
  static final class Tr {
    Object items; int live; boolean frozen;
    Tr(Object items, int live, boolean frozen) { this.items = items; this.live = live; this.frozen = frozen; }
  }
  private static final String TOO_LONG = "Error: Array: the result is longer than 2^31 - 1 elements";
  private static final String FULL = "Array.Builder: a builder of more than 2147483647 elements";
  static int room(int have, int reach) { return reach <= have ? have : (int) Math.min(Integer.MAX_VALUE - 8, Math.max(8L, Math.max((long) have * 2, reach))); }
  /** The buffer to write count elements at a place in, of the element one is of. */
  private static Object run(Tr t, int at, int count, Object of) {
    if (at + count < 0) throw new Crash(FULL);
    int reach = Math.max(t.live, at + count);
    Object a = t.items;
    if (t.frozen || a == null || a.getClass() != of.getClass() || reach > Array.getLength(a)) {
      Object more = Arr.like(of, room(a == null ? 0 : Array.getLength(a), reach));
      if (t.live > 0) System.arraycopy(a, 0, more, 0, t.live);
      t.items = a = more;
      t.frozen = false;
    }
    t.live = reach;
    return a;
  }
  public static Object tr_new(int n) { return new Tr(null, 0, false); }
  public static Object tr_new_or_crash(int n) { if (n < 0) throw new Crash(TOO_LONG); return tr_new(n); }
  public static int tr_length(Object t) { return ((Tr) t).live; }
  /** A transient of an array writes to a copy of it, made at the first write. */
  public static Object tr_from_array(Object a) { Object x = Arr.of(a); return new Tr(x, Array.getLength(x), true); }
  public static Object tr_to_array(Object o) {
    Tr t = (Tr) o;
    if (t.items == null) return Arr.made(new Object[0]);
    if (t.live == Array.getLength(t.items)) { t.frozen = true; return Arr.made(t.items); }
    return Arr.made(Arr.part(t.items, 0, t.live));
  }
  public static Object tr_slice(Object o, int from, int to) { Tr t = (Tr) o; return t.items == null ? tr_to_array(o) : Arr.made(Arr.part(t.items, from, Math.max(0, to - from))); }
  public static Object tr_set_array(Object o, int i, Object a) {
    int n = Arr.length(a);
    if (n > 0) System.arraycopy(Arr.block(a), Arr.from(a), run((Tr) o, i, n, Arr.block(a)), i, n);
    return o;
  }
  public static Object tr_copy_within(Object o, int to, int from, int n) {
    if (n <= 0 || to == from) return o;
    Tr t = (Tr) o;
    Object a = run(t, to, n, t.items);
    System.arraycopy(a, from, a, to, n);
    return o;
  }
  /** The n from from turned by by places toward the start, the smaller side held aside. */
  public static Object tr_rotate(Object o, int from, int n, int by) {
    if (by <= 0 || by >= n) return o;
    Tr t = (Tr) o;
    Object a = run(t, from, n, t.items);
    int back = n - by;
    if (by <= back) {
      Object held = Arr.part(a, from, by);
      System.arraycopy(a, from + by, a, from, back);
      System.arraycopy(held, 0, a, from + back, by);
    } else {
      Object held = Arr.part(a, from + by, back);
      System.arraycopy(a, from, a, from + back, by);
      System.arraycopy(held, 0, a, from, back);
    }
    return o;
  }
  /** The source's buffer is read once this one's is writable, since they may be one builder. */
  public static Object tr_append_slice(Object o, Object source, int from, int to) {
    if (to <= from) return o;
    Tr t = (Tr) o, s = (Tr) source;
    int at = t.live;
    Object a = run(t, at, to - from, s.items);
    System.arraycopy(s.items, from, a, at, to - from);
    return o;
  }
  /** A code point's UTF-8, or U+FFFD's where it is no scalar value. */
  public static Object tr_push_utf8(Object o, int c) {
    if (c >= 0 && c < 0x80) return tr_push_I1(o, c);
    if (c < 0 || c > 0x10FFFF || c >= 0xD800 && c <= 0xDFFF) c = 0xFFFD;
    int n = c < 0x800 ? 2 : c < 0x10000 ? 3 : 4, at = ((Tr) o).live;
    byte[] a = (byte[]) run((Tr) o, at, n, NONE_I1);
    for (int k = n - 1; k > 0; k--) { a[at + k] = (byte) (0x80 | c & 0x3F); c >>= 6; }
    a[at] = (byte) (0xF00 >> n | c);
    return o;
  }
  public static int tr_span_masked(Object o, long mask, long want, int from, int stop) {
    Tr t = (Tr) o;
    int end = Math.min(stop, t.live), i = Math.max(0, from);
    if (i >= end) return from;
    long[] a = (long[]) t.items;
    while (i < end && (a[i] & mask) == want) i++;
    return i;
  }
  public static Object tr_append_narrowed(Object o, Object source, int from, int stop) {
    Tr s = (Tr) source;
    int end = Math.min(stop, s.live), start = Math.max(0, from), n = end - start, at = ((Tr) o).live;
    if (n <= 0) return o;
    byte[] a = (byte[]) run((Tr) o, at, n, NONE_I1);
    long[] w = (long[]) s.items;
    for (int k = 0; k < n; k++) a[at + k] = (byte) w[start + k];
    return o;
  }

  private static final byte[] NONE_I1 = {};
  public static Object tr_new_I1(int n) { return new Tr(new byte[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_I1(int n) { if (n < 0) throw new Crash(TOO_LONG); return tr_new_I1(n); }
  public static int tr_get_I1(Object t, int i) { return ((byte[]) ((Tr) t).items)[i]; }
  public static Object tr_push_I1(Object o, int v) {
    Tr t = (Tr) o;
    int at = t.live;
    if (!t.frozen && t.items instanceof byte[] && at < ((byte[]) t.items).length) { ((byte[]) t.items)[at] = (byte) v; t.live = at + 1; }
    else ((byte[]) run(t, at, 1, NONE_I1))[at] = (byte) v;
    return t;
  }
  public static Object tr_set_I1(Object o, int i, int v) {
    Tr t = (Tr) o;
    ((byte[]) (t.frozen ? run(t, 0, 0, NONE_I1) : t.items))[i] = (byte) v;
    return t;
  }
  public static Object tr_fill_I1(Object o, int i, int n, int v) {
    if (n > 0) Arrays.fill((byte[]) run((Tr) o, i, n, NONE_I1), i, i + n, (byte) v);
    return o;
  }
  public static Object tr_generate_I1(Object o, int first, int n, Object f, Object adapter) {
    if (n <= 0) return o;
    Tr t = (Tr) o;
    int live = t.live;
    byte[] a = (byte[]) run(t, live, n, NONE_I1);
    // The length moves once all are written, so f sees none of the run.
    t.live = live;
    Fn g = (Fn) f;
    for (int k = 0; k < n; k++) a[live + k] = (byte) g.ap_I4_I1(first + k);
    t.live = live + n;
    return t;
  }
  /** The builder's last read, which gives its buffer back natively. */
  public static int tr_drop_I1(Object t, int v) { return v; }
  public static int bo_drop_I1(Object o, int v) { return v; }
  public static int debug_log_I1(Object line, int v) { log(line); return v; }

  private static final short[] NONE_I2 = {};
  public static Object tr_new_I2(int n) { return new Tr(new short[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_I2(int n) { if (n < 0) throw new Crash(TOO_LONG); return tr_new_I2(n); }
  public static int tr_get_I2(Object t, int i) { return ((short[]) ((Tr) t).items)[i]; }
  public static Object tr_push_I2(Object o, int v) {
    Tr t = (Tr) o;
    int at = t.live;
    if (!t.frozen && t.items instanceof short[] && at < ((short[]) t.items).length) { ((short[]) t.items)[at] = (short) v; t.live = at + 1; }
    else ((short[]) run(t, at, 1, NONE_I2))[at] = (short) v;
    return t;
  }
  public static Object tr_set_I2(Object o, int i, int v) {
    Tr t = (Tr) o;
    ((short[]) (t.frozen ? run(t, 0, 0, NONE_I2) : t.items))[i] = (short) v;
    return t;
  }
  public static Object tr_fill_I2(Object o, int i, int n, int v) {
    if (n > 0) Arrays.fill((short[]) run((Tr) o, i, n, NONE_I2), i, i + n, (short) v);
    return o;
  }
  public static Object tr_generate_I2(Object o, int first, int n, Object f, Object adapter) {
    if (n <= 0) return o;
    Tr t = (Tr) o;
    int live = t.live;
    short[] a = (short[]) run(t, live, n, NONE_I2);
    // The length moves once all are written, so f sees none of the run.
    t.live = live;
    Fn g = (Fn) f;
    for (int k = 0; k < n; k++) a[live + k] = (short) g.ap_I4_I2(first + k);
    t.live = live + n;
    return t;
  }
  /** The builder's last read, which gives its buffer back natively. */
  public static int tr_drop_I2(Object t, int v) { return v; }
  public static int bo_drop_I2(Object o, int v) { return v; }
  public static int debug_log_I2(Object line, int v) { log(line); return v; }

  private static final int[] NONE_I4 = {};
  public static Object tr_new_I4(int n) { return new Tr(new int[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_I4(int n) { if (n < 0) throw new Crash(TOO_LONG); return tr_new_I4(n); }
  public static int tr_get_I4(Object t, int i) { return ((int[]) ((Tr) t).items)[i]; }
  public static Object tr_push_I4(Object o, int v) {
    Tr t = (Tr) o;
    int at = t.live;
    if (!t.frozen && t.items instanceof int[] && at < ((int[]) t.items).length) { ((int[]) t.items)[at] = v; t.live = at + 1; }
    else ((int[]) run(t, at, 1, NONE_I4))[at] = v;
    return t;
  }
  public static Object tr_set_I4(Object o, int i, int v) {
    Tr t = (Tr) o;
    ((int[]) (t.frozen ? run(t, 0, 0, NONE_I4) : t.items))[i] = v;
    return t;
  }
  public static Object tr_fill_I4(Object o, int i, int n, int v) {
    if (n > 0) Arrays.fill((int[]) run((Tr) o, i, n, NONE_I4), i, i + n, v);
    return o;
  }
  public static Object tr_generate_I4(Object o, int first, int n, Object f, Object adapter) {
    if (n <= 0) return o;
    Tr t = (Tr) o;
    int live = t.live;
    int[] a = (int[]) run(t, live, n, NONE_I4);
    // The length moves once all are written, so f sees none of the run.
    t.live = live;
    Fn g = (Fn) f;
    for (int k = 0; k < n; k++) a[live + k] = g.ap_I4_I4(first + k);
    t.live = live + n;
    return t;
  }
  /** The builder's last read, which gives its buffer back natively. */
  public static int tr_drop_I4(Object t, int v) { return v; }
  public static int bo_drop_I4(Object o, int v) { return v; }
  public static int debug_log_I4(Object line, int v) { log(line); return v; }

  private static final int[] NONE_U = {};
  public static Object tr_new_U(int n) { return new Tr(new int[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_U(int n) { if (n < 0) throw new Crash(TOO_LONG); return tr_new_U(n); }
  public static int tr_get_U(Object t, int i) { return ((int[]) ((Tr) t).items)[i]; }
  public static Object tr_push_U(Object o, int v) {
    Tr t = (Tr) o;
    int at = t.live;
    if (!t.frozen && t.items instanceof int[] && at < ((int[]) t.items).length) { ((int[]) t.items)[at] = v; t.live = at + 1; }
    else ((int[]) run(t, at, 1, NONE_U))[at] = v;
    return t;
  }
  public static Object tr_set_U(Object o, int i, int v) {
    Tr t = (Tr) o;
    ((int[]) (t.frozen ? run(t, 0, 0, NONE_U) : t.items))[i] = v;
    return t;
  }
  public static Object tr_fill_U(Object o, int i, int n, int v) {
    if (n > 0) Arrays.fill((int[]) run((Tr) o, i, n, NONE_U), i, i + n, v);
    return o;
  }
  public static Object tr_generate_U(Object o, int first, int n, Object f, Object adapter) {
    if (n <= 0) return o;
    Tr t = (Tr) o;
    int live = t.live;
    int[] a = (int[]) run(t, live, n, NONE_U);
    // The length moves once all are written, so f sees none of the run.
    t.live = live;
    Fn g = (Fn) f;
    for (int k = 0; k < n; k++) a[live + k] = g.ap_I4_U(first + k);
    t.live = live + n;
    return t;
  }
  /** The builder's last read, which gives its buffer back natively. */
  public static int tr_drop_U(Object t, int v) { return v; }
  public static int bo_drop_U(Object o, int v) { return v; }
  public static int debug_log_U(Object line, int v) { log(line); return v; }

  private static final long[] NONE_I8 = {};
  public static Object tr_new_I8(int n) { return new Tr(new long[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_I8(int n) { if (n < 0) throw new Crash(TOO_LONG); return tr_new_I8(n); }
  public static long tr_get_I8(Object t, int i) { return ((long[]) ((Tr) t).items)[i]; }
  public static Object tr_push_I8(Object o, long v) {
    Tr t = (Tr) o;
    int at = t.live;
    if (!t.frozen && t.items instanceof long[] && at < ((long[]) t.items).length) { ((long[]) t.items)[at] = v; t.live = at + 1; }
    else ((long[]) run(t, at, 1, NONE_I8))[at] = v;
    return t;
  }
  public static Object tr_set_I8(Object o, int i, long v) {
    Tr t = (Tr) o;
    ((long[]) (t.frozen ? run(t, 0, 0, NONE_I8) : t.items))[i] = v;
    return t;
  }
  public static Object tr_fill_I8(Object o, int i, int n, long v) {
    if (n > 0) Arrays.fill((long[]) run((Tr) o, i, n, NONE_I8), i, i + n, v);
    return o;
  }
  public static Object tr_generate_I8(Object o, int first, int n, Object f, Object adapter) {
    if (n <= 0) return o;
    Tr t = (Tr) o;
    int live = t.live;
    long[] a = (long[]) run(t, live, n, NONE_I8);
    // The length moves once all are written, so f sees none of the run.
    t.live = live;
    Fn g = (Fn) f;
    for (int k = 0; k < n; k++) a[live + k] = g.ap_I4_I8(first + k);
    t.live = live + n;
    return t;
  }
  /** The builder's last read, which gives its buffer back natively. */
  public static long tr_drop_I8(Object t, long v) { return v; }
  public static long bo_drop_I8(Object o, long v) { return v; }
  public static long debug_log_I8(Object line, long v) { log(line); return v; }

  private static final float[] NONE_F4 = {};
  public static Object tr_new_F4(int n) { return new Tr(new float[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_F4(int n) { if (n < 0) throw new Crash(TOO_LONG); return tr_new_F4(n); }
  public static float tr_get_F4(Object t, int i) { return ((float[]) ((Tr) t).items)[i]; }
  public static Object tr_push_F4(Object o, float v) {
    Tr t = (Tr) o;
    int at = t.live;
    if (!t.frozen && t.items instanceof float[] && at < ((float[]) t.items).length) { ((float[]) t.items)[at] = v; t.live = at + 1; }
    else ((float[]) run(t, at, 1, NONE_F4))[at] = v;
    return t;
  }
  public static Object tr_set_F4(Object o, int i, float v) {
    Tr t = (Tr) o;
    ((float[]) (t.frozen ? run(t, 0, 0, NONE_F4) : t.items))[i] = v;
    return t;
  }
  public static Object tr_fill_F4(Object o, int i, int n, float v) {
    if (n > 0) Arrays.fill((float[]) run((Tr) o, i, n, NONE_F4), i, i + n, v);
    return o;
  }
  public static Object tr_generate_F4(Object o, int first, int n, Object f, Object adapter) {
    if (n <= 0) return o;
    Tr t = (Tr) o;
    int live = t.live;
    float[] a = (float[]) run(t, live, n, NONE_F4);
    // The length moves once all are written, so f sees none of the run.
    t.live = live;
    Fn g = (Fn) f;
    for (int k = 0; k < n; k++) a[live + k] = g.ap_I4_F4(first + k);
    t.live = live + n;
    return t;
  }
  /** The builder's last read, which gives its buffer back natively. */
  public static float tr_drop_F4(Object t, float v) { return v; }
  public static float bo_drop_F4(Object o, float v) { return v; }
  public static float debug_log_F4(Object line, float v) { log(line); return v; }

  private static final double[] NONE_F8 = {};
  public static Object tr_new_F8(int n) { return new Tr(new double[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_F8(int n) { if (n < 0) throw new Crash(TOO_LONG); return tr_new_F8(n); }
  public static double tr_get_F8(Object t, int i) { return ((double[]) ((Tr) t).items)[i]; }
  public static Object tr_push_F8(Object o, double v) {
    Tr t = (Tr) o;
    int at = t.live;
    if (!t.frozen && t.items instanceof double[] && at < ((double[]) t.items).length) { ((double[]) t.items)[at] = v; t.live = at + 1; }
    else ((double[]) run(t, at, 1, NONE_F8))[at] = v;
    return t;
  }
  public static Object tr_set_F8(Object o, int i, double v) {
    Tr t = (Tr) o;
    ((double[]) (t.frozen ? run(t, 0, 0, NONE_F8) : t.items))[i] = v;
    return t;
  }
  public static Object tr_fill_F8(Object o, int i, int n, double v) {
    if (n > 0) Arrays.fill((double[]) run((Tr) o, i, n, NONE_F8), i, i + n, v);
    return o;
  }
  public static Object tr_generate_F8(Object o, int first, int n, Object f, Object adapter) {
    if (n <= 0) return o;
    Tr t = (Tr) o;
    int live = t.live;
    double[] a = (double[]) run(t, live, n, NONE_F8);
    // The length moves once all are written, so f sees none of the run.
    t.live = live;
    Fn g = (Fn) f;
    for (int k = 0; k < n; k++) a[live + k] = g.ap_I4_F8(first + k);
    t.live = live + n;
    return t;
  }
  /** The builder's last read, which gives its buffer back natively. */
  public static double tr_drop_F8(Object t, double v) { return v; }
  public static double bo_drop_F8(Object o, double v) { return v; }
  public static double debug_log_F8(Object line, double v) { log(line); return v; }

  private static final Object[] NONE_P = {};
  public static Object tr_new_P(int n) { return new Tr(new Object[Math.max(0, n)], 0, false); }
  public static Object tr_new_or_crash_P(int n) { if (n < 0) throw new Crash(TOO_LONG); return tr_new_P(n); }
  public static Object tr_get_P(Object t, int i) { return ((Object[]) ((Tr) t).items)[i]; }
  public static Object tr_push_P(Object o, Object v) {
    Tr t = (Tr) o;
    int at = t.live;
    if (!t.frozen && t.items instanceof Object[] && at < ((Object[]) t.items).length) { ((Object[]) t.items)[at] = v; t.live = at + 1; }
    else ((Object[]) run(t, at, 1, NONE_P))[at] = v;
    return t;
  }
  public static Object tr_set_P(Object o, int i, Object v) {
    Tr t = (Tr) o;
    ((Object[]) (t.frozen ? run(t, 0, 0, NONE_P) : t.items))[i] = v;
    return t;
  }
  public static Object tr_fill_P(Object o, int i, int n, Object v) {
    if (n > 0) Arrays.fill((Object[]) run((Tr) o, i, n, NONE_P), i, i + n, v);
    return o;
  }
  public static Object tr_generate_P(Object o, int first, int n, Object f, Object adapter) {
    if (n <= 0) return o;
    Tr t = (Tr) o;
    int live = t.live;
    Object[] a = (Object[]) run(t, live, n, NONE_P);
    // The length moves once all are written, so f sees none of the run.
    t.live = live;
    Fn g = (Fn) f;
    for (int k = 0; k < n; k++) a[live + k] = g.ap_I4_P(first + k);
    t.live = live + n;
    return t;
  }
  /** The builder's last read, which gives its buffer back natively. */
  public static Object tr_drop_P(Object t, Object v) { return v; }
  public static Object bo_drop_P(Object o, Object v) { return v; }
  public static Object debug_log_P(Object line, Object v) { log(line); return v; }

  private static void log(Object line) { Core.write(2, Str.of(line) + "\n"); }

  // TASKS: geng/Task's, whose functions are called boxed and want no adapter.

  public static Object task_and_then(Object f, Object t, Object adapter) { return Task.andThen(f, t); }
  public static Object task_on_error(Object f, Object t, Object adapter) { return Task.onError(f, t); }
  public static Object task_map(Object f, Object t, Object adapter) { return Task.map(f, t); }
  public static Object task_map2(Object f, Object a, Object b, Object adapter) { return Task.map2(f, a, b); }
  public static Object task_bracket(Object acquire, Object release, Object use, Object a, Object b) { return Task.bracket(acquire, release, use); }
  public static Object task_race(Object first, Object rest) { return Task.race(first, rest); }
  public static Object task_spawn(Object t) { return Task.spawning(t); }
  public static Object task_kill(Object process) { return Task.killing(process); }
  public static Object task_context() { return new Task.Context(); }
  public static Object task_with_context(Object context, Object t) { return new Task.With(context, (Task) t); }
  public static Object source_next(Object source) { return Task.sourceNext(source); }
  public static Object source_close(Object source) { return Task.sourceClose(source); }

  public static Object task_succeed_I1(int v) { return Task.succeed(v); }
  public static Object task_fail_I1(int e) { return Task.fail(e); }
  public static Object task_concurrent_I1(Object tasks) { return Task.concurrent(tasks, "I1"); }
  public static Object task_parallel_I1(Object tasks) { return Task.concurrent(tasks, "I1"); }
  public static Object source_new_I1() { return Task.sourceNew("I1"); }
  public static Object source_emit_I1(Object source, int v) { return Task.sourceEmit(source, v); }
  public static Object source_deliver_I1(Object source, int v) { return Task.sourceDeliver(source, v); }

  public static Object task_succeed_I2(int v) { return Task.succeed(v); }
  public static Object task_fail_I2(int e) { return Task.fail(e); }
  public static Object task_concurrent_I2(Object tasks) { return Task.concurrent(tasks, "I2"); }
  public static Object task_parallel_I2(Object tasks) { return Task.concurrent(tasks, "I2"); }
  public static Object source_new_I2() { return Task.sourceNew("I2"); }
  public static Object source_emit_I2(Object source, int v) { return Task.sourceEmit(source, v); }
  public static Object source_deliver_I2(Object source, int v) { return Task.sourceDeliver(source, v); }

  public static Object task_succeed_I4(int v) { return Task.succeed(v); }
  public static Object task_fail_I4(int e) { return Task.fail(e); }
  public static Object task_concurrent_I4(Object tasks) { return Task.concurrent(tasks, "I4"); }
  public static Object task_parallel_I4(Object tasks) { return Task.concurrent(tasks, "I4"); }
  public static Object source_new_I4() { return Task.sourceNew("I4"); }
  public static Object source_emit_I4(Object source, int v) { return Task.sourceEmit(source, v); }
  public static Object source_deliver_I4(Object source, int v) { return Task.sourceDeliver(source, v); }

  public static Object task_succeed_U(int v) { return Task.succeed(v); }
  public static Object task_fail_U(int e) { return Task.fail(e); }
  public static Object task_concurrent_U(Object tasks) { return Task.concurrent(tasks, "U"); }
  public static Object task_parallel_U(Object tasks) { return Task.concurrent(tasks, "U"); }
  public static Object source_new_U() { return Task.sourceNew("U"); }
  public static Object source_emit_U(Object source, int v) { return Task.sourceEmit(source, v); }
  public static Object source_deliver_U(Object source, int v) { return Task.sourceDeliver(source, v); }

  public static Object task_succeed_I8(long v) { return Task.succeed(v); }
  public static Object task_fail_I8(long e) { return Task.fail(e); }
  public static Object task_concurrent_I8(Object tasks) { return Task.concurrent(tasks, "I8"); }
  public static Object task_parallel_I8(Object tasks) { return Task.concurrent(tasks, "I8"); }
  public static Object source_new_I8() { return Task.sourceNew("I8"); }
  public static Object source_emit_I8(Object source, long v) { return Task.sourceEmit(source, v); }
  public static Object source_deliver_I8(Object source, long v) { return Task.sourceDeliver(source, v); }

  public static Object task_succeed_F4(float v) { return Task.succeed(v); }
  public static Object task_fail_F4(float e) { return Task.fail(e); }
  public static Object task_concurrent_F4(Object tasks) { return Task.concurrent(tasks, "F4"); }
  public static Object task_parallel_F4(Object tasks) { return Task.concurrent(tasks, "F4"); }
  public static Object source_new_F4() { return Task.sourceNew("F4"); }
  public static Object source_emit_F4(Object source, float v) { return Task.sourceEmit(source, v); }
  public static Object source_deliver_F4(Object source, float v) { return Task.sourceDeliver(source, v); }

  public static Object task_succeed_F8(double v) { return Task.succeed(v); }
  public static Object task_fail_F8(double e) { return Task.fail(e); }
  public static Object task_concurrent_F8(Object tasks) { return Task.concurrent(tasks, "F8"); }
  public static Object task_parallel_F8(Object tasks) { return Task.concurrent(tasks, "F8"); }
  public static Object source_new_F8() { return Task.sourceNew("F8"); }
  public static Object source_emit_F8(Object source, double v) { return Task.sourceEmit(source, v); }
  public static Object source_deliver_F8(Object source, double v) { return Task.sourceDeliver(source, v); }

  public static Object task_succeed_P(Object v) { return Task.succeed(v); }
  public static Object task_fail_P(Object e) { return Task.fail(e); }
  public static Object task_concurrent_P(Object tasks) { return Task.concurrent(tasks, "P"); }
  public static Object task_parallel_P(Object tasks) { return Task.concurrent(tasks, "P"); }
  public static Object source_new_P() { return Task.sourceNew("P"); }
  public static Object source_emit_P(Object source, Object v) { return Task.sourceEmit(source, v); }
  public static Object source_deliver_P(Object source, Object v) { return Task.sourceDeliver(source, v); }

  // DICT: an owner for each loop that writes nodes in place (D582), 0 once they are spent.

  private static final AtomicLong owners = new AtomicLong();
  public static int dict_owner() { long n = owners.incrementAndGet(); return n <= Integer.MAX_VALUE ? (int) n : 0; }
}
