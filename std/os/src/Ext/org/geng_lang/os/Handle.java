package org.geng_lang.os;

import geng.Task;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.TreeMap;

/**
 * An open file, pipe or connection (geng-lang docs/m6-jvm.md JV23). A regular file's calls are made in place.
 * What may wait is read and written by a thread, one read and one write at a time, since Java cannot ask a
 * pipe whether it is ready; the fields are the program's thread's.
 */
final class Handle {
  /** What a read answers at most. */
  static final int CHUNK = 65536;
  /** What a thread writes at a time, and so what may still go once a write is given up. */
  private static final int PIECE = 8192;

  /** What is read and written by threads. Each may block, and shut may be called meanwhile. */
  interface Pipe {
    /** As InputStream's. */
    int read(byte[] into) throws IOException;
    void write(byte[] from, int at, int count) throws IOException;
    void shut() throws IOException;
  }

  /** A child's pipe, or none. */
  static final class Channel implements Pipe {
    private final FileChannel channel;
    Channel(FileChannel channel) { this.channel = channel; }
    @Override public int read(byte[] into) throws IOException { return channel.read(ByteBuffer.wrap(into)); }
    @Override public void write(byte[] from, int at, int count) throws IOException { for (ByteBuffer piece = ByteBuffer.wrap(from, at, count); piece.hasRemaining();) channel.write(piece); }
    @Override public void shut() throws IOException { channel.close(); }
  }

  /** One of Java's own pipes to a child, where there are no named ones. */
  static final class Stream implements Pipe {
    private final java.io.InputStream in;
    private final java.io.OutputStream out;
    Stream(java.io.InputStream in, java.io.OutputStream out) { this.in = in; this.out = out; }
    @Override public int read(byte[] into) throws IOException { return in.read(into); }
    @Override public void write(byte[] from, int at, int count) throws IOException { out.write(from, at, count); out.flush(); }
    @Override public void shut() throws IOException { if (in != null) in.close(); if (out != null) out.close(); }
  }

  /** Called in place: a regular file's, or the program's own output's. */
  final FileChannel file;
  final Pipe pipe;
  final Reads reads;
  /** The program's own input or output, which a close leaves open. */
  final boolean standard;
  boolean closed;

  Handle(FileChannel file) { this(file, null, new Reads(), false); }
  Handle(Pipe pipe) { this(null, pipe, new Reads(), false); }
  Handle(FileChannel file, Pipe pipe, Reads reads, boolean standard) { this.file = file; this.pipe = pipe; this.reads = reads; this.standard = standard; }

  // READS

  private static final class Reader { final Handle of; final Task.Wait wait; Reader(Handle of, Task.Wait wait) { this.of = of; this.wait = wait; } }

  /**
   * A handle's reads, or every handle's on the program's own input. A read that is given up leaves its
   * thread reading, and what comes is kept for the next one, as what a race's loser took is (D1045), in the
   * order it was read. The empty piece an end is, too: a terminal says it once.
   */
  static final class Reads {
    private final TreeMap<Long, byte[]> kept = new TreeMap<>();
    private final ArrayDeque<Reader> waiting = new ArrayDeque<>();
    private long taken;
    /** The read a thread is making, or null. */
    private Task.Post post;
  }

  private void answer(Task.Wait wait, long at, byte[] piece) {
    wait.succeed(piece, back -> { if (!closed || standard) reads.kept.put(at, piece); });
  }

  Task read() {
    return Task.binding(wait -> {
      if (closed) { wait.fail(Row.badHandle().code); return null; }
      if (!reads.kept.isEmpty()) {
        var first = reads.kept.pollFirstEntry();
        answer(wait, first.getKey(), first.getValue());
        return null;
      }
      if (pipe == null) {
        byte[] piece;
        try { piece = some(file); } catch (IOException | RuntimeException e) { wait.fail(Row.failure(e).code); return null; }
        answer(wait, reads.taken++, piece);
        return null;
      }
      Reader it = new Reader(this, wait);
      reads.waiting.add(it);
      if (reads.post == null) begin(reads, pipe);
      else reads.post.quiet(false);
      return () -> { forget(it); return null; };
    });
  }
  private void forget(Reader it) {
    reads.waiting.remove(it);
    // Nobody waits for what comes, so it is not what keeps the program from having stalled.
    if (reads.waiting.isEmpty() && reads.post != null) reads.post.quiet(true);
  }

  private static byte[] some(FileChannel file) throws IOException {
    ByteBuffer into = ByteBuffer.allocate(CHUNK);
    int n = file.read(into);
    return n <= 0 ? new byte[0] : Arrays.copyOf(into.array(), n);
  }

  private static void begin(Reads reads, Pipe pipe) {
    reads.post = Task.start(() -> {
      byte[] piece = null;
      Row.Failed failed = null;
      try {
        byte[] into = new byte[CHUNK];
        int n = pipe.read(into);
        piece = Arrays.copyOf(into, Math.max(n, 0));
      } catch (IOException e) {
        failed = Row.failure(e);
      }
      byte[] got = piece;
      Row.Failed why = failed;
      return () -> {
        reads.post = null;
        Reader first = reads.waiting.poll();
        if (first == null) { if (got != null) reads.kept.put(reads.taken++, got); return; }
        if (!reads.waiting.isEmpty()) begin(reads, pipe);
        if (why != null) first.wait.fail(why.code);
        else first.of.answer(first.wait, reads.taken++, got);
      };
    });
  }

  /** What a regular file's reads kept is ahead of where the program is: before a write, a seek or a new length the file goes back over it. */
  void unkeep() throws IOException {
    if (pipe != null || reads.kept.isEmpty()) return;
    long ahead = 0;
    for (byte[] piece : reads.kept.values()) ahead += piece.length;
    reads.kept.clear();
    file.position(file.position() - ahead);
  }

  // WRITES

  private static final class Write {
    final byte[] bytes;
    /** None for one writeSome handed over, and none once it is given up. */
    Task.Wait wait;
    volatile boolean stopped;
    Write(byte[] bytes, Task.Wait wait) { this.bytes = bytes; this.wait = wait; }
  }
  private final ArrayDeque<Write> writes = new ArrayDeque<>();
  private final List<Task.Wait> writable = new ArrayList<>();
  /** The first of `writes`, which a thread is writing. */
  private Task.Post writing;
  /** Why a write nobody waited for failed, which the next one says. */
  private Row.Failed failed;

  /** Every byte at where the file is. A buffer of Java's own is as large as what it is handed at once, and kept. */
  static void writeAll(FileChannel file, byte[] bytes) throws IOException {
    for (int at = 0; at < bytes.length;) at += file.write(ByteBuffer.wrap(bytes, at, Math.min(1 << 20, bytes.length - at)));
  }

  private Row.Failed refused() {
    if (closed) return Row.badHandle();
    Row.Failed why = failed;
    failed = null;
    return why;
  }

  Task write(byte[] bytes) {
    if (pipe == null) return Row.now(() -> { if (closed) throw Row.badHandle(); unkeep(); writeAll(file, bytes); return null; });
    return Task.binding(wait -> {
      Row.Failed why = refused();
      if (why != null) { wait.fail(why.code); return null; }
      Write it = new Write(bytes, wait);
      writes.add(it);
      proceed();
      return () -> {
        it.wait = null;
        it.stopped = true;
        if (it != writes.peek()) writes.remove(it);
        hush();
        return null;
      };
    });
  }

  /** A pipe with no write under way is handed all of it, and one with one takes none, as Windows' are (D1049). */
  Task writeSome(byte[] bytes) {
    if (pipe == null) return Row.now(() -> { if (closed) throw Row.badHandle(); unkeep(); writeAll(file, bytes); return bytes.length; });
    return Row.now(() -> {
      Row.Failed why = refused();
      if (why != null) throw why;
      if (!writes.isEmpty() || bytes.length == 0) return 0;
      writes.add(new Write(bytes, null));
      proceed();
      return bytes.length;
    });
  }

  Task canWrite() {
    return Task.binding(wait -> {
      if (closed) { wait.fail(Row.badHandle().code); return null; }
      if (writes.isEmpty()) { wait.succeed(null); return null; }
      writable.add(wait);
      hush();
      return () -> { writable.remove(wait); hush(); return null; };
    });
  }

  private void hush() {
    if (writing != null) writing.quiet(writable.isEmpty() && writes.stream().allMatch(w -> w.wait == null));
  }

  private void proceed() {
    if (writing != null || writes.isEmpty()) { hush(); return; }
    Write it = writes.peek();
    writing = Task.start(() -> {
      Row.Failed why = null;
      try {
        for (int at = 0; at < it.bytes.length && !it.stopped; at += PIECE) pipe.write(it.bytes, at, Math.min(PIECE, it.bytes.length - at));
      } catch (IOException e) {
        why = Row.failure(e);
      }
      Row.Failed because = why;
      return () -> {
        writing = null;
        writes.remove();
        if (closed) { if (writes.isEmpty()) shutQuietly(); else proceed(); return; }
        if (it.wait == null) failed = because;
        proceed();
        List<Task.Wait> ready = writes.isEmpty() ? new ArrayList<>(writable) : List.of();
        writable.removeAll(ready);
        if (it.wait != null) { if (because == null) it.wait.succeed(null); else it.wait.fail(because.code); }
        for (Task.Wait each : ready) each.succeed(null);
      };
    });
    hush();
  }

  // THE END

  private void shutQuietly() { try { pipe.shut(); } catch (IOException e) { /* what it was to say was said */ } }

  /**
   * What waits on it fails first. What writeSome said was written goes out before the pipe is shut, so that
   * its reader sees it and then the end; every other write is given up.
   */
  Task close() {
    return Row.now(() -> {
      if (closed) throw Row.badHandle();
      closed = true;
      List<Task.Wait> waits = new ArrayList<>(writable);
      writable.clear();
      for (Reader it : new ArrayList<>(reads.waiting)) if (it.of == this) { forget(it); waits.add(it.wait); }
      boolean owed = false;
      for (Write it : writes) {
        if (it.wait == null) { owed |= !it.stopped; continue; }
        waits.add(it.wait);
        it.wait = null;
        it.stopped = true;
      }
      writes.removeIf(it -> it.stopped && it != writes.peek());
      hush();
      try {
        if (standard) return null;
        reads.kept.clear();
        if (pipe == null) file.close();
        else if (!owed) pipe.shut();
        return null;
      } finally {
        for (Task.Wait it : waits) it.fail(Row.badHandle().code);
      }
    });
  }
}
