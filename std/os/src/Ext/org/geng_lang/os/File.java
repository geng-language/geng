package org.geng_lang.os;

import geng.Task;
import java.io.FileDescriptor;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.ClosedChannelException;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.nio.file.attribute.*;
import java.util.Arrays;
import java.util.EnumSet;
import java.util.Set;

/** Os.File's rows (geng-lang docs/m6-jvm.md JV23), over java.nio. */
public final class File {
  private File() {}

  private static final FileAttribute<?>[] NONE = {};
  private static final LinkOption[] FOLLOW = {}, NOFOLLOW = {LinkOption.NOFOLLOW_LINKS};

  // WHOLE FILES

  /** Neither a file on a disk nor a directory, whose open or read may wait. */
  private static boolean stream(BasicFileAttributes it) { return it != null && it.isOther(); }

  public static Task readFile(byte[] name) {
    return Row.now(() -> {
      Path path = Row.named(name);
      if (stream(Row.at(path))) throw new Row.Failed(Row.STREAM);
      try (FileChannel in = FileChannel.open(path)) {
        long size = in.size();
        // Java's longest array is a few short of 2^31 - 1.
        if (size > Integer.MAX_VALUE - 8) throw new Row.Failed(Row.OTHER, "File too large");
        // One over, so that the end is seen; one that grows, or says no size as /proc's do, grows it.
        ByteBuffer into = ByteBuffer.allocate(size > 0 ? (int) size + 1 : 4096);
        for (;;) {
          int most = Math.min(into.capacity(), into.position() + (1 << 20));
          into.limit(most);
          if (in.read(into) < 0) break;
          if (into.position() < into.capacity()) continue;
          if (into.capacity() >= Integer.MAX_VALUE - 8) throw new Row.Failed(Row.OTHER, "File too large");
          ByteBuffer more = ByteBuffer.allocate((int) Math.min(Integer.MAX_VALUE - 8, into.capacity() * 2L));
          into.flip();
          more.put(into);
          into = more;
        }
        return into.position() == into.capacity() ? into.array() : Arrays.copyOf(into.array(), into.position());
      }
    });
  }

  /** How is 0 to replace what the file held, and 1 to add to its end. */
  public static Task writeFile(byte[] name, byte[] bytes, int how) {
    return Row.now(() -> {
      Path path = made(name);
      if (stream(Row.at(path))) throw new Row.Failed(Row.STREAM);
      try (FileChannel out = FileChannel.open(path, StandardOpenOption.WRITE, StandardOpenOption.CREATE, how == 1 ? StandardOpenOption.APPEND : StandardOpenOption.TRUNCATE_EXISTING)) {
        Handle.writeAll(out, bytes);
      }
      return null;
    });
  }
  /** A path a file may be made at, which one ending in a separator is not. */
  private static Path made(byte[] name) throws Row.Failed {
    Path path = Row.named(name);
    if (Row.ends(name)) throw new Row.Failed(Row.IS_A_DIRECTORY, "Is a directory");
    return path;
  }

  private static FileAttribute<?>[] permissionsOf(Path path) throws IOException {
    try { return new FileAttribute<?>[] {PosixFilePermissions.asFileAttribute(Files.getPosixFilePermissions(path))}; } catch (UnsupportedOperationException e) { return NONE; }
  }

  /** The target is opened without emptying it, so that one that is the source is refused whole. */
  public static Task copy(byte[] from, byte[] to) {
    return Row.now(() -> {
      Path source = Row.named(from), target;
      try { target = made(to); } catch (Row.Failed e) { throw e.second(); }
      BasicFileAttributes is = Row.at(source);
      if (stream(is)) throw new Row.Failed(Row.STREAM);
      if (is != null && is.isDirectory()) throw new Row.Failed(Row.IS_A_DIRECTORY, "Is a directory");
      try (FileChannel in = FileChannel.open(source)) {
        FileAttribute<?>[] permissions = permissionsOf(source);
        try {
          BasicFileAttributes there = Row.at(target);
          if (stream(there)) throw new Row.Failed(Row.STREAM);
          if (there != null && Files.isSameFile(source, target)) throw new Row.Failed(Row.OTHER, "it is the file copied from, which copying would empty");
          try (FileChannel out = FileChannel.open(target, Set.of(StandardOpenOption.WRITE, StandardOpenOption.CREATE), permissions)) {
            out.truncate(0);
            ByteBuffer piece = ByteBuffer.allocateDirect(Handle.CHUNK);
            for (;;) {
              piece.clear();
              int n;
              try { n = in.read(piece); } catch (IOException e) { throw new Source(e); }
              if (n < 0) break;
              piece.flip();
              while (piece.hasRemaining()) out.write(piece);
            }
          }
        } catch (Source e) {
          throw e.why;
        } catch (IOException e) {
          throw Row.failure(e).second();
        } catch (Row.Failed e) {
          throw e.second();
        }
      }
      return null;
    });
  }
  /** A failure of the file copied from, met while the other is open. */
  private static final class Source extends RuntimeException {
    private static final long serialVersionUID = 1;
    final transient IOException why;
    Source(IOException why) { super(null, null, false, false); this.why = why; }
  }

  /** rename(2), which Java makes of an atomic move: a file at the target is replaced. */
  public static Task move(byte[] from, byte[] to) {
    return Row.now(() -> {
      Path source = Row.named(from), target;
      try { target = Row.path(to); } catch (Row.Failed e) { throw e.second(); }
      if (Row.ends(to) && !Files.isDirectory(source, NOFOLLOW)) throw new Row.Failed(Row.NOT_A_DIRECTORY, "Not a directory");
      Files.move(source, target, StandardCopyOption.ATOMIC_MOVE);
      return null;
    });
  }

  /** Java's delete takes an empty directory too. */
  public static Task remove(byte[] name) {
    return Row.now(() -> {
      Path path = Row.named(name);
      if (Row.ends(name) || Files.isDirectory(path, NOFOLLOW)) throw new Row.Failed(Row.IS_A_DIRECTORY, "Is a directory");
      Files.delete(path);
      return null;
    });
  }

  public static Task exists(byte[] name) {
    return Row.now(() -> {
      try { return Row.at(Row.named(name)) == null ? 0 : 1; }
      catch (IOException e) { return absent(Row.failure(e)); }
      catch (Row.Failed e) { return absent(e); }
    });
  }
  /** Nothing is there, or could be, with a file on the way. */
  private static int absent(Row.Failed e) throws Row.Failed {
    int kind = e.code & 15;
    if (e.code > 0 && (kind == Row.NOT_FOUND || kind == Row.NOT_A_DIRECTORY)) return 0;
    throw e;
  }

  public static Task realPath(byte[] name) { return Row.now(() -> Row.bytes(Row.named(name).toRealPath())); }

  // METADATA

  /** The kind, the size, and when it was last changed and read, in milliseconds since the epoch, rounded down. */
  public static Task metadata(byte[] name, int follow) {
    return Row.now(() -> {
      BasicFileAttributes it = Files.readAttributes(Row.named(name), BasicFileAttributes.class, follow == 1 || Row.ends(name) ? FOLLOW : NOFOLLOW);
      return new long[] {Row.kindOf(it), it.size(), it.lastModifiedTime().toInstant().toEpochMilli(), it.lastAccessTime().toInstant().toEpochMilli()};
    });
  }

  /**
   * Which is 1 for the last change, 2 the last read, 3 both. Java sets the one left out to what it is, and
   * where the system refuses the two it made of a time before 1970, a fraction of a second below zero, it
   * sets 1970 instead and says nothing. Such a time is refused here.
   */
  public static Task setTimes(byte[] name, long modified, long accessed, int which) {
    return Row.now(() -> {
      BasicFileAttributeView view = Files.getFileAttributeView(Row.named(name), BasicFileAttributeView.class);
      BasicFileAttributes is = view.readAttributes();
      FileTime changed = (which & 1) == 0 ? null : FileTime.fromMillis(modified), read = (which & 2) == 0 ? null : FileTime.fromMillis(accessed);
      for (FileTime each : new FileTime[] {changed == null ? is.lastModifiedTime() : changed, read == null ? is.lastAccessTime() : read}) {
        if (each.toInstant().getEpochSecond() < 0 && each.toInstant().getNano() != 0) throw new Row.Failed(Row.OTHER, "Java cannot set a time before 1970 that is not a whole second");
      }
      view.setTimes(changed, read, null);
      return null;
    });
  }

  // HANDLES

  /** A FIFO or a device. A FIFO's open waits for its other end, so one opened to read is opened by its first read's thread. */
  private static final class Opened implements Handle.Pipe {
    private final Path path;
    private final Set<StandardOpenOption> how;
    private final Object opening = new Object();
    private FileChannel channel;
    private boolean shut;
    Opened(Path path, Set<StandardOpenOption> how) { this.path = path; this.how = how; }
    FileChannel channel() throws IOException {
      synchronized (opening) {
        synchronized (this) { if (shut) throw new ClosedChannelException(); if (channel != null) return channel; }
        FileChannel it = FileChannel.open(path, how);
        synchronized (this) {
          if (shut) { it.close(); throw new ClosedChannelException(); }
          return channel = it;
        }
      }
    }
    @Override public int read(byte[] into) throws IOException { return channel().read(ByteBuffer.wrap(into)); }
    @Override public void write(byte[] from, int at, int count) throws IOException {
      ByteBuffer piece = ByteBuffer.wrap(from, at, count);
      while (piece.hasRemaining()) channel().write(piece);
    }
    @Override public synchronized void shut() throws IOException { shut = true; if (channel != null) channel.close(); }
  }

  private static boolean fifo(Path path) throws IOException {
    try { return ((Integer) Files.getAttribute(path, "unix:mode") & 0170000) == 0010000; } catch (UnsupportedOperationException | IllegalArgumentException e) { return false; }
  }

  /** Access is 0 to read, 1 to write and 2 for both; creation, for writing, 0 where the file must exist, 1 to make it, 2 to make or empty it, 3 where it must not. */
  public static Task open(byte[] name, int access, int creation) {
    return Task.binding(wait -> {
      Opened pipe;
      try {
        Path path = access == 0 || creation == 0 ? Row.named(name) : made(name);
        Set<StandardOpenOption> how = EnumSet.noneOf(StandardOpenOption.class);
        if (access != 1) how.add(StandardOpenOption.READ);
        if (access != 0) {
          how.add(StandardOpenOption.WRITE);
          if (creation == 1 || creation == 2) how.add(StandardOpenOption.CREATE);
          if (creation == 2) how.add(StandardOpenOption.TRUNCATE_EXISTING);
          if (creation == 3) how.add(StandardOpenOption.CREATE_NEW);
        }
        if (!stream(Row.at(path))) { wait.succeed(new Handle(FileChannel.open(path, how))); return null; }
        pipe = new Opened(path, how);
        if (access == 0 && fifo(path)) {
          // Its writer waits for this end as it waits for the writer's, so the open begins now.
          Task.start(() -> { try { pipe.channel(); } catch (IOException e) { /* the read says it */ } return () -> { }; }).quiet(true);
          wait.succeed(new Handle(pipe));
          return null;
        }
      } catch (Row.Failed e) {
        wait.fail(e.code);
        return null;
      } catch (IOException | InvalidPathException e) {
        wait.fail(Row.failure(e).code);
        return null;
      }
      Task.Post post = Task.start(() -> {
        try { pipe.channel(); } catch (IOException e) { int code = Row.failure(e).code; return () -> wait.fail(code); }
        return () -> wait.succeed(new Handle(pipe));
      });
      return () -> { post.close(); try { pipe.shut(); } catch (IOException e) { /* nobody has it */ } return null; };
    });
  }

  private static final Handle.Reads INPUT = new Handle.Reads();
  private static final FileChannel IN = new FileInputStream(FileDescriptor.in).getChannel(), OUT = new FileOutputStream(FileDescriptor.out).getChannel(), ERR = new FileOutputStream(FileDescriptor.err).getChannel();
  private static final Handle.Pipe STDIN = new Handle.Pipe() {
    @Override public int read(byte[] into) throws IOException { return IN.read(ByteBuffer.wrap(into)); }
    @Override public void write(byte[] from, int at, int count) throws IOException { throw Row.unwritable(); }
    @Override public void shut() { }
  };
  /** A handle of its own each time, but a read of standard input that one gave up may have taken what is typed next, so what they read is kept together. */
  public static Task standard(int which) {
    return Task.binding(wait -> { wait.succeed(which == 0 ? new Handle(IN, STDIN, INPUT, true) : new Handle(which == 1 ? OUT : ERR, null, new Handle.Reads(), true)); return null; });
  }

  public static Task read(Object handle) { return ((Handle) handle).read(); }
  public static Task write(Object handle, byte[] bytes) { return ((Handle) handle).write(bytes); }
  public static Task writeSome(Object handle, byte[] bytes) { return ((Handle) handle).writeSome(bytes); }
  public static Task writable(Object handle) { return ((Handle) handle).canWrite(); }
  public static Task close(Object handle) { return ((Handle) handle).close(); }

  /** The file a call that moves or cuts it is about. A pipe has none. */
  private static FileChannel fileOf(Object handle, String otherwise) throws IOException, Row.Failed {
    Handle h = (Handle) handle;
    if (h.closed) throw Row.badHandle();
    if (h.file == null) throw new Row.Failed(Row.OTHER, otherwise);
    h.unkeep();
    return h.file;
  }

  /** Whence is 0 from the start, 1 from where it is, 2 from the end. */
  public static Task seek(Object handle, int whence, long offset) {
    return Row.now(() -> {
      FileChannel file = fileOf(handle, "Illegal seek");
      long at = file.position(), from = whence == 0 ? 0 : whence == 1 ? at : file.size();
      if (offset < -from || offset > Long.MAX_VALUE - from) throw new Row.Failed(Row.OTHER, "Invalid argument");
      file.position(from + offset);
      return from + offset;
    });
  }

  /** Java cuts a file and does not lengthen one, so its last byte is written, and the rest reads as zeros. */
  public static Task setLength(Object handle, long length) {
    return Row.now(() -> {
      FileChannel file = fileOf(handle, "Invalid argument");
      if (length < 0) throw new Row.Failed(Row.OTHER, "Invalid argument");
      long at = file.position(), size = file.size();
      if (length > size) file.write(ByteBuffer.allocate(1), length - 1);
      else file.truncate(length);
      if (file.position() != at) file.position(at);
      return null;
    });
  }
}
