package org.geng_lang.os;

import geng.Rt;
import geng.Task;
import java.io.IOException;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Map;

/**
 * Os.Env's rows (geng-lang docs/m6-jvm.md JV23). Java hands a program its arguments and variables as text in
 * the locale's encoding, and what is not in it is lost, so on Linux both are read from /proc, as the bytes
 * the kernel was given. Elsewhere they are Java's text in UTF-8.
 */
public final class Env {
  private Env() {}

  static boolean ascii(String s) { return s.chars().allMatch(c -> c < 128); }

  /** The strings of a file whose strings each end in a NUL, or null where it cannot be read. */
  private static List<byte[]> strings(String file) {
    byte[] all;
    try { all = Files.readAllBytes(Paths.get(file)); } catch (IOException e) { return null; }
    List<byte[]> each = new ArrayList<>();
    for (int from = 0, k = 0; k < all.length; k++) {
      if (all[k] != 0) continue;
      each.add(Arrays.copyOfRange(all, from, k));
      from = k + 1;
    }
    return each;
  }

  public static Task args() {
    return Row.now(() -> {
      String[] args = Rt.args();
      if (!Arrays.stream(args).allMatch(Env::ascii)) {
        // The launcher's own arguments come first. The last ones are the program's if they read as Java read them.
        List<byte[]> all = strings("/proc/self/cmdline");
        Charset read = Charset.forName(System.getProperty("sun.jnu.encoding", "UTF-8"));
        int before = all == null ? -1 : all.size() - args.length;
        boolean same = before >= 0;
        for (int k = 0; same && k < args.length; k++) same = new String(all.get(before + k), read).equals(args[k]);
        if (same) return all.subList(before, all.size()).toArray(new byte[0][]);
      }
      return Arrays.stream(args).map(a -> a.getBytes(StandardCharsets.UTF_8)).toArray(byte[][]::new);
    });
  }

  /** Every variable with an equals sign after its first byte, in the environment's order. */
  static List<byte[][]> all() {
    List<byte[]> given = strings("/proc/self/environ");
    List<byte[][]> found = new ArrayList<>();
    if (given == null) {
      for (Map.Entry<String, String> e : System.getenv().entrySet()) found.add(new byte[][] {e.getKey().getBytes(StandardCharsets.UTF_8), e.getValue().getBytes(StandardCharsets.UTF_8)});
      return found;
    }
    for (byte[] it : given) {
      int at = 1;
      while (at < it.length && it[at] != '=') at++;
      if (at < it.length) found.add(new byte[][] {Arrays.copyOf(it, at), Arrays.copyOfRange(it, at + 1, it.length)});
    }
    return found;
  }
  /** The first variable of this name, or null where it is not set or is empty. */
  static byte[] variable(String name) {
    byte[] want = name.getBytes(StandardCharsets.UTF_8);
    for (byte[][] it : all()) if (Arrays.equals(it[0], want)) return it[1].length == 0 ? null : it[1];
    return null;
  }
  public static Task variables() { return Row.now(() -> all().toArray(new byte[0][][])); }

  /** The size, columns times 65,536 and rows, is not one Java can ask for: 0, or -1 for no terminal. */
  private static Task terminal(int fd) {
    return Row.now(() -> {
      try {
        String at = Files.readSymbolicLink(Paths.get("/proc/self/fd/" + fd)).toString();
        return at.startsWith("/dev/pts/") || at.startsWith("/dev/tty") || at.equals("/dev/console") ? 0 : -1;
      } catch (IOException | RuntimeException e) {
        return fd == 1 && System.console() != null && isTerminal(System.console()) ? 0 : -1;
      }
    });
  }
  /** Since Java 22 there is a Console without a terminal too, and a method that tells. */
  private static boolean isTerminal(java.io.Console it) {
    try { return (Boolean) java.io.Console.class.getMethod("isTerminal").invoke(it); } catch (ReflectiveOperationException e) { return true; }
  }
  public static Task standardOutputTerminal() { return terminal(1); }
  public static Task standardErrorTerminal() { return terminal(2); }

  public static Task exitWithCode(int code) { return Task.binding(wait -> { throw Rt.ended(code); }); }
  public static Task setExitCode(int code) { return Row.now(() -> { Rt.setStatus(code); return null; }); }

  public static Task workingDirectory() {
    return Row.now(() -> {
      Path link = Paths.get("/proc/self/cwd");
      if (!Files.isSymbolicLink(link)) return System.getProperty("user.dir").getBytes(StandardCharsets.UTF_8);
      if (!Files.exists(link)) throw new Row.Failed(Row.NOT_FOUND, "No such file or directory");
      return Row.bytes(Files.readSymbolicLink(link));
    });
  }

  /** HOME, and otherwise what Java found in the user database, which says ? where there is nobody. */
  public static Task homeDirectory() {
    return Row.now(() -> {
      byte[] home = Row.WINDOWS ? null : variable("HOME");
      if (home != null) return home;
      String found = System.getProperty("user.home");
      if (found == null || found.isEmpty() || found.equals("?")) throw new Row.Failed(Row.NOT_FOUND, "No such file or directory");
      return found.getBytes(StandardCharsets.UTF_8);
    });
  }

  public static Task random(int n) {
    return Row.now(() -> { byte[] all = new byte[n]; new java.security.SecureRandom().nextBytes(all); return all; });
  }
}
