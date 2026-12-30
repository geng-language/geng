package org.geng_lang.os;

import geng.Task;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.net.ConnectException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NoRouteToHostException;
import java.net.URI;
import java.nio.ByteBuffer;
import java.nio.channels.ClosedChannelException;
import java.nio.channels.FileChannel;
import java.nio.channels.NonReadableChannelException;
import java.nio.channels.NonWritableChannelException;
import java.nio.channels.SocketChannel;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * What os's rows share on the JVM (geng-lang docs/m6-jvm.md JV23): a path's bytes and Java's Path, and a
 * failure as the Int Os.Internal.Row reads. Java gives no errno, and its messages are in the user's
 * language, so a code here is this program's own: a kind, and which of the texts seen so far.
 */
public final class Row {
  private Row() {}

  static final boolean WINDOWS = File.separatorChar == '\\';
  public static int windows(int ignored) { return WINDOWS ? 1 : 0; }

  // FAILURES

  // Os.Error.ErrorKind's constructors, in order.
  static final int NOT_FOUND = 0, PERMISSION_DENIED = 1, ALREADY_EXISTS = 2, NOT_A_DIRECTORY = 3, IS_A_DIRECTORY = 4, DIRECTORY_NOT_EMPTY = 5,
    STORAGE_FULL = 6, INVALID_PATH = 7, CONNECTION_REFUSED = 8, CONNECTION_RESET = 9, TIMED_OUT = 10, UNREACHABLE = 11, OTHER = 12;
  /** Left to a handle, which waits without holding the program: Os.File.streamCode. */
  static final int STREAM = -6;
  /** Added to a code about the second of two paths. */
  static final int SECOND = 1 << 20;
  /** More texts than any platform has; a program that somehow meets more is told the last one's. */
  private static final int MOST = SECOND / 2 / 16 - 1;

  static final class Failed extends Exception {
    private static final long serialVersionUID = 1;
    final int code;
    Failed(int code) { super(null, null, false, false); this.code = code; }
    Failed(int kind, String detail) { this(code(kind, detail)); }
    Failed second() { return code < 0 ? this : new Failed(code + SECOND); }
  }

  private static final List<String> TEXTS = new ArrayList<>();
  private static final Map<String, Integer> CODES = new HashMap<>();
  static synchronized int code(int kind, String detail) {
    Integer known = CODES.get(kind + detail);
    if (known != null) return known;
    if (TEXTS.size() < MOST) TEXTS.add(detail);
    int code = TEXTS.size() * 16 + kind;
    CODES.put(kind + detail, code);
    return code;
  }
  public static Task kind(int code) { return Task.succeed(code & 15); }
  public static Task detail(int code) {
    synchronized (Row.class) { return Task.succeed(TEXTS.get((code >> 4) - 1).getBytes(StandardCharsets.UTF_8)); }
  }

  static Failed badHandle() { return new Failed(OTHER, "Bad file descriptor"); }

  static IOException unwritable() { return new IOException("Bad file descriptor"); }

  /** The kind an exception's class says, or its text does. A class that says it comes with no text. */
  static Failed failure(Exception e) {
    if (e instanceof NoSuchFileException) return new Failed(NOT_FOUND, "No such file or directory");
    if (e instanceof AccessDeniedException) return new Failed(PERMISSION_DENIED, "Permission denied");
    if (e instanceof FileAlreadyExistsException) return new Failed(ALREADY_EXISTS, "File exists");
    if (e instanceof DirectoryNotEmptyException) return new Failed(DIRECTORY_NOT_EMPTY, "Directory not empty");
    if (e instanceof NotDirectoryException) return new Failed(NOT_A_DIRECTORY, "Not a directory");
    if (e instanceof FileSystemLoopException) return new Failed(INVALID_PATH, "Too many levels of symbolic links");
    if (e instanceof AtomicMoveNotSupportedException) return new Failed(OTHER, "Invalid cross-device link");
    if (e instanceof InvalidPathException) return new Failed(INVALID_PATH, "the platform cannot have this path");
    if (e instanceof DirectoryIteratorException) return failure(((DirectoryIteratorException) e).getCause());
    if (e instanceof ClosedChannelException || e instanceof NonReadableChannelException || e instanceof NonWritableChannelException) return badHandle();
    String text = e instanceof FileSystemException ? ((FileSystemException) e).getReason() : e.getMessage();
    if (text == null) return new Failed(OTHER, e.getClass().getSimpleName());
    // Java's own words for what a read says.
    if (text.equals("Connection reset")) text = "Connection reset by peer";
    int kind = Words.kind(text);
    if (kind == OTHER && e instanceof NoRouteToHostException) kind = UNREACHABLE;
    // A connect's failures of this class are a refusal, which another language's words were asked for, and the end of the wait.
    if (kind == OTHER && e instanceof ConnectException && !Words.known(text)) kind = TIMED_OUT;
    return new Failed(kind, text);
  }

  /** The kinds Java says only in the C library's words. English is known; another language's are asked for, by failing on purpose. */
  private static final class Words {
    private static final Map<String, Integer> KNOWN = new HashMap<>();
    private static final List<String> OTHERS = List.of("Invalid argument", "Bad file descriptor", "Broken pipe", "Illegal seek", "File too large", "Input/output error", "Read-only file system", "Text file busy", "Device or resource busy", "Too many open files");
    static {
      KNOWN.put("Permission denied", PERMISSION_DENIED);
      KNOWN.put("Operation not permitted", PERMISSION_DENIED);
      KNOWN.put("Not a directory", NOT_A_DIRECTORY);
      KNOWN.put("Is a directory", IS_A_DIRECTORY);
      KNOWN.put("Directory not empty", DIRECTORY_NOT_EMPTY);
      KNOWN.put("No space left on device", STORAGE_FULL);
      KNOWN.put("Disk quota exceeded", STORAGE_FULL);
      KNOWN.put("File name too long", INVALID_PATH);
      KNOWN.put("Too many levels of symbolic links", INVALID_PATH);
      KNOWN.put("Connection refused", CONNECTION_REFUSED);
      KNOWN.put("Connection reset by peer", CONNECTION_RESET);
      KNOWN.put("Software caused connection abort", CONNECTION_RESET);
      KNOWN.put("Connection timed out", TIMED_OUT);
      KNOWN.put("No route to host", UNREACHABLE);
      KNOWN.put("Network is unreachable", UNREACHABLE);
      KNOWN.put("Network is down", UNREACHABLE);
      for (String other : OTHERS) KNOWN.put(other, OTHER);
    }
    private static boolean asked;
    static synchronized boolean known(String text) { return KNOWN.containsKey(text); }
    static synchronized int kind(String text) {
      // Java's own addition to ELOOP's words.
      if (text.contains("or unable to access attributes of symbolic link")) return INVALID_PATH;
      Integer known = KNOWN.get(text);
      if (known == null && !asked && !WINDOWS) {
        asked = true;
        ask(NOT_A_DIRECTORY, "/dev/null/x", false);
        ask(IS_A_DIRECTORY, "/", false);
        ask(INVALID_PATH, "/" + "x".repeat(5000), false);
        ask(STORAGE_FULL, "/dev/full", true);
        refusal();
        known = KNOWN.get(text);
      }
      return known == null ? OTHER : known;
    }
    /** A port that is taken and not listened at refuses. */
    private static void refusal() {
      try (SocketChannel taken = SocketChannel.open(); SocketChannel c = SocketChannel.open()) {
        taken.bind(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0));
        c.connect(taken.getLocalAddress());
      } catch (ConnectException e) {
        if (e.getMessage() != null) KNOWN.putIfAbsent(e.getMessage(), CONNECTION_REFUSED);
      } catch (IOException e) {
        // No loopback to ask.
      }
    }
    private static void ask(int kind, String path, boolean write) {
      try (FileChannel c = FileChannel.open(Paths.get(path), StandardOpenOption.WRITE)) {
        if (write) c.write(ByteBuffer.allocate(1));
      } catch (FileSystemException e) {
        if (e.getReason() != null) KNOWN.putIfAbsent(e.getReason(), kind);
      } catch (IOException e) {
        if (e.getMessage() != null) KNOWN.putIfAbsent(e.getMessage(), kind);
      }
    }
  }

  // PATHS

  /**
   * A path of these bytes. Java makes one of a String, in the locale's encoding, and has no way to say a
   * byte that is none of its characters, but in a file: URI, whose %XX is the byte itself in any locale.
   */
  static Path path(byte[] bytes) throws Failed {
    int n = bytes.length;
    boolean plain = true;
    for (byte b : bytes) {
      if (b == 0) throw new Failed(INVALID_PATH, "the path holds a NUL byte");
      plain &= b > 0;
    }
    if (n == 0) throw new Failed(NOT_FOUND, "No such file or directory");
    try {
      if (WINDOWS) return Paths.get(StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString());
      if (plain) return Paths.get(new String(bytes, StandardCharsets.US_ASCII));
    } catch (CharacterCodingException | InvalidPathException e) {
      throw new Failed(INVALID_PATH, "the platform cannot have this path");
    }
    StringBuilder uri = new StringBuilder("file:///");
    for (byte b : bytes) {
      if (b != '/') uri.append('%').append(Character.forDigit(b >> 4 & 15, 16)).append(Character.forDigit(b & 15, 16));
      else if (uri.charAt(uri.length() - 1) != '/') uri.append('/');
    }
    Path whole = Paths.get(URI.create(uri.toString()));
    return bytes[0] == '/' ? whole : whole.subpath(0, whole.getNameCount());
  }

  /** A path that ends in a separator names a directory or nothing, as the system has it; Java drops the separator. */
  static Path named(byte[] bytes) throws Failed {
    Path path = path(bytes);
    if (ends(bytes) && !Files.isDirectory(path) && Files.exists(path, LinkOption.NOFOLLOW_LINKS)) throw new Failed(NOT_A_DIRECTORY, "Not a directory");
    return path;
  }
  static boolean ends(byte[] bytes) { return bytes[bytes.length - 1] == '/' || WINDOWS && bytes[bytes.length - 1] == '\\'; }

  /** A path's bytes: its text where that is ASCII, since what Java could not read shows as U+FFFD, and its URI's otherwise. */
  static byte[] bytes(Path path) {
    String text = path.toString();
    if (WINDOWS || text.chars().allMatch(c -> c < 128)) return text.getBytes(StandardCharsets.UTF_8);
    boolean absolute = path.isAbsolute();
    String uri = (absolute ? path : Paths.get("/").resolve(path)).toUri().getRawPath();
    // A directory's ends in a separator.
    int end = uri.endsWith("/") ? uri.length() - 1 : uri.length();
    ByteArrayOutputStream out = new ByteArrayOutputStream();
    for (int k = absolute ? 0 : 1; k < end; k++) {
      char c = uri.charAt(k);
      if (c != '%') { out.write(c); continue; }
      out.write(Integer.parseInt(uri.substring(k + 1, k + 3), 16));
      k += 2;
    }
    return out.toByteArray();
  }

  /** What is at a path, or null where nothing is. */
  static BasicFileAttributes at(Path path, LinkOption... how) throws IOException {
    try { return Files.readAttributes(path, BasicFileAttributes.class, how); } catch (NoSuchFileException e) { return null; }
  }
  /** Os.File.Kind's constructor. */
  static int kindOf(BasicFileAttributes it) { return it.isRegularFile() ? 0 : it.isDirectory() ? 1 : it.isSymbolicLink() ? 2 : 3; }

  // ROWS

  interface Does { Object run() throws IOException, Failed; }
  /** A row whose call is made in place and answered at once, as native's are (D527). */
  static Task now(Does does) {
    return Task.binding(wait -> {
      Object value;
      try { value = does.run(); }
      catch (Failed e) { wait.fail(e.code); return null; }
      catch (IOException | InvalidPathException | DirectoryIteratorException | NonReadableChannelException | NonWritableChannelException e) { wait.fail(failure(e).code); return null; }
      wait.succeed(value);
      return null;
    });
  }
}
