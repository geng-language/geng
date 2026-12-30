package org.geng_lang.os;

import geng.Task;
import java.io.IOException;
import java.nio.channels.FileChannel;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Os.Process's rows (geng-lang docs/m6-jvm.md JV24), over ProcessBuilder, but for two things it cannot do. It
 * takes a program's name, arguments and variables as text in the locale's encoding, and sends ? for what
 * is not in it: those go through sh and env, whose words are written in octal. And its own pipes end when the
 * child does, though a child of the child's may write on: a child's here are named pipes this program opens.
 */
public final class Process {
  private Process() {}

  /** Os.Process.start's numbers. */
  private static final int INTEGRATED = 0, EXTERNAL = 1, IGNORED = 2, CAPTURED = 3;

  /** Redirect.DISCARD, which Android does not have, by its own definition. */
  private static final ProcessBuilder.Redirect NOWHERE = ProcessBuilder.Redirect.to(new java.io.File(Row.WINDOWS ? "NUL" : "/dev/null"));

  /** What to do when a child has ended. Android has no onExit, so there a thread waits. */
  private static void whenOver(java.lang.Process process, java.util.function.Consumer<java.lang.Process> then) {
    try { process.onExit().thenAccept(then); }
    catch (NoSuchMethodError e) {
      Thread waits = new Thread(() -> {
        while (true) {
          try { process.waitFor(); break; } catch (InterruptedException again) { /* nothing asks it to stop */ }
        }
        then.accept(process);
      }, "geng child");
      waits.setDaemon(true);
      waits.start();
    }
  }

  static final class Child {
    final java.lang.Process process;
    private final List<Task.Wait> waiting = new ArrayList<>();
    private final Task.Post post = new Task.Post();
    private boolean ended;
    private int code;
    Child(java.lang.Process process) {
      this.process = process;
      // A child nobody waits for does not keep the program from having stalled (D774).
      post.quiet(true);
      whenOver(process, it -> {
        int status = it.exitValue();
        post.send(() -> {
          ended = true;
          code = status;
          List<Task.Wait> all = new ArrayList<>(waiting);
          waiting.clear();
          for (Task.Wait each : all) each.succeed(status);
        });
        post.done();
      });
    }
    Task end() {
      return Task.binding(wait -> {
        if (ended) { wait.succeed(code); return null; }
        waiting.add(wait);
        post.quiet(false);
        return () -> { waiting.remove(wait); post.quiet(waiting.isEmpty()); return null; };
      });
    }
  }

  // PIPES

  /** Named pipes to be a child's, made many at a time, since each making is a program's run, and each taken out of its directory once both its ends are open. */
  private static final ArrayDeque<Path> READY = new ArrayDeque<>();
  private static final int MADE = 24;

  private static Path fifo() throws IOException, Row.Failed {
    if (READY.isEmpty()) {
      Path dir = Files.createTempDirectory("geng-os-");
      List<String> command = new ArrayList<>(List.of("mkfifo", "-m", "600"));
      for (int k = 0; k < MADE; k++) { Path each = dir.resolve("p" + k); READY.add(each); command.add(each.toString()); }
      Runtime.getRuntime().addShutdownHook(new Thread(() -> {
        for (int k = 0; k < MADE; k++) try { Files.deleteIfExists(dir.resolve("p" + k)); } catch (IOException e) { /* the system's to clean */ }
        try { Files.deleteIfExists(dir); } catch (IOException e) { /* likewise */ }
      }));
      try {
        if (new ProcessBuilder(command).redirectErrorStream(true).redirectOutput(NOWHERE).start().waitFor() != 0) throw new IOException("mkfifo made no pipe");
      } catch (IOException e) {
        READY.clear();
        throw e;
      } catch (InterruptedException e) {
        Thread.currentThread().interrupt();
        throw new IOException("interrupted");
      }
    }
    return READY.remove();
  }

  /** One of a child's pipes: held open both ways until the child has its end, so that no open waits and no read ends early. */
  private static final class Joint {
    final Path path = fifo();
    final FileChannel both, own;
    Joint(StandardOpenOption how) throws IOException, Row.Failed {
      both = FileChannel.open(path, StandardOpenOption.READ, StandardOpenOption.WRITE);
      try { own = FileChannel.open(path, how); } catch (IOException e) { both.close(); throw e; }
    }
    void joined() throws IOException { both.close(); Files.delete(path); }
  }

  // WHAT JAVA CANNOT SAY

  private static final Charset SAID = Charset.forName(System.getProperty("sun.jnu.encoding", "UTF-8"));
  private static boolean sayable(byte[] bytes) { return Arrays.equals(new String(bytes, SAID).getBytes(SAID), bytes); }
  private static String text(byte[] bytes) { return new String(bytes, SAID); }

  /** Bytes as a word of sh's. A dash is octal too, or printf would take a first one for an option. A substitution drops the newlines at its end, so there is a dot after them, which `%.` takes off. */
  private static void word(StringBuilder script, String name, byte[] bytes) {
    script.append(name).append("=$(printf '");
    for (byte b : bytes) {
      if (b >= '0' && b <= '9' || b >= 'A' && b <= 'Z' || b >= 'a' && b <= 'z' || b == '/' || b == '.' || b == '_' || b == '=') script.append((char) b);
      else script.append('\\').append((char) ('0' + (b >> 6 & 3))).append((char) ('0' + (b >> 3 & 7))).append((char) ('0' + (b & 7)));
    }
    script.append(".'); ").append(name).append("=${").append(name).append("%.}\n");
  }

  // STARTING

  private static final byte[] SLASH = {'/'};
  private static byte[] joined(byte[]... parts) {
    byte[] all = new byte[Arrays.stream(parts).mapToInt(p -> p.length).sum()];
    int at = 0;
    for (byte[] part : parts) { System.arraycopy(part, 0, all, at, part.length); at += part.length; }
    return all;
  }
  private static boolean has(byte[] bytes, int from, int b) {
    for (int k = from; k < bytes.length; k++) if (bytes[k] == b) return true;
    return false;
  }

  /** The file a name with no separator is in the directories of a PATH, an empty one being the working directory, as execvp(3) finds it. */
  private static byte[] lookUp(byte[] name, byte[] path) throws Row.Failed {
    boolean denied = false;
    for (int from = 0, k = 0; k <= path.length; k++) {
      if (k < path.length && path[k] != ':') continue;
      byte[] dir = Arrays.copyOfRange(path, from, k);
      from = k + 1;
      byte[] file = dir.length == 0 ? joined(new byte[] {'.', '/'}, name) : joined(dir, SLASH, name);
      Path at = Row.path(file);
      if (!Files.isRegularFile(at)) continue;
      if (Files.isExecutable(at)) return file;
      denied = true;
    }
    throw denied ? new Row.Failed(Row.PERMISSION_DENIED, "Permission denied") : new Row.Failed(Row.NOT_FOUND, "No such file or directory");
  }

  private static Row.Failed invalid() { return new Row.Failed(Row.OTHER, "Invalid argument"); }

  /** Java's own words around exec's number, or CreateProcess's. */
  private static final Pattern FAILED = Pattern.compile("error[:=] ?(\\d+)[,\\s]*\\(?([^)]*)");
  private static Row.Failed refused(IOException e) {
    Matcher m = FAILED.matcher(String.valueOf(e.getMessage()));
    if (!m.find()) return Row.failure(e);
    String text = m.group(2).trim();
    if (Row.WINDOWS) switch (m.group(1)) {
      case "2": case "3": return new Row.Failed(Row.NOT_FOUND, text);
      case "5": return new Row.Failed(Row.PERMISSION_DENIED, text);
      default: return new Row.Failed(Row.OTHER, text);
    }
    switch (m.group(1)) {
      case "2": return new Row.Failed(Row.NOT_FOUND, text);
      case "1": case "13": return new Row.Failed(Row.PERMISSION_DENIED, text);
      case "20": return new Row.Failed(Row.NOT_A_DIRECTORY, text);
      default: return new Row.Failed(Row.OTHER, text);
    }
  }

  /** The variables a child is given: this program's with these over them, or these alone. Neither Java nor env can give one name two values, so it has the first, which getenv finds natively. */
  private static List<byte[][]> variables(int mode, byte[][] names, byte[][] values) throws Row.Failed {
    List<byte[][]> all = new ArrayList<>();
    if (mode == 1) for (byte[][] own : Env.all()) if (Arrays.stream(names).noneMatch(n -> Arrays.equals(n, own[0]))) all.add(own);
    for (int k = 0; k < names.length; k++) {
      if (names[k].length == 0 || has(names[k], 0, 0) || has(names[k], 1, '=') || has(values[k], 0, 0)) throw invalid();
      byte[] name = names[k];
      if (Arrays.stream(names, 0, k).noneMatch(n -> Arrays.equals(n, name))) all.add(new byte[][] {name, values[k]});
    }
    return all;
  }

  /**
   * The child alone, or with the handles of its input, output and error. Mode is 0 for this program's
   * variables, 1 for those with the given ones over them, 2 for the given ones. The numbers after the
   * connection are a terminal's, which a child has none of here.
   */
  public static Task spawn(byte[] program, byte[][] arguments, int hasDirectory, byte[] directory, int mode, byte[][] names, byte[][] values, int connection, int columns, int rows, int width, int height, int utf8) {
    return Row.now(() -> {
      if (program.length == 0) throw new Row.Failed(Row.NOT_FOUND, "No such file or directory");
      if (has(program, 0, 0)) throw new Row.Failed(Row.INVALID_PATH, "the path holds a NUL byte");
      for (byte[] each : arguments) if (has(each, 0, 0)) throw invalid();
      List<byte[][]> given = mode == 0 ? null : variables(mode, names, values);
      // A program is told the name it was asked for by, unless Java would look for that in another PATH.
      byte[] file = program, called = program;
      if (!has(program, 0, '/') && !(Row.WINDOWS && has(program, 0, '\\'))) {
        byte[] path = given == null ? null : given.stream().filter(v -> Arrays.equals(v[0], new byte[] {'P', 'A', 'T', 'H'})).map(v -> v[1]).findFirst().orElse(null);
        boolean another = path != null;
        if (path == null) path = Env.variable("PATH");
        if (!Row.WINDOWS) file = lookUp(program, path == null ? "/bin:/usr/bin".getBytes(StandardCharsets.US_ASCII) : path);
        if (another || path == null) called = file;
      }
      Path in = null;
      if (hasDirectory == 1) {
        try {
          in = Row.path(directory);
          BasicFileAttributes is = Files.readAttributes(in, BasicFileAttributes.class);
          if (!is.isDirectory()) throw new Row.Failed(Row.NOT_A_DIRECTORY, "Not a directory");
        } catch (Row.Failed e) {
          throw e.second();
        } catch (IOException e) {
          throw Row.failure(e).second();
        }
      }

      boolean said = sayable(called) && (in == null || sayable(directory)) && Arrays.stream(arguments).allMatch(Process::sayable)
        && (given == null || Arrays.stream(names).allMatch(Process::sayable) && Arrays.stream(values).allMatch(Process::sayable));
      List<String> command = new ArrayList<>();
      if (said || Row.WINDOWS) {
        command.add(text(called));
        for (byte[] each : arguments) command.add(text(each));
      } else {
        // sh would end with 126 or 127 for what exec cannot start, so what can be asked is asked first.
        Path at = Row.path(in == null || file[0] == '/' ? file : joined(directory, SLASH, file));
        if (!Files.exists(at)) throw new Row.Failed(Row.NOT_FOUND, "No such file or directory");
        if (Files.isDirectory(at) || !Files.isExecutable(at)) throw new Row.Failed(Row.PERMISSION_DENIED, "Permission denied");
        StringBuilder script = new StringBuilder(), run = new StringBuilder("exec");
        if (in != null) { word(script, "d", directory); script.append("cd -- \"$d\" || exit 126\n"); }
        if (given != null) run.append(" env -i");
        int n = 0;
        if (given != null) for (byte[][] v : given) { word(script, "w" + n, joined(v[0], new byte[] {'='}, v[1])); run.append(" \"$w").append(n++).append('"'); }
        word(script, "w" + n, file);
        run.append(" \"$w").append(n++).append('"');
        for (byte[] each : arguments) { word(script, "w" + n, each); run.append(" \"$w").append(n++).append('"'); }
        command.addAll(List.of("/bin/sh", "-c", script.append(run).toString()));
      }
      ProcessBuilder builder = new ProcessBuilder(command);
      if (said) {
        if (in != null) builder.directory(new java.io.File(text(directory)));
        if (given != null) {
          // This program's own are left as they are: Java keeps the bytes of a variable it cannot read.
          Map<String, String> to = builder.environment();
          if (mode == 2) to.clear();
          for (int k = names.length - 1; k >= 0; k--) to.put(text(names[k]), text(values[k]));
        }
      }

      if (Row.WINDOWS) return onWindows(builder, connection);
      boolean piped = connection == EXTERNAL || connection == CAPTURED;
      Joint[] pipes = new Joint[3];
      boolean started = false;
      try {
        if (piped) for (int k = connection == EXTERNAL ? 0 : 1; k < 3; k++) pipes[k] = new Joint(k == 0 ? StandardOpenOption.WRITE : StandardOpenOption.READ);
        builder.redirectInput(connection == INTEGRATED ? ProcessBuilder.Redirect.INHERIT : pipes[0] != null ? ProcessBuilder.Redirect.from(pipes[0].path.toFile()) : ProcessBuilder.Redirect.from(new java.io.File("/dev/null")));
        for (int k = 1; k < 3; k++) {
          ProcessBuilder.Redirect to = connection == INTEGRATED ? ProcessBuilder.Redirect.INHERIT : pipes[k] != null ? ProcessBuilder.Redirect.to(pipes[k].path.toFile()) : NOWHERE;
          if (k == 1) builder.redirectOutput(to); else builder.redirectError(to);
        }
        java.lang.Process process;
        try { process = builder.start(); } catch (IOException e) { throw refused(e); }
        started = true;
        Object[] all = new Object[piped ? 4 : 1];
        all[0] = new Child(process);
        // Captured has no input: a handle that was closed from its start.
        for (int k = 0; piped && k < 3; k++) {
          all[k + 1] = pipes[k] == null ? new Handle(new Handle.Channel(null)) : new Handle(new Handle.Channel(pipes[k].own));
          if (pipes[k] == null) ((Handle) all[k + 1]).closed = true;
        }
        return all;
      } finally {
        for (Joint each : pipes) if (each != null) { each.joined(); if (!started) each.own.close(); }
      }
    });
  }

  /** Windows has no named pipes of this kind, and there Java's own do not end with the child. */
  private static Object[] onWindows(ProcessBuilder builder, int connection) throws IOException, Row.Failed {
    if (connection == INTEGRATED) builder.inheritIO();
    else {
      if (connection != EXTERNAL) builder.redirectInput(new java.io.File("NUL"));
      if (connection == IGNORED) builder.redirectOutput(ProcessBuilder.Redirect.DISCARD).redirectError(ProcessBuilder.Redirect.DISCARD);
    }
    java.lang.Process process;
    try { process = builder.start(); } catch (IOException e) { throw refused(e); }
    if (connection != EXTERNAL && connection != CAPTURED) return new Object[] {new Child(process)};
    Handle in = new Handle(new Handle.Stream(null, connection == EXTERNAL ? process.getOutputStream() : null));
    if (connection == CAPTURED) in.closed = true;
    return new Object[] {new Child(process), in, new Handle(new Handle.Stream(process.getInputStream(), null)), new Handle(new Handle.Stream(process.getErrorStream(), null))};
  }

  public static Task waitFor(Object child) { return ((Child) child).end(); }
  /** Always a status: Java makes one of a signal, 128 and its number, as a shell does. */
  public static Task ending(Object child) { return Task.succeed(0); }
  public static Task kill(Object child) { return Row.now(() -> { ((Child) child).process.destroy(); return null; }); }
  public static Task killForcibly(Object child) { return Row.now(() -> { ((Child) child).process.destroyForcibly(); return null; }); }

  /** Android has no ProcessHandle, and has /proc, where an app sees its own processes and no other. */
  public static Task currentId() {
    return Row.now(() -> {
      try { return (int) ProcessHandle.current().pid(); }
      catch (NoClassDefFoundError e) { return Integer.parseInt(Files.readSymbolicLink(Paths.get("/proc/self")).toString()); }
    });
  }
  public static Task running(int id) {
    return Row.now(() -> {
      if (id <= 0) return 0;
      try { return ProcessHandle.of(id).map(ProcessHandle::isAlive).orElse(false) ? 1 : 0; }
      catch (NoClassDefFoundError e) { return Files.exists(Paths.get("/proc/" + id)) ? 1 : 0; }
    });
  }
}
