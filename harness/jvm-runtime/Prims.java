package geng;

import java.lang.reflect.Array;
import java.lang.reflect.Method;
import java.math.BigDecimal;
import java.math.BigInteger;
import java.math.RoundingMode;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

/**
 * The runtime's primitives against Java's own ways to the same answer (docs/m6-jvm.md JV14), since the
 * corpus reaches each of them at only some shapes.
 */
final class Prims {
  static final String[] SHAPES = {"I1", "I2", "I4", "U", "I8", "F4", "F8", "P"};

  static void check(String what, Object got, Object want) {
    if (!got.equals(want)) throw new AssertionError(what + ": " + got + ", not " + want);
  }
  static Object call(String name, Object... args) throws Exception {
    for (Method m : Rt.class.getMethods()) if (m.getName().equals(name)) return m.invoke(null, args);
    throw new AssertionError("no " + name);
  }
  static Object value(String shape, Random r) {
    switch (shape) {
      case "I1": return (int) (byte) r.nextInt();
      case "I2": return (int) (short) r.nextInt();
      case "I8": return r.nextLong();
      case "F4": return r.nextFloat();
      case "F8": return r.nextDouble();
      case "P": return "v" + r.nextInt();
      default: return r.nextInt();
    }
  }

  /** A closure that has none of the signatures as its own, so each goes by the boxed way. */
  static Fn fn(int arity, java.util.function.Function<Object[], Object> f) {
    return new Fn(arity) {
      @Override public Object applyBoxed(Object[] args) { return f.apply(args); }
      @Override protected Fn hold(Object[] held) { return fn(arity - held.length, more -> f.apply(Fn.join(held, more))); }
    };
  }

  static List<Object> read(String s, Object array) throws Exception {
    List<Object> all = new ArrayList<>();
    for (int i = 0; i < Rt.arr_length(array); i++) all.add(call("arr_get_" + s, array, i));
    return all;
  }

  static void builders(String s, Random r) throws Exception {
    List<Object> want = new ArrayList<>();
    Object t = r.nextInt(3) == 0 ? Rt.tr_new(0) : call((r.nextBoolean() ? "tr_new_" : "tr_new_or_crash_") + s, r.nextInt(9));
    List<Object> kept = new ArrayList<>();
    List<List<Object>> were = new ArrayList<>();
    for (int k = 0; k < 60; k++) {
      int n = want.size(), from = r.nextInt(n + 1), run = r.nextInt(n - from + 1);
      Object v = value(s, r);
      switch (r.nextInt(12)) {
        case 0: call("tr_fill_" + s, t, from, run + 3, v); for (int i = from; i < from + run + 3; i++) if (i < want.size()) want.set(i, v); else want.add(v); break;
        case 1: if (n > 0) { int i = r.nextInt(n); call("tr_set_" + s, t, i, v); want.set(i, v); } break;
        case 2: { int by = run == 0 ? 0 : r.nextInt(run + 1); Rt.tr_rotate(t, from, run, by); if (by > 0 && by < run) Collections.rotate(want.subList(from, from + run), -by); break; }
        case 3: { int to = r.nextInt(n - run + 1); Rt.tr_copy_within(t, to, from, run); List<Object> c = new ArrayList<>(want.subList(from, from + run)); for (int i = 0; i < run; i++) want.set(to + i, c.get(i)); break; }
        case 4: if (n < 500) { Rt.tr_append_slice(t, t, from, from + run); want.addAll(new ArrayList<>(want.subList(from, from + run))); } break;
        case 5: {
          int first = r.nextInt(100);
          List<Object> seen = new ArrayList<>();
          Object self = t;
          int was = n;
          call("tr_generate_" + s, t, first, 5, fn(1, a -> { if (Rt.tr_length(self) != was) throw new AssertionError("a run seen half made"); Object x = value(s, new Random((Integer) a[0])); seen.add(x); return x; }), null);
          for (int i = 0; i < 5; i++) check("generate", seen.get(i), value(s, new Random(first + i)));
          want.addAll(seen);
          break;
        }
        case 6: { Object a = Rt.tr_to_array(t); kept.add(a); were.add(new ArrayList<>(want)); break; }
        case 7: { Object a = Rt.tr_slice(t, from, from + run); kept.add(a); were.add(new ArrayList<>(want.subList(from, from + run))); break; }
        case 8: if (!kept.isEmpty() && n < 500) {
          int at = r.nextInt(kept.size());
          Object a = kept.get(at);
          List<Object> is = were.get(at);
          Rt.tr_set_array(t, from, a);
          for (int i = 0; i < is.size(); i++) if (from + i < want.size()) want.set(from + i, is.get(i)); else want.add(is.get(i));
          int len = is.size(), i = r.nextInt(len + 1);
          List<Object> more = new ArrayList<>(is);
          more.add(i, v);
          kept.add(call("arr_insert_" + s, a, i, v)); were.add(more);
          if (len > 0) {
            i = r.nextInt(len);
            more = new ArrayList<>(is); more.set(i, v);
            kept.add(call("arr_set_" + s, a, i, v)); were.add(more);
            more = new ArrayList<>(is); more.remove(i);
            kept.add(Rt.arr_remove(a, i)); were.add(more);
            int to = i + r.nextInt(len - i + 1);
            kept.add(Rt.arr_slice(a, i, to)); were.add(new ArrayList<>(is.subList(i, to)));
          }
        } break;
        default: call("tr_push_" + s, t, v); want.add(v);
      }
      check("length", Rt.tr_length(t), want.size());
    }
    for (int i = 0; i < want.size(); i++) check("tr_get_" + s, call("tr_get_" + s, t, i), want.get(i));
    for (int i = 0; i < kept.size(); i++) check("an array of " + s, read(s, kept.get(i)), were.get(i));
    Object v = value(s, r);
    for (String drop : new String[] {"tr_drop_", "bo_drop_"}) check(drop, call(drop + s, t, v), v);
  }

  static String text(Random r) {
    StringBuilder b = new StringBuilder();
    for (int n = r.nextInt(12); n > 0; n--) b.appendCodePoint(new int[] {'a', 'b', 0xE9, 0x20AC, 0x1F600, 0xFFFF}[r.nextInt(6)]);
    return b.toString();
  }
  static Object string(String s, Random r) {
    if (s.isEmpty() || r.nextBoolean()) return s;
    return Str.append(s.substring(0, s.offsetByCodePoints(0, 1)), s.substring(s.offsetByCodePoints(0, 1)));
  }
  static void strings(Random r) throws Exception {
    String x = text(r), y = text(r).substring(0, 0) + (r.nextBoolean() ? "a" : text(r));
    Object s = string(x, r), n = string(y, r);
    int from = r.nextInt(16) - 2, at = Math.max(0, Math.min(from, x.length()));
    check("str_find", Rt.str_find(s, n, from), x.indexOf(y, at));
    check("str_find_last", Rt.str_find_last(s, n, from), x.lastIndexOf(y, at));
    int[] points = x.codePoints().toArray();
    for (int i = 0, k = 0; k < points.length; k++) {
      check("str_char_at", Rt.str_char_at(s, i), points[k]);
      int next = Rt.str_next(s, i);
      check("str_prev", Rt.str_prev(s, next), i);
      check("str_offset_to_index", Rt.str_offset_to_index(s, next), k + 1);
      i = next;
    }
    check("str_cmp", Integer.signum(Rt.str_cmp(s, n)), Integer.signum(java.util.Arrays.compareUnsigned(x.getBytes(StandardCharsets.UTF_8), y.getBytes(StandardCharsets.UTF_8))));
    byte[] utf8 = x.getBytes(StandardCharsets.UTF_8);
    check("str_to_utf8", ByteBuffer.wrap((byte[]) Rt.str_to_utf8(s)), ByteBuffer.wrap(utf8));
    check("str_from_utf8", Rt.str_from_utf8(utf8), x);
    Object t = Rt.tr_new(0);
    for (int c : points) Rt.tr_push_utf8(t, c);
    check("tr_push_utf8", ByteBuffer.wrap((byte[]) Rt.bo_from_builder(t)), ByteBuffer.wrap(utf8));
    for (String shape : SHAPES) {
      Object zero = value(shape, new Random(9));
      List<Object> seen = new ArrayList<>(), want = new ArrayList<>();
      for (int c : points) want.add(c);
      Fn step = fn(2, a -> { seen.add(a[0]); return value(shape, new Random((Integer) a[0])); });
      Object got = call("str_foldl_" + shape, s, zero, step);
      check("str_foldl", seen, want);
      check("str_foldl_" + shape, got, points.length == 0 ? zero : value(shape, new Random(points[points.length - 1])));
      seen.clear();
      Collections.reverse(want);
      got = call("str_foldr_" + shape, s, zero, step);
      check("str_foldr", seen, want);
      check("str_foldr_" + shape, got, points.length == 0 ? zero : value(shape, new Random(points[0])));
    }
    // Bytes that are often nearly UTF-8.
    byte[] b = (x + y).getBytes(StandardCharsets.UTF_8);
    for (int k = r.nextInt(3); k > 0 && b.length > 0; k--) b[r.nextInt(b.length)] = (byte) new int[] {0x80, 0xBF, 0xC0, 0xC1, 0xE0, 0xED, 0xF0, 0xF4, 0xF5, 0xA0, 0x9F, 0x90, 0x8F}[r.nextInt(13)];
    boolean valid = true;
    try { StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(b)); } catch (CharacterCodingException e) { valid = false; }
    check("str_utf8_valid", Rt.str_utf8_valid(b), valid);
  }

  static void bytes(Random r) {
    byte[] all = new byte[r.nextInt(40)];
    for (int i = 0; i < all.length; i++) all[i] = (byte) (r.nextInt(3) == 0 ? r.nextInt() : 'a' + r.nextInt(3));
    int from = r.nextInt(all.length + 1), to = from + r.nextInt(all.length - from + 1);
    byte[] part = java.util.Arrays.copyOfRange(all, from, to);
    Object b = Rt.bytes_slice(all, from, to);
    check("bytes_length", Rt.bytes_length(b), part.length);
    check("bytes_eq", Rt.bytes_eq(b, part), true);
    if (part.length > 0) {
      byte[] other = part.clone();
      other[r.nextInt(other.length)] ^= 1;
      check("bytes_eq of two", Rt.bytes_eq(b, other), false);
      int i = r.nextInt(part.length);
      check("bytes_get_u8", Rt.bytes_get_u8(b, i), (int) part[i]);
    }
    int lo = r.nextInt(300) - 20, hi = r.nextInt(300) - 20, start = r.nextInt(50) - 5, stop = r.nextInt(50) - 5;
    int end = Math.min(stop, part.length), i = Math.max(0, start);
    if (i >= end) i = start;
    else while (i < end && (part[i] & 0xFF) >= lo && (part[i] & 0xFF) <= hi) i++;
    check("bytes_span_within", Rt.bytes_span_within(b, lo, hi, start, stop), i);
    Object t = Rt.bt_new(part.length + 2);
    Rt.bt_set_u8(t, 0, 200);
    Rt.bt_set_bytes(t, 1, b);
    check("bt_length", Rt.bt_length(t), part.length + 2);
    check("bt_set_u8", Rt.u8_to_i32(Rt.bytes_get_u8(Rt.bt_to_bytes(t), 0)), 200);
    check("bt_set_bytes", Rt.bytes_eq(Rt.bytes_slice(t, 1, part.length + 1), part), true);
    Object to8 = Rt.tr_push_I1(Rt.tr_new(0), 7), words = Rt.tr_new_I8(0);
    for (byte x : part) Rt.tr_push_I8(words, 0x1200L | x & 0xFF);
    Rt.bo_append_to(to8, b, 0, part.length);
    Rt.tr_append_narrowed(to8, words, -3, part.length + 9);
    Object owned = Rt.bo_from_builder(to8);
    check("bo_length", Rt.bo_length(owned), 1 + 2 * part.length);
    check("bo_append_to", Rt.bytes_eq(Rt.bytes_slice(owned, 1, 1 + part.length), part), true);
    check("tr_append_narrowed", Rt.bytes_eq(Rt.bytes_slice(owned, 1 + part.length, 1 + 2 * part.length), part), true);
    check("bo_take_first", Rt.bytes_eq(Rt.bo_to_bytes(Rt.bo_take_first(owned, 1)), new byte[] {7}), true);
    int span = 0;
    while (span < part.length && (part[span] & 0xF0) == 0x60) span++;
    check("tr_span_masked", Rt.tr_span_masked(words, 0xF0, 0x60, 0, part.length), span);
  }

  static void numbers(Random r) {
    long a = r.nextInt(4) == 0 ? -1L - r.nextInt(3) : r.nextLong() >> r.nextInt(64), b = r.nextInt(4) == 0 ? 0 : r.nextLong() >> r.nextInt(64);
    BigInteger ua = new BigInteger(Long.toUnsignedString(a)), ub = new BigInteger(Long.toUnsignedString(b));
    BigInteger sa = BigInteger.valueOf(a), sb = BigInteger.valueOf(b);
    check("i64_div", Rt.i64_div(a, b), b == 0 ? 0L : sa.divide(sb).longValue());
    check("i64_rem", Rt.i64_rem(a, b), b == 0 ? a : sa.remainder(sb).longValue());
    check("u64_div", Rt.u64_div(a, b), b == 0 ? 0L : ua.divide(ub).longValue());
    check("u64_rem", Rt.u64_rem(a, b), b == 0 ? a : ua.remainder(ub).longValue());
    check("u64_to_f64", Rt.u64_to_f64(a), ua.doubleValue());
    check("u32_to_i64", Rt.u32_to_i64((int) a), Integer.toUnsignedLong((int) a));
    check("i64_not", Rt.i64_not(a), -a - 1);
    check("u64_not", Rt.u64_not(a), -a - 1);
    check("i64_popcnt", Rt.i64_popcnt(a), (long) Long.toBinaryString(a).replace("0", "").length());
    check("i32_clz", Rt.i32_clz((int) a), (int) a == 0 ? 32 : 32 - Integer.toBinaryString((int) a).length());
    int n = r.nextInt(70);
    check("big_shr", Rt.big_shr(Rt.i64_to_big(a), n), new BigDecimal(sa).divide(new BigDecimal(BigInteger.ONE.shiftLeft(n))).setScale(0, RoundingMode.FLOOR).toBigInteger());
    check("big_to_i64", Rt.big_to_i64(Rt.big_mul(sa, sb)), a * b);
    double d = (r.nextInt(2000000) - 1000000) / 1024.0;
    BigDecimal e = new BigDecimal(d);
    check("f64_trunc", (long) Rt.f64_trunc(d), e.setScale(0, RoundingMode.DOWN).longValue());
    float f = (float) d;
    BigDecimal g = new BigDecimal(f);
    check("f32_floor", (long) Rt.f32_floor(f), g.setScale(0, RoundingMode.FLOOR).longValue());
    check("f32_ceil", (long) Rt.f32_ceil(f), g.setScale(0, RoundingMode.CEILING).longValue());
    check("f32_trunc", (long) Rt.f32_trunc(f), g.setScale(0, RoundingMode.DOWN).longValue());
    check("f32_abs", Rt.f32_abs(f), f < 0 ? -f : f);
    check("f64_abs", Rt.f64_abs(d), d < 0 ? -d : d);
    float q = Math.abs(f);
    check("f32_sqrt", Rt.f32_sqrt(q), new BigDecimal(q).sqrt(new java.math.MathContext(40)).floatValue());
    check("words", Rt.f64_from_words(Rt.f64_high_word(d), Rt.f64_low_word(d)), d);
    check("bits", Rt.f64_bits(Rt.f64_from_bits(a)), a);
    check("bits of 32", Rt.f32_bits(Rt.f32_from_bits((int) b)), (int) b);
  }

  static void edges() {
    check("-0.5 truncated", Rt.f64_bits(Rt.f64_trunc(-0.5)), Long.MIN_VALUE);
    check("-0.5 truncated, of 32", Rt.f32_bits(Rt.f32_trunc(-0.5f)), Integer.MIN_VALUE);
    check("NaN floored", Rt.f32_isnan(Rt.f32_floor(Float.NaN)), true);
    check("no scalar value", Rt.str_from_utf8(Rt.bo_from_builder(Rt.tr_push_utf8(Rt.tr_push_utf8(Rt.tr_new(0), 0xD800), -1))), "\uFFFD\uFFFD");
    check("i32", Rt.i32_div(Integer.MIN_VALUE, -1), Integer.MIN_VALUE);
    for (Runnable crash : new Runnable[] {() -> Rt.tr_new_or_crash(-1), () -> Rt.bt_new(-1), () -> Rt.tr_fill_I1(Rt.tr_push_I1(Rt.tr_new(0), 1), 1, Integer.MAX_VALUE, 0)}) {
      try { crash.run(); } catch (Crash e) { continue; }
      throw new AssertionError("no crash");
    }
    // The tables' code: every width, and both signs.
    check("table_I4", read4(Rt.table_I4(new Object[] {"\0\1\2", "\u0080\1", "\u00FF\u00FF\u00FF\u00FF\17"})), List.of(0, -1, 1, 64, Integer.MIN_VALUE));
    check("table_I1", Rt.arr_get_I1(Rt.table_I1(new Object[] {"\u00FF\1"}), 0), -128);
    check("table_I2", Rt.arr_get_I2(Rt.table_I2(new Object[] {"\u00FF\1"}), 0), -128);
  }
  static List<Integer> read4(Object a) {
    List<Integer> all = new ArrayList<>();
    for (int i = 0; i < Rt.arr_length(a); i++) all.add(Rt.arr_get_I4(a, i));
    return all;
  }

  public static void main(String[] args) throws Exception {
    Random r = new Random(1);
    edges();
    for (int k = 0; k < 20000; k++) { numbers(r); bytes(r); }
    for (int k = 0; k < 4000; k++) strings(r);
    for (int k = 0; k < 300; k++) for (String s : SHAPES) builders(s, r);
    System.out.println("ok");
  }
}
