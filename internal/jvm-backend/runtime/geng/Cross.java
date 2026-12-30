package geng;

/**
 * What a package's `java` row is handed and what is taken from it (docs/m6-jvm.md JV20, Dnene258): Java's own
 * types where it has them, and each value that comes back held to the row's type, since nothing Geng does
 * with a wrong one would say where it came from (docs/ffi.md F3).
 *
 * A type is a code, which geng/Jvm/Extern writes: a letter for a scalar, a String (s), Bytes (y), {} (_),
 * a Handle (h), a value at a type variable (v) or Never (x); "[" and an element's; "~" and a Source's; and a
 * function's arguments in parentheses, then its result's. A library's has two more (JV28): g, a BigInt, and L, a
 * number and a semicolon, a type with a class of its own, which geng.Crossed knows by the number.
 *
 * Who gave a wrong value is said by whoever calls these: "extern M.f: the implementation", or "M.f: the caller".
 */
public final class Cross {
  private Cross() {}

  // Bool's tags, which core's declaration fixes.
  private static final int TRUE = 0, FALSE = 1;

  // GENG TO JAVA

  /** A Bool or an unsigned narrow integer as Java has it; the other scalars are as they are. */
  public static boolean outBool(int tag) { return tag == TRUE; }
  public static int outU8(int it) { return it & 0xFF; }
  public static int outU16(int it) { return it & 0xFFFF; }
  public static String outString(Object it) { return Str.of(it); }
  /** Bytes, or the elements of an array: one Geng reads too, so it is not to be written. */
  public static byte[] outBytes(Object it) { return (byte[]) Arr.of(it); }

  /** A boxed value of any type. */
  public static Object out(Object it, String code, String where) {
    switch (code.charAt(0)) {
      case 'b': return outU8((Integer) it);
      case 'q': return outU16((Integer) it);
      case 'z': return outBool((Integer) it);
      case 's': return outString(it);
      case 'y': return outBytes(it);
      case '[': return array(it, code.substring(1), where);
      case '(': return new Function((Fn) it, code, where);
      case 'L': return Crossed.wrap(number(code), it);
      case '~': return code.equals("~v") ? it : new Into((Task.Source) it, code.substring(1), where);
      default: return it;
    }
  }

  private static Object array(Object it, String element, String where) {
    int n = Arr.length(it);
    switch (element.charAt(0)) {
      case 'z': {
        boolean[] all = new boolean[n];
        for (int k = 0; k < n; k++) all[k] = outBool(Arr.getI4(it, k));
        return all;
      }
      case 's': case 'y': case '[': case 'g': case 'L': {
        Object[] all = (Object[]) java.lang.reflect.Array.newInstance(classOf(element), n);
        Object from = Arr.of(it);
        // An enum's are its tags, in an int[].
        for (int k = 0; k < n; k++) all[k] = out(from instanceof int[] ? (Object) ((int[]) from)[k] : ((Object[]) from)[k], element, where);
        return all;
      }
      default: return Arr.of(it);
    }
  }

  private static Class<?> classOf(String code) {
    switch (code.charAt(0)) {
      case 'a': case 'b': return byte.class;
      case 'p': case 'q': return short.class;
      case 'i': case 'n': case 'c': return int.class;
      case 'j': return long.class;
      case 'f': return float.class;
      case 'd': return double.class;
      case 'z': return boolean.class;
      case 's': return String.class;
      case 'y': return byte[].class;
      case 'g': return java.math.BigInteger.class;
      case 'L': return Crossed.type(number(code));
      case '[': return java.lang.reflect.Array.newInstance(classOf(code.substring(1)), 0).getClass();
      default: return Object.class;
    }
  }

  // JAVA TO GENG

  private static Crash wrong(Object it, String type, String where) {
    String shown = it == null ? "null" : it instanceof String ? "\"" + it + "\"" : it instanceof Number || it instanceof Boolean ? it + " (" + the(it) + ")" : the(it);
    return new Crash("Error: " + where + " gave " + shown + " where the type says " + type);
  }
  private static String the(Object it) {
    String name = it.getClass().getSimpleName();
    return ("AEIOU".indexOf(name.isEmpty() ? 'x' : name.charAt(0)) >= 0 ? "an " : "a ") + name;
  }
  private static int integer(Object it, String type, String where) {
    if (it instanceof Integer) return (Integer) it;
    throw wrong(it, type + ", which takes an Integer", where);
  }

  public static int inBool(boolean it) { return it ? TRUE : FALSE; }
  public static int inChar(int it, String where) {
    if (it < 0 || it > 0x10FFFF || it >= 0xD800 && it <= 0xDFFF) throw wrong(it, "Char, a code point that is not a surrogate", where);
    return it;
  }
  public static Object inString(Object it, String where) {
    if (!(it instanceof String)) throw wrong(it, "String", where);
    String s = (String) it;
    for (int k = 0; k < s.length(); k++) {
      char c = s.charAt(k);
      if (!Character.isSurrogate(c)) continue;
      if (Character.isLowSurrogate(c) || k + 1 == s.length() || !Character.isLowSurrogate(s.charAt(k + 1))) throw new Crash("Error: " + where + " gave a String with a lone surrogate, at " + k + ", and Geng's have none");
      k++;
    }
    return s;
  }

  /** A boxed value of any type, as Geng has it. */
  public static Object in(Object it, String code, String where) {
    switch (code.charAt(0)) {
      case 'a': return (int) (byte) integer(it, "Int8", where);
      case 'b': return (int) (byte) integer(it, "UInt8", where);
      case 'p': return (int) (short) integer(it, "Int16", where);
      case 'q': return (int) (short) integer(it, "UInt16", where);
      case 'i': return integer(it, "Int", where);
      case 'n': return integer(it, "UInt32", where);
      case 'c': return inChar(integer(it, "Char", where), where);
      case 'j': if (it instanceof Long) return it; throw wrong(it, "Int64 or UInt64, which takes a Long", where);
      case 'f': if (it instanceof Float) return it; throw wrong(it, "Float32, which takes a Float", where);
      case 'd': if (it instanceof Double) return it; throw wrong(it, "Float, which takes a Double", where);
      case 'z': if (it instanceof Boolean) return inBool((Boolean) it); throw wrong(it, "Bool", where);
      case 's': return inString(it, where);
      case 'y': if (it instanceof byte[]) return it; throw wrong(it, "Bytes, which takes a byte[]", where);
      case '[': return elements(it, code.substring(1), where);
      case '_': return Task.UNIT;
      case 'x': throw wrong(it, "Never, so the implementation may not fail", where);
      case 'g': if (it instanceof java.math.BigInteger) return it; throw wrong(it, "BigInt, which takes a BigInteger", where);
      case 'L': return own(it, number(code), where);
      default: return it;
    }
  }

  private static Object elements(Object it, String element, String where) {
    Class<?> of = classOf(element);
    if (it == null || !it.getClass().isArray() || (of == Object.class ? it.getClass() != Object[].class : it.getClass().getComponentType() != of)) throw wrong(it, "Array, which takes a " + of.getSimpleName() + "[]", where);
    switch (element.charAt(0)) {
      case 'c':
        for (int c : (int[]) it) inChar(c, where);
        return it;
      case 'z': {
        boolean[] from = (boolean[]) it;
        int[] all = new int[from.length];
        for (int k = 0; k < all.length; k++) all[k] = inBool(from[k]);
        return all;
      }
      case 's': case 'y': case '[': case 'g': {
        Object[] from = (Object[]) it, all = new Object[from.length];
        for (int k = 0; k < all.length; k++) all[k] = in(from[k], element, where);
        return all;
      }
      case 'L': {
        Object[] from = (Object[]) it, all = new Object[from.length];
        for (int k = 0; k < all.length; k++) all[k] = in(from[k], element, where);
        if (!Enum.class.isAssignableFrom(of)) return all;
        int[] tags = new int[all.length];
        for (int k = 0; k < all.length; k++) tags[k] = (Integer) all[k];
        return tags;
      }
      default: return it;
    }
  }

  /** A library's own type: an enum's tag, the value its class holds, or a function of Java's made one of Geng's. */
  private static Object own(Object it, int n, String where) {
    Class<?> type = Crossed.type(n);
    if (!type.isInstance(it)) throw wrong(it, type.getSimpleName(), where);
    return it instanceof Value ? ((Value) it).it : it instanceof Enum ? (Object) ((Enum<?>) it).ordinal() : Crossed.function(n, it);
  }
  private static int number(String code) { return Integer.parseInt(code.substring(1, code.length() - 1)); }

  /** An array a host has too, copied, since a host may write to its own. */
  public static Object copy(Object it) {
    if (it == null || !it.getClass().isArray()) return it;
    int n = java.lang.reflect.Array.getLength(it);
    Object all = java.lang.reflect.Array.newInstance(it.getClass().getComponentType(), n);
    System.arraycopy(it, 0, all, 0, n);
    if (all instanceof Object[]) for (Object[] a = (Object[]) all; n-- > 0;) a[n] = copy(a[n]);
    return all;
  }

  /** A row's task: its value and its error held to their types as they come. */
  public static Object task(Object it, String value, String error, String where) {
    if (!(it instanceof Task)) throw wrong(it, "Task, which takes a geng.Task", where);
    Task t = (Task) it;
    if (!error.equals("v") && !error.equals("h")) t = new Task.AndThen(false, e -> Task.fail(in(e, error, where)), t);
    if (!value.equals("v") && !value.equals("h")) t = new Task.AndThen(true, v -> Task.succeed(in(v, value, where)), t);
    return t;
  }

  /** A Geng function handed to a row, which calls it with Java's values and gets one back. */
  private static final class Function extends Fn {
    final Fn it; final String[] args; final String result, where;
    Function(Fn it, String code, String where) {
      super(split(code).length - 1);
      this.it = it;
      this.where = where;
      String[] all = split(code);
      args = java.util.Arrays.copyOf(all, all.length - 1);
      result = all[all.length - 1];
    }
    @Override public Object applyBoxed(Object[] given) {
      if (given.length != args.length) throw new Crash("Error: " + where + " called a function of " + args.length + " with " + given.length);
      Object[] all = new Object[args.length];
      for (int k = 0; k < all.length; k++) all[k] = in(given[k], args[k], where);
      return out(Fn.apply(it, all), result, where);
    }
    @Override protected Fn hold(Object[] held) { applyBoxed(held); throw new AssertionError(); }
  }
  /** A function's argument codes, then its result's. */
  private static String[] split(String code) {
    java.util.List<String> all = new java.util.ArrayList<>();
    int at = 1;
    while (at < code.length()) {
      if (code.charAt(at) == ')') { at++; continue; }
      int from = at;
      while (code.charAt(at) == '[' || code.charAt(at) == '~') at++;
      if (code.charAt(at) == 'L') at = code.indexOf(';', at);
      all.add(code.substring(from, ++at));
    }
    return all.toArray(new String[0]);
  }

  /** A Source handed to a row, which holds what is emitted to its type. */
  private static final class Into extends Task.Source {
    final Task.Source it; final String element, where;
    Into(Task.Source it, String element, String where) { super(it.shape); this.it = it; this.element = element; this.where = where; }
    @Override public boolean emit(Object value) { return it.emit(in(value, element, where)); }
    @Override public void close() { it.close(); }
  }
}
