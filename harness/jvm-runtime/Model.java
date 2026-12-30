package geng;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Random;

/**
 * Str and Arr against plain copies (docs/m6-jvm.md JV13). A value of either may share its storage with
 * others, so each step makes one from values made before it, and every value made must still be what it
 * was. Then the same from eight threads that start from one set of values.
 */
final class Model {
  record Text(Object it, String is) {}
  record Items(Object it, Object[] is) {}

  static void same(Text t) {
    if (Str.units(t.it) != t.is.length() || !Str.of(t.it).equals(t.is)) throw new AssertionError("a string of " + t.is.length());
  }
  /** What reads a string by its offsets, which part of another has to add its own start to. Before same, which would flatten it. */
  static void reads(Text t, Text u, Random r) {
    int n = t.is.length();
    String what = null;
    if (Rt.str_length(t.it) != t.is.codePointCount(0, n)) what = "length";
    if (Rt.str_eq(t.it, u.it) != t.is.equals(u.is) || !Rt.str_eq(t.it, new String(t.is))) what = "eq";
    if (Integer.signum(Rt.str_cmp(t.it, u.it)) != Integer.signum(t.is.compareTo(u.is))) what = "cmp";
    for (int k = 0; k < 4 && n > 0; k++) {
      int at = r.nextInt(n), end = Math.min(n, at + 1 + r.nextInt(3));
      if (Rt.str_char_at(t.it, at) != t.is.codePointAt(at)) what = "char_at";
      if (Rt.str_next(t.it, at) != at + 1 || Rt.str_prev(t.it, at + 1) != at) what = "next or prev";
      if (Rt.str_offset_to_index(t.it, at) != at) what = "offset_to_index";
      String needle = r.nextInt(3) == 0 ? "é" + r.nextInt(10) : t.is.substring(at, end);
      int from = r.nextInt(n + 3) - 1;
      if (Rt.str_find(t.it, needle, from) != t.is.indexOf(needle, from)) what = "find";
      if (Rt.str_find_last(t.it, needle, Math.max(0, from)) != t.is.lastIndexOf(needle, Math.max(0, from))) what = "find_last";
    }
    if (what != null) throw new AssertionError(what + " of a string of " + n);
  }
  static Object at(Object a, int i, int kind) {
    return kind == 0 ? (Object) Arr.getI4(a, i) : kind == 1 ? (Object) Arr.getF8(a, i) : Arr.getP(a, i);
  }
  static void same(Items a, int kind) {
    if (Arr.length(a.it) != a.is.length) throw new AssertionError("an array's length");
    for (int i = 0; i < a.is.length; i++) if (!at(a.it, i, kind).equals(a.is[i])) throw new AssertionError("element " + i + " of " + a.is.length);
  }
  static Object fresh(int kind, int n, Random r, Object[] is) {
    Object it = kind == 0 ? new int[n] : kind == 1 ? new double[n] : new Object[n];
    for (int i = 0; i < n; i++) {
      Object v = kind == 1 ? (Object) (double) r.nextInt() : (Object) r.nextInt();
      is[i] = v;
      java.lang.reflect.Array.set(it, i, v);
    }
    return Arr.made(it);
  }

  static void strings(List<Text> made, Random r, int steps) {
    for (int k = 0; k < steps; k++) {
      Text a = made.get(r.nextInt(made.size())), b = made.get(r.nextInt(made.size()));
      Text c;
      if (r.nextInt(4) == 0 && a.is.length() > 0) {
        int from = r.nextInt(a.is.length()), to = from + r.nextInt(a.is.length() - from + 1);
        c = new Text(Rt.str_slice(a.it, from, to), a.is.substring(from, to));
      } else if (a.is.length() + b.is.length() < 3000) c = new Text(Str.append(a.it, b.it), a.is + b.is);
      else { String s = "é" + r.nextInt(1000); c = new Text(s, s); }
      if (r.nextInt(3) == 0) reads(c, r.nextBoolean() ? b : made.get(r.nextInt(made.size())), r);
      if (r.nextInt(3) == 0) same(c);
      made.add(c);
    }
    for (Text t : made) same(t);
  }

  static void arrays(List<Items> made, int kind, Random r, int steps) {
    for (int k = 0; k < steps; k++) {
      // The latest often, since that is the one with room.
      Items a = made.get(r.nextInt(3) == 0 ? r.nextInt(made.size()) : made.size() - 1), b = made.get(r.nextInt(made.size()));
      Items c;
      int what = r.nextInt(8), n = a.is.length;
      if (what == 0 && n > 0) {
        int from = r.nextInt(n), to = from + r.nextInt(n - from + 1);
        c = new Items(Arr.slice(a.it, from, to), Arrays.copyOfRange(a.is, from, to));
      } else if (what == 1 && n + b.is.length < 2000) c = new Items(Arr.append(a.it, b.it), join(a.is, b.is));
      else if (what == 2 && n > 0) {
        // A transient of it, written and pushed to and made an array, twice over.
        Object[] is = Arrays.copyOf(a.is, n + 1);
        Object t = Rt.tr_from_array(a.it);
        int i = r.nextInt(n), v = r.nextInt();
        is[i] = kind == 1 ? (Object) (double) v : (Object) v;
        is[n] = is[i];
        if (kind == 0) { Rt.tr_set_I4(t, i, v); Rt.tr_push_I4(t, v); }
        else if (kind == 1) { Rt.tr_set_F8(t, i, v); Rt.tr_push_F8(t, v); }
        else { Rt.tr_set_P(t, i, v); Rt.tr_push_P(t, v); }
        c = new Items(Rt.tr_to_array(t), is);
        made.add(c);
        if (kind == 0) { Rt.tr_push_I4(t, 7); Rt.tr_to_array(t); }
      } else {
        Object[] is = new Object[r.nextInt(3) + 1];
        Object it = fresh(kind, is.length, r, is);
        if (n >= 2000) c = new Items(it, is);
        else if (r.nextBoolean()) c = new Items(Arr.append(a.it, it), join(a.is, is));
        else c = new Items(Arr.append(it, a.it), join(is, a.is));
      }
      made.add(c);
    }
    for (Items a : made) same(a, kind);
    for (Items a : made) if (!Arrays.equals(boxes(Arr.of(a.it)), a.is)) throw new AssertionError("an array for Java");
  }
  static Object[] join(Object[] a, Object[] b) { return Fn.join(a, b); }
  static Object[] boxes(Object a) {
    Object[] all = new Object[java.lang.reflect.Array.getLength(a)];
    for (int i = 0; i < all.length; i++) all[i] = java.lang.reflect.Array.get(a, i);
    return all;
  }

  public static void main(String[] args) throws Exception {
    long seed = args.length > 0 ? Long.parseLong(args[0]) : 1;
    Throwable[] wrong = {null};
    for (int round = 0; round < 20; round++) {
      Random r = new Random(seed * 1000 + round);
      List<Text> texts = new ArrayList<>(List.of(new Text("", ""), new Text("ab", "ab"), new Text("x".repeat(300), "x".repeat(300))));
      strings(texts, r, 1500);
      List<List<Items>> kinds = new ArrayList<>();
      for (int kind = 0; kind < 3; kind++) {
        Object[] is = new Object[6];
        List<Items> made = new ArrayList<>(List.of(new Items(fresh(kind, 6, r, is), is)));
        arrays(made, kind, r, 1500);
        kinds.add(made);
      }
      Thread[] threads = new Thread[8];
      for (int t = 0; t < threads.length; t++) {
        Random own = new Random(r.nextLong());
        threads[t] = new Thread(() -> {
          try {
            strings(new ArrayList<>(texts.subList(texts.size() - 40, texts.size())), own, 400);
            for (int kind = 0; kind < 3; kind++) arrays(new ArrayList<>(kinds.get(kind).subList(1460, 1500)), kind, own, 400);
          } catch (Throwable e) { synchronized (wrong) { wrong[0] = e; } }
        });
      }
      for (Thread t : threads) t.start();
      for (Thread t : threads) t.join();
      if (wrong[0] != null) { wrong[0].printStackTrace(); System.exit(1); }
    }
    System.out.println("ok");
  }
}
