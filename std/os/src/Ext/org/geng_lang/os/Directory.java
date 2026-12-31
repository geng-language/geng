package org.geng_lang.os;

import geng.Fn;
import geng.Task;
import java.io.IOException;
import java.nio.file.*;
import java.nio.file.attribute.*;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Objects;
import java.util.concurrent.TimeUnit;

/** Os.Directory's rows (geng-lang docs/m6-jvm.md JV23). */
public final class Directory {
  private Directory() {}

  private static final LinkOption[] NOFOLLOW = {LinkOption.NOFOLLOW_LINKS};

  public static Task create(byte[] name) { return Row.now(() -> Files.createDirectory(Row.path(name))); }

  private static void makePrivate(Path path) throws IOException {
    if (Row.WINDOWS) Files.createDirectory(path);
    else Files.createDirectory(path, PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rwx------")));
  }
  public static Task createPrivate(byte[] name) { return Row.now(() -> { makePrivate(Row.path(name)); return null; }); }

  /** Each directory on the way that is not there, and the last, which may be there if it is a directory. */
  public static Task createAll(byte[] name) {
    return Row.now(() -> {
      Path path = Row.path(name), root = path.getRoot();
      int n = path.getNameCount();
      for (int k = 1; k <= n; k++) {
        Path part = path.subpath(0, k);
        if (root != null) part = root.resolve(part);
        try { Files.createDirectory(part); } catch (FileAlreadyExistsException e) { if (k == n && !Files.isDirectory(part)) throw e; }
      }
      return null;
    });
  }

  /** Each name, in the order of its bytes, and last their kinds, a byte each. */
  public static Task list(byte[] name) {
    return Row.now(() -> {
      record Entry(byte[] name, byte kind) {}
      List<Entry> all = new ArrayList<>();
      try (DirectoryStream<Path> in = Files.newDirectoryStream(Row.path(name))) {
        for (Path each : in) {
          BasicFileAttributes is = null;
          // One that has gone since, or cannot be asked about, was still listed.
          try { is = Row.at(each, NOFOLLOW); } catch (IOException e) { /* Other */ }
          all.add(new Entry(Row.bytes(each.getFileName()), (byte) (is == null ? 3 : Row.kindOf(is))));
        }
      }
      all.sort((a, b) -> Arrays.compareUnsigned(a.name, b.name));
      byte[][] answer = new byte[all.size() + 1][];
      byte[] kinds = answer[all.size()] = new byte[all.size()];
      for (int k = 0; k < kinds.length; k++) { answer[k] = all.get(k).name; kinds[k] = all.get(k).kind; }
      return answer;
    });
  }

  public static Task remove(byte[] name) {
    return Row.now(() -> {
      Path path = Row.path(name);
      BasicFileAttributes is = Row.at(path, NOFOLLOW);
      if (is != null && !is.isDirectory()) throw new Row.Failed(Row.NOT_A_DIRECTORY, "Not a directory");
      Files.delete(path);
      return null;
    });
  }

  /**
   * Everything in a directory, each removed relative to the directory it is in, held open, so that a link put
   * in a directory's place meanwhile leads nowhere (Rust's CVE-2022-21658). Where Java has no such stream, on
   * Windows, by path.
   */
  private static void empty(SecureDirectoryStream<Path> in) throws IOException {
    for (Path each : in) {
      Path name = each.getFileName();
      if (!in.getFileAttributeView(name, BasicFileAttributeView.class, NOFOLLOW).readAttributes().isDirectory()) { in.deleteFile(name); continue; }
      try (SecureDirectoryStream<Path> inside = in.newDirectoryStream(name, NOFOLLOW)) { empty(inside); }
      in.deleteDirectory(name);
    }
  }
  private static void emptyByPath(Path directory) throws IOException {
    try (DirectoryStream<Path> in = Files.newDirectoryStream(directory)) {
      for (Path each : in) {
        if (Files.isDirectory(each, NOFOLLOW)) emptyByPath(each);
        Files.delete(each);
      }
    }
  }
  public static Task removeAll(byte[] name) {
    return Row.now(() -> {
      Path path = Row.named(name);
      BasicFileAttributes is = Files.readAttributes(path, BasicFileAttributes.class, NOFOLLOW);
      if (Row.ends(name) && !is.isDirectory()) throw new Row.Failed(Row.NOT_A_DIRECTORY, "Not a directory");
      if (is.isDirectory()) {
        Path last = path.getFileName(), parent = path.getParent();
        boolean plain = last != null && !last.toString().equals("..") && !last.toString().equals(".");
        try (DirectoryStream<Path> above = Files.newDirectoryStream(!plain ? path : parent == null ? Paths.get("") : parent)) {
          if (!(above instanceof SecureDirectoryStream<Path> held)) emptyByPath(path);
          else if (!plain) empty(held);
          else try (SecureDirectoryStream<Path> inside = held.newDirectoryStream(last, NOFOLLOW)) { empty(inside); }
        }
      }
      Files.delete(path);
      return null;
    });
  }

  /** TMPDIR's on Linux, and /tmp, as native has it; Java's own property is not TMPDIR. */
  private static byte[] temp() {
    if (Row.WINDOWS) return System.getProperty("java.io.tmpdir").getBytes(java.nio.charset.StandardCharsets.UTF_8);
    byte[] dir = Env.variable("TMPDIR");
    return dir == null ? new byte[] {'/', 't', 'm', 'p'} : dir;
  }
  public static Task temporary() { return Row.now(Directory::temp); }

  private static final String LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
  public static Task makeTemporary(byte[] prefix) {
    return Row.now(() -> {
      for (byte b : prefix) {
        if (b == 0) throw new Row.Failed(Row.INVALID_PATH, "the path holds a NUL byte");
        if (b == '/' || Row.WINDOWS && (b == '\\' || b == ':')) throw new Row.Failed(Row.INVALID_PATH, "the prefix holds a separator, so the directory would not be in the temporary directory");
      }
      byte[] dir = temp();
      byte[] whole = Arrays.copyOf(dir, dir.length + 1 + prefix.length + 6);
      whole[dir.length] = '/';
      System.arraycopy(prefix, 0, whole, dir.length + 1, prefix.length);
      SecureRandom random = new SecureRandom();
      for (int tries = 0;; tries++) {
        for (int k = whole.length - 6; k < whole.length; k++) whole[k] = (byte) LETTERS.charAt(random.nextInt(LETTERS.length()));
        try { makePrivate(Row.path(whole)); return whole; } catch (FileAlreadyExistsException e) { if (tries == 1000) throw e; }
      }
    });
  }

  // WATCHING

  private static final int ADDED = 0, REMOVED = 1, CHANGED = 2, LOST = 3, GONE = 4;

  /** A directory's WatchService, which a thread waits on. */
  private static final class Watcher {
    final WatchService service; final Task.Source into; final Fn build; final Task.Post post = new Task.Post();
    boolean stopped;
    Watcher(WatchService service, Task.Source into, Fn build) { this.service = service; this.into = into; this.build = build; }
    void stop() {
      if (stopped) return;
      stopped = true;
      post.close();
      try { service.close(); } catch (IOException e) { /* it is given up */ }
    }
    void say(int kind, byte[] name) {
      byte[] all = new byte[name.length + 1];
      all[0] = (byte) kind;
      System.arraycopy(name, 0, all, 1, name.length);
      post.send(() -> { if (!into.emit(build.call((Object) all)) || kind == GONE) stop(); });
    }
    void tell(WatchKey key) {
      for (WatchEvent<?> e : key.pollEvents()) {
        if (e.kind() == StandardWatchEventKinds.OVERFLOW) { say(LOST, new byte[0]); continue; }
        int kind = e.kind() == StandardWatchEventKinds.ENTRY_CREATE ? ADDED : e.kind() == StandardWatchEventKinds.ENTRY_DELETE ? REMOVED : CHANGED;
        say(kind, Row.bytes((Path) e.context()));
      }
    }
    /** Java says a directory was removed and not that it was moved away, so each second its path is asked what is there. */
    void watch(Path path, Object key) {
      try {
        for (;;) {
          WatchKey got = service.poll(1, TimeUnit.SECONDS);
          if (got != null) {
            tell(got);
            // What came between the two is still the key's, and the directory's own end is no event.
            if (!got.reset()) { tell(got); break; }
          } else {
            BasicFileAttributes is = Row.at(path);
            if (is == null || !Objects.equals(is.fileKey(), key)) {
              WatchKey last = service.poll();
              if (last != null) tell(last);
              break;
            }
          }
        }
        say(GONE, new byte[0]);
      } catch (ClosedWatchServiceException e) {
        // Stopped.
      } catch (IOException | InterruptedException e) {
        say(GONE, new byte[0]);
      }
      post.done();
    }
  }

  public static Task watch(byte[] name, Task.Source into, Fn build) {
    return Row.now(() -> {
      Path path = Row.path(name);
      BasicFileAttributes is = Files.readAttributes(path, BasicFileAttributes.class);
      if (!is.isDirectory()) throw new Row.Failed(Row.NOT_A_DIRECTORY, "Not a directory");
      WatchService service = path.getFileSystem().newWatchService();
      try {
        path.register(service, StandardWatchEventKinds.ENTRY_CREATE, StandardWatchEventKinds.ENTRY_DELETE, StandardWatchEventKinds.ENTRY_MODIFY);
      } catch (IOException e) {
        service.close();
        throw e;
      }
      Watcher it = new Watcher(service, into, build);
      Thread t = new Thread(() -> it.watch(path, is.fileKey()), "geng-watch");
      t.setDaemon(true);
      t.start();
      return it;
    });
  }
  public static Task unwatch(Object watcher) { return Row.now(() -> { ((Watcher) watcher).stop(); return null; }); }
}
