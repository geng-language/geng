package geng;

import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.TimeZone;

/**
 * core's own `java` rows (docs/m6-jvm.md JV20). They are the runtime's, so they take and answer its own
 * values: a String may be a rope, and an Array a view. A function handed to one is called boxed. One that
 * is a task answers the task.
 */
public final class Core {
  private Core() {}

  // HANDLES (D516). A Handle that holds a Geng value is the value, boxed as its shape is, so Outbound.out is
  // nothing to do, and Inbound.check opens one at the shape its type asks for. An Int8, an Int16, an Int and
  // a {} are all Java's Integer, so one taken for another is not seen here, as it is natively. The rows
  // outboundOut, inboundCheck and migrateCheck are never called, since the backend writes these in their place.

  private static String held(Object handle) {
    return handle == null ? "nothing" : handle instanceof Integer ? "an Int, a UInt32, a Char or an enum" : handle instanceof Long ? "an Int64 or a UInt64"
      : handle instanceof Float ? "a Float32" : handle instanceof Double ? "a Float" : "a value in the heap";
  }
  private static Object opened(Object place, Object handle, boolean ok, String asked) {
    if (ok) return handle;
    throw new Crash("Error: the Handle at " + Str.of(place) + " holds " + held(handle) + " where its type asks for " + asked);
  }
  public static Object handle_open_I1(Object place, Object handle) { return opened(place, handle, handle instanceof Integer, "an Int8 or a UInt8"); }
  public static Object handle_open_I2(Object place, Object handle) { return opened(place, handle, handle instanceof Integer, "an Int16 or a UInt16"); }
  public static Object handle_open_I4(Object place, Object handle) { return opened(place, handle, handle instanceof Integer, "an Int, a UInt32, a Char or an enum"); }
  public static Object handle_open_U(Object place, Object handle) { return opened(place, handle, handle instanceof Integer, "{}"); }
  public static Object handle_open_I8(Object place, Object handle) { return opened(place, handle, handle instanceof Long, "an Int64 or a UInt64"); }
  public static Object handle_open_F4(Object place, Object handle) { return opened(place, handle, handle instanceof Float, "a Float32"); }
  public static Object handle_open_F8(Object place, Object handle) { return opened(place, handle, handle instanceof Double, "a Float"); }
  public static Object handle_open_P(Object place, Object handle) { return opened(place, handle, handle != null && !(handle instanceof Number), "a value in the heap"); }

  // CONSOLE: unbuffered, so what was written is out when the task completes. It cannot fail (D532).

  private static final FileOutputStream OUT = new FileOutputStream(FileDescriptor.out), ERR = new FileOutputStream(FileDescriptor.err);
  static void write(int to, String text) {
    try { (to == 1 ? OUT : ERR).write(text.getBytes(StandardCharsets.UTF_8)); } catch (IOException e) { /* dropped, as native drops it */ }
  }
  private static Task writing(int to, Object text) { return Task.binding(wait -> { write(to, Str.of(text)); wait.succeed(Task.UNIT); return null; }); }
  public static Object consoleWrite(Object text) { return writing(1, text); }
  public static Object consoleWriteErr(Object text) { return writing(2, text); }

  // PROCESS

  /** A delay that is not a positive number is none, and an infinite one never ends. */
  public static Object processSleep(double ms) {
    return Task.binding(wait -> {
      if (ms == Double.POSITIVE_INFINITY) return null;
      Task.Timer t = Task.after(ms > 0 ? ms : 0, () -> wait.succeed(Task.UNIT));
      return () -> { t.cancel(); return null; };
    });
  }
  /** The process's CPU time in microseconds. The JDK's alone: Android has no java.lang.management. */
  public static Object processWork(Object build) {
    return asking(() -> Task.call(build, ((com.sun.management.OperatingSystemMXBean) java.lang.management.ManagementFactory.getOperatingSystemMXBean()).getProcessCpuTime() / 1000));
  }

  // RANDOM, BYTES

  public static Object randomEntropy(Object build) {
    return asking(() -> { SecureRandom r = new SecureRandom(); return Task.call(build, r.nextInt(), r.nextInt()); });
  }
  public static Object hostEndianness(Object little, Object big) {
    return asking(() -> java.nio.ByteOrder.nativeOrder() == java.nio.ByteOrder.LITTLE_ENDIAN ? little : big);
  }

  // TIME

  private interface Ask { Object now(); }
  /** What is asked when the task runs, and answered at once. */
  private static Task asking(Ask ask) { return Task.binding(wait -> { wait.succeed(ask.now()); return null; }); }

  public static Object timeNow(Object build) { return asking(() -> Task.call(build, System.currentTimeMillis())); }
  public static Object timeMonotonic(Object build) { return asking(() -> Task.call(build, Math.floorDiv(System.nanoTime(), 1_000_000L))); }

  private static final class Ticker {
    final double interval; final Task.Source source; final Object build;
    Task.Timer timer; boolean stopped;
    Ticker(double interval, Task.Source source, Object build) { this.interval = interval; this.source = source; this.build = build; timer = Task.after(interval, this::tick); }
    void tick() {
      if (stopped) return;
      if (source.emit(Task.call(build, System.currentTimeMillis()))) timer = Task.after(interval, this::tick);
      else stopped = true;
    }
  }
  public static Object timeEvery(double interval, Object source, Object build) {
    double every = interval > 0 && interval != Double.POSITIVE_INFINITY ? Math.floor(interval + 0.5) : 0;
    return asking(() -> new Ticker(every, (Task.Source) source, build));
  }
  public static Object timeCancel(Object handle) {
    return asking(() -> { Ticker t = (Ticker) handle; t.stopped = true; t.timer.cancel(); return Task.UNIT; });
  }

  private static int offsetMinutes() { return Math.floorDiv(TimeZone.getDefault().getOffset(System.currentTimeMillis()), 60_000); }

  /** A zone file's bytes, or none where it is not one: a regular file of a megabyte at most that says TZif. */
  private static byte[] zoneFile(String path) {
    try {
      Path p = Paths.get(path);
      if (!Files.isRegularFile(p) || Files.size(p) > 1 << 20) return null;
      byte[] b = Files.readAllBytes(p);
      return b.length >= 4 && b[0] == 'T' && b[1] == 'Z' && b[2] == 'i' && b[3] == 'f' ? b : null;
    } catch (IOException | RuntimeException e) {
      return null;
    }
  }
  /** The offset now, a line's end, and the zone's rules, as Time.fromHost reads them (docs/time-zones.md TZ4). */
  public static Object timeHere(Object build) {
    return asking(() -> {
      byte[] file = null;
      String rule = null, tz = System.getenv("TZ");
      if (tz == null) file = zoneFile("/etc/localtime");
      else if (tz.isEmpty()) rule = "UTC0";
      else {
        if (tz.startsWith(":")) tz = tz.substring(1);
        String dir = System.getenv("TZDIR");
        file = zoneFile(tz.startsWith("/") ? tz : (dir == null || dir.isEmpty() ? "/usr/share/zoneinfo" : dir) + "/" + tz);
        if (file == null) rule = tz;
      }
      byte[] head = (offsetMinutes() + "\n" + (rule == null ? "" : "rule " + rule)).getBytes(StandardCharsets.UTF_8);
      byte[] all = Arrays.copyOf(head, head.length + (file == null ? 0 : file.length));
      if (file != null) System.arraycopy(file, 0, all, head.length, file.length);
      return Task.call(build, (Object) all);
    });
  }
  private static String zoneName() {
    String tz = System.getenv("TZ");
    if (tz != null && !tz.isEmpty()) return tz.startsWith(":") ? tz.substring(1) : tz;
    try {
      String link = Files.readSymbolicLink(Paths.get("/etc/localtime")).toString();
      int at = link.indexOf("zoneinfo/");
      return at < 0 ? null : link.substring(at + 9);
    } catch (IOException | RuntimeException e) { /* not a link */ }
    try {
      String line = new String(Files.readAllBytes(Paths.get("/etc/timezone")), StandardCharsets.UTF_8).split("[\r\n]", 2)[0].replaceAll("[ \t]+$", "");
      return line.isEmpty() ? null : line;
    } catch (IOException | RuntimeException e) {
      return null;
    }
  }
  public static Object timeZoneName(Object name, Object offset) {
    return asking(() -> { String zone = zoneName(); return zone != null ? Task.call(name, zone) : Task.call(offset, -offsetMinutes()); });
  }

  // JSON

  /** Whether any of an object's keys is there twice (D777). */
  public static int jsonRepeatsKey(Object keys) {
    int n = Arr.length(keys);
    Set<String> seen = new HashSet<>();
    for (int k = 0; k < n; k++) if (!seen.add(Str.of(Arr.getP(keys, k)))) return 0;
    return 1;
  }

  private static int hex4(String s, int end, int at) {
    if (at + 4 > end) return -1;
    int n = 0;
    for (int k = at; k < at + 4; k++) {
      char c = s.charAt(k);
      int d = c < 128 ? Character.digit(c, 16) : -1;
      if (d < 0) return -1;
      n = n * 16 + d;
    }
    return n;
  }
  /** A string with an escape, decoded as Json.Value.scan decodes it, or notFound wherever that would fail (D776). */
  public static Object jsonUnescape(Object found, Object notFound, Object text, int end, int start, int backslash) {
    String s = Str.of(text);
    StringBuilder out = new StringBuilder(backslash - start + 16).append(s, start, backslash);
    int i = backslash;
    for (;;) {
      if (i >= end) return notFound;
      char c = s.charAt(i);
      if (c == '"') return Task.call(found, out.toString(), i + 1);
      if (c < 0x20) return notFound;
      if (c != '\\') { out.append(c); i++; continue; }
      if (i + 1 >= end) return notFound;
      int at = "\"\\/bfnrt".indexOf(s.charAt(i + 1));
      if (at >= 0) { out.append("\"\\/\b\f\n\r\t".charAt(at)); i += 2; continue; }
      if (s.charAt(i + 1) != 'u') return notFound;
      int cp = hex4(s, end, i + 2);
      if (cp < 0) return notFound;
      i += 6;
      // Half a surrogate pair is U+FFFD (D209).
      if (cp < 0xD800 || cp > 0xDFFF) { out.append((char) cp); continue; }
      int low = cp < 0xDC00 && i + 1 < end && s.charAt(i) == '\\' && s.charAt(i + 1) == 'u' ? hex4(s, end, i + 2) : -1;
      if (low >= 0xDC00 && low <= 0xDFFF) { out.append((char) cp).append((char) low); i += 6; }
      else out.append('\uFFFD');
    }
  }
}
