public class Probe {
  record R(double d) {}
  static int evenDepth = 0;
  static boolean isEven(int n) { return n == 0 ? true : isOdd(n - 1); }
  static boolean isOdd(int n) { return n == 0 ? false : isEven(n - 1); }
  static long selfTail(long n, long acc) { return n == 0 ? acc : selfTail(n - 1, acc + 1); }
  static int depth = 0;
  static void recurse() { depth++; recurse(); }
  public static void main(String[] a) throws Exception {
    System.out.println("int MAX+1 = " + (Integer.MAX_VALUE + 1));
    System.out.println("int MIN/-1 = " + (Integer.MIN_VALUE / -1));
    System.out.println("long MAX+1 = " + (Long.MAX_VALUE + 1));
    try { int z = 0; System.out.println(1 / z); } catch (ArithmeticException e) { System.out.println("int 1/0 throws " + e.getMessage()); }
    System.out.println("1 << 32 = " + (1 << 32) + ", 1 << 33 = " + (1 << 33) + ", 1L << 64 = " + (1L << 64) + ", 1 >> -1 = " + (1 >> -1));
    System.out.println("divideUnsigned(-1,2) = " + Integer.toUnsignedString(Integer.divideUnsigned(-1, 2)) + ", toUnsignedString(-1L) = " + Long.toUnsignedString(-1L));
    System.out.println("1.0/0.0 = " + (1.0/0.0) + ", 0.0/0.0 = " + (0.0/0.0));
    System.out.println("(float)(0.1f*3) bits = " + Integer.toHexString(Float.floatToRawIntBits(0.1f * 3.0f)));
    System.out.println("record R(-0.0).equals(R(0.0)) = " + new R(-0.0).equals(new R(0.0)) + ", R(NaN).equals(R(NaN)) = " + new R(Double.NaN).equals(new R(Double.NaN)) + ", -0.0 == 0.0 = " + (-0.0 == 0.0));
    String astral = new String(Character.toChars(0x1F600)), bmp = "\uFFFF";
    System.out.println("\"\\u{1F600}\".compareTo(\"\\uFFFF\") = " + astral.compareTo(bmp) + " (codepoint order says > 0)");
    String lone = "\uD800x"; System.out.println("lone surrogate String length = " + lone.length());
    for (double d : new double[]{1e-7, 1e-6, 1e-3, 1e7, 1e21, 123.0, 0.1 + 0.2, 2e23}) System.out.print(Double.toString(d) + "  ");
    System.out.println();
    try { recurse(); } catch (StackOverflowError e) { System.out.println("StackOverflowError caught at depth " + depth); }
    try { selfTail(10_000_000L, 0); System.out.println("self tail ok"); } catch (StackOverflowError e) { System.out.println("self tail call 1e7: StackOverflowError"); }
    try { isEven(10_000_000); System.out.println("mutual ok"); } catch (StackOverflowError e) { System.out.println("mutual tail call 1e7: StackOverflowError"); }
    Thread t = new Thread(null, () -> { depth = 0; try { recurse(); } catch (StackOverflowError e) { System.out.println("1 GB-stack thread: caught at depth " + depth); } }, "big", 1L << 30);
    t.start(); t.join();
    Thread v = Thread.ofVirtual().start(() -> System.out.println("virtual thread ran")); v.join();
  }
}
