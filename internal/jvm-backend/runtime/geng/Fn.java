package geng;

/**
 * A Geng function as a value. A program's own subclass of this, geng/Call, adds one method for each
 * signature the program calls a closure at, and a closure's class overrides the one that is its own;
 * a call whose arity is not the closure's comes here instead, with its arguments boxed.
 */
public abstract class Fn {
  public final int arity;
  protected Fn(int arity) { this.arity = arity; }

  /** The function at exactly its arity. */
  public abstract Object applyBoxed(Object[] args);

  /** How a row calls a function it was handed: with Java's values, as many as it takes. */
  public final Object call(Object... args) { return applyBoxed(args); }

  /** This function holding its first arguments: a program's geng/Pap, which only the program can make. */
  protected abstract Fn hold(Object[] held);

  /** Eval/apply (docs/m3-native.md NA19): as many arguments as it takes, fewer, or more. */
  public static Object apply(Object f, Object[] args) {
    for (;;) {
      Fn fn = (Fn) f;
      if (args.length == fn.arity) return fn.applyBoxed(args);
      if (args.length < fn.arity) return fn.hold(args);
      f = fn.applyBoxed(java.util.Arrays.copyOf(args, fn.arity));
      args = java.util.Arrays.copyOfRange(args, fn.arity, args.length);
    }
  }

  public static Object[] join(Object[] held, Object[] args) {
    Object[] all = java.util.Arrays.copyOf(held, held.length + args.length);
    System.arraycopy(args, 0, all, held.length, args.length);
    return all;
  }

  // The signatures the runtime calls a closure at: a fold's over a string, and a run's. geng/Emit's runtimeCalls lists them too.

  public int ap_I4_I1(int a) { return (Integer) apply(this, new Object[] {a}); }
  public int ap_I4I1_I1(int a, int b) { return (Integer) apply(this, new Object[] {a, b}); }
  public int ap_I4_I2(int a) { return (Integer) apply(this, new Object[] {a}); }
  public int ap_I4I2_I2(int a, int b) { return (Integer) apply(this, new Object[] {a, b}); }
  public int ap_I4_I4(int a) { return (Integer) apply(this, new Object[] {a}); }
  public int ap_I4I4_I4(int a, int b) { return (Integer) apply(this, new Object[] {a, b}); }
  public int ap_I4_U(int a) { return (Integer) apply(this, new Object[] {a}); }
  public int ap_I4U_U(int a, int b) { return (Integer) apply(this, new Object[] {a, b}); }
  public long ap_I4_I8(int a) { return (Long) apply(this, new Object[] {a}); }
  public long ap_I4I8_I8(int a, long b) { return (Long) apply(this, new Object[] {a, b}); }
  public float ap_I4_F4(int a) { return (Float) apply(this, new Object[] {a}); }
  public float ap_I4F4_F4(int a, float b) { return (Float) apply(this, new Object[] {a, b}); }
  public double ap_I4_F8(int a) { return (Double) apply(this, new Object[] {a}); }
  public double ap_I4F8_F8(int a, double b) { return (Double) apply(this, new Object[] {a, b}); }
  public Object ap_I4_P(int a) { return apply(this, new Object[] {a}); }
  public Object ap_I4P_P(int a, Object b) { return apply(this, new Object[] {a, b}); }
}
