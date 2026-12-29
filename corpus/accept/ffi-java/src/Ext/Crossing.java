import geng.Crash;
import geng.Fn;
import java.util.Arrays;

/** The Java side of the case: the identity at every type that crosses, what Java sees, and wrong answers. */
public final class Crossing {
  private Crossing() {}

  public static int same(int it) { return it; }
  public static long same(long it) { return it; }
  public static double same(double it) { return it; }
  public static float same(float it) { return it; }
  public static boolean same(boolean it) { return it; }
  public static String same(String it) { return it; }
  public static byte[] same(byte[] it) { return it; }
  public static int[] same(int[] it) { return it; }
  public static short[] same(short[] it) { return it; }
  public static long[] same(long[] it) { return it; }
  public static double[] same(double[] it) { return it; }
  public static boolean[] same(boolean[] it) { return it; }
  public static String[][] same(String[][] it) { return it; }
  public static byte[][] same(byte[][] it) { return it; }
  public static Object[] same(Object[] it) { return it; }
  public static Object same(Object it) { return it; }

  public static String seen(boolean it) { return String.valueOf(it); }
  public static String seen(int it) { return String.valueOf(it); }
  public static String seen(String it) { return it.length() + " " + it.substring(298, 302); }
  public static String seen(boolean[] it) { return Arrays.toString(it); }
  public static String seen(String[] it) { return it.length + " " + it[0] + " " + it[1].length(); }
  public static String seen(byte[] it) { return it.length + " " + (char) it[0]; }

  /** A handle is any Java object, kept by Geng and given back (D199). */
  private static final class Labeled { final String label; Labeled(String label) { this.label = label; } }
  public static Object makeHandle(String label) { return new Labeled(label); }
  public static String handleLabel(Object handle) { return ((Labeled) handle).label; }

  public static String callWith(Fn f) { return f.call(true, 200, new String[] {"x", "y"}) + " " + f.call(false, 200, new String[0]); }
  public static String catching(Fn run) { try { return (String) run.call(""); } catch (Crash e) { return e.getMessage(); } }

  public static int wrongInt8(String x) { return 200; }
  public static int wrongUInt8(String x) { return -1; }
  public static int wrongUInt16(String x) { return 70000; }
  public static int wrongChar(String x) { return 0xD800; }
  public static String wrongString(String x) { return "a\ud800"; }
  public static String wrongNull(String x) { return null; }
  public static byte[] wrongBytes(String x) { return null; }
  public static String[] wrongStrings(String x) { return new String[] {"a", null}; }
  public static int[] wrongChars(String x) { return new int[] {97, 0xDC00}; }
  public static String wrongCall(Fn f) { return (String) f.call("7"); }
  public static String wrongCount(Fn f) { return (String) f.call(1, 2); }
}
