package org.geng_lang.os;

import geng.Task;
import java.io.IOException;
import java.net.*;
import java.nio.ByteBuffer;
import java.nio.channels.*;
import java.nio.charset.Charset;
import java.nio.file.Path;
import java.security.Security;
import java.util.*;

/**
 * Os.Net's rows (geng-lang docs/m6-jvm.md JV25), after geng_os_net.c: connections that never block, read and
 * written on the program's thread, and Poll to say when.
 */
public final class Net {
  private Net() {}

  static {
    // The system's order of a name's addresses, and its answers as they are now: Java puts IPv4 first, and
    // keeps an answer for 30 s and a failure for 10. A program with a host has the host's settings, since
    // Java reads these once.
    if (System.getProperty("java.net.preferIPv6Addresses") == null) System.setProperty("java.net.preferIPv6Addresses", "system");
    if (Security.getProperty("networkaddress.cache.ttl") == null) Security.setProperty("networkaddress.cache.ttl", "0");
    if ("10".equals(Security.getProperty("networkaddress.cache.negative.ttl"))) Security.setProperty("networkaddress.cache.negative.ttl", "0");
  }

  /** What may wait for a channel: the wait it answers, and Poll's while there is one. */
  private abstract static class Parked {
    final Task.Wait wait;
    final Set<Parked> among;
    Poll.Wait poll;
    Parked(Task.Wait wait, Set<Parked> among) { this.wait = wait; this.among = among; }
    /** Whether it is done, answered or failed; if not, it waits again. */
    abstract boolean tried() throws IOException;
    Task.Cancel begin(SelectableChannel channel, int op) {
      attempt(channel, op);
      return poll == null ? null : () -> { stop(); return null; };
    }
    private void attempt(SelectableChannel channel, int op) {
      poll = null;
      boolean done;
      try {
        done = tried();
        if (!done) { poll = Poll.when(channel, op, () -> attempt(channel, op)); among.add(this); }
      } catch (IOException e) {
        done = true;
        wait.fail(Row.failure(e).code);
      }
      if (done) among.remove(this);
    }
    void stop() { if (poll != null) poll.stop(); poll = null; among.remove(this); }
  }

  /** What waited on a channel that is closing fails first. */
  private static void giveUp(Set<Parked> among) {
    List<Parked> all = new ArrayList<>(among);
    for (Parked each : all) each.stop();
    for (Parked each : all) each.wait.fail(Row.badHandle().code);
  }

  // NAMES

  /** A family, 4 or 6, 16 bytes of address, and an IPv6 address's scope: Os.Net.entrySize. */
  private static final int ENTRY = 21, MOST = 32;

  private static Row.Failed unknown() { return new Row.Failed(Row.NOT_FOUND, "Name or service not known"); }

  /** By getaddrinfo's words, after the name. In another language than English they are not known, and a name is not found. */
  private static Row.Failed refusal(String text) {
    if (text.endsWith(": Temporary failure in name resolution")) return new Row.Failed(Row.UNREACHABLE, "Temporary failure in name resolution");
    if (text.endsWith(": System error")) return new Row.Failed(Row.OTHER, "System error");
    return unknown();
  }

  public static Task lookup(byte[] host) {
    return Task.binding(wait -> {
      Charset said = Charset.forName(System.getProperty("sun.jnu.encoding", "UTF-8"));
      String name = new String(host, said);
      for (byte b : host) if (b == 0) { wait.fail(new Row.Failed(Row.INVALID_PATH, "the path holds a NUL byte").code); return null; }
      // Java's own: "" is this machine, and an address may be in brackets. A name it would ask for with ? in it is not asked for.
      if (host.length == 0 || host[0] == '[' || !Arrays.equals(name.getBytes(said), host)) { wait.fail(unknown().code); return null; }
      Task.Post post = Task.start(() -> {
        try {
          ByteBuffer all = ByteBuffer.allocate(MOST * ENTRY);
          for (InetAddress each : InetAddress.getAllByName(name)) {
            if (!all.hasRemaining()) break;
            byte[] address = each.getAddress();
            all.put((byte) (address.length == 4 ? 4 : 6)).put(Arrays.copyOf(address, 16)).putInt(each instanceof Inet6Address ? ((Inet6Address) each).getScopeId() : 0);
          }
          byte[] entries = Arrays.copyOf(all.array(), all.position());
          return () -> wait.succeed(entries);
        } catch (UnknownHostException e) {
          int code = refusal(String.valueOf(e.getMessage())).code;
          return () -> wait.fail(code);
        }
      });
      return () -> { post.close(); return null; };
    });
  }

  private static InetSocketAddress address(byte[] entry, int port) throws IOException {
    if (entry[0] == 4) return new InetSocketAddress(InetAddress.getByAddress(Arrays.copyOfRange(entry, 1, 5)), port);
    return new InetSocketAddress(Inet6Address.getByAddress(null, Arrays.copyOfRange(entry, 1, 17), ByteBuffer.wrap(entry, 17, 4).getInt()), port);
  }
  private static ProtocolFamily family(byte[] entry) { return entry[0] == 4 ? StandardProtocolFamily.INET : StandardProtocolFamily.INET6; }
  private static IOException familyless() { return new IOException("Address family not supported by protocol"); }

  // ATTEMPTS

  /** A connect under way, which waiting on does not own: only attemptClose ends it. */
  static final class Attempt {
    final SocketChannel channel;
    boolean connected, taken;
    Row.Failed failed;
    Poll.Wait poll;
    Task.Wait wait;
    Attempt(SocketChannel channel) { this.channel = channel; }
    void ready() {
      poll = null;
      try { connected = channel.finishConnect(); } catch (IOException e) { failed = Row.failure(e); }
      answer();
    }
    void answer() {
      Task.Wait it = wait;
      wait = null;
      if (it == null) return;
      if (failed != null) it.fail(failed.code); else it.succeed(null);
    }
  }

  /** One of the address's family; Android, whose channel serves both, has no call that names one. */
  private static SocketChannel open(byte[] entry) throws IOException {
    try { return SocketChannel.open(family(entry)); } catch (NoSuchMethodError e) { return SocketChannel.open(); }
  }
  private static ServerSocketChannel openServer(byte[] entry) throws IOException {
    try { return ServerSocketChannel.open(family(entry)); } catch (NoSuchMethodError e) { return ServerSocketChannel.open(); }
  }

  public static Task attempt(byte[] entry, int port) {
    return Row.now(() -> {
      SocketChannel channel;
      try { channel = open(entry); } catch (UnsupportedOperationException e) { throw familyless(); }
      try {
        channel.configureBlocking(false);
        Attempt it = new Attempt(channel);
        it.connected = channel.connect(address(entry, port));
        if (!it.connected) {
          it.poll = Poll.when(channel, SelectionKey.OP_CONNECT, it::ready);
          // Nothing waits on it until attemptDone does.
          it.poll.post.quiet(true);
        }
        return it;
      } catch (IOException e) {
        channel.close();
        throw e;
      }
    });
  }
  public static Task attemptDone(Object attempt) {
    Attempt it = (Attempt) attempt;
    return Task.binding(wait -> {
      if (it.taken) { wait.fail(Row.badHandle().code); return null; }
      it.wait = wait;
      if (it.poll == null) { it.answer(); return null; }
      it.poll.post.quiet(false);
      return () -> { it.wait = null; if (it.poll != null) it.poll.post.quiet(true); return null; };
    });
  }
  public static Task attemptTake(Object attempt) {
    Attempt it = (Attempt) attempt;
    return Row.now(() -> {
      if (it.failed != null) throw it.failed;
      if (!it.connected || it.taken) throw new IOException("Transport endpoint is not connected");
      it.taken = true;
      return new Socket(it.channel);
    });
  }
  public static Task attemptClose(Object attempt) {
    Attempt it = (Attempt) attempt;
    return Task.binding(wait -> {
      if (it.taken || !it.channel.isOpen()) { wait.succeed(null); return null; }
      if (it.poll != null) it.poll.stop();
      it.poll = null;
      if (it.failed == null) it.failed = new Row.Failed(Row.OTHER, "Operation canceled");
      it.answer();
      closed(it.channel, wait);
      return null;
    });
  }

  private static void closed(SelectableChannel channel, Task.Wait wait) {
    try { Poll.close(channel, () -> wait.succeed(null)); } catch (IOException e) { wait.fail(Row.failure(e).code); }
  }

  public static Task connectLocal(byte[] path) {
    return Row.now(() -> {
      if (Row.WINDOWS) throw new Row.Failed(Row.OTHER, "a Unix-domain socket is not to be had on Windows");
      if (path.length == 0) throw tooLong();
      Path at = Row.path(path);
      // A connect says nothing is there only in the user's language.
      if (Row.at(at) == null) throw new Row.Failed(Row.NOT_FOUND, "No such file or directory");
      SocketAddress to;
      try { to = UnixDomainSocketAddress.of(at); } catch (IllegalArgumentException e) { throw tooLong(); }
      // Android has none.
      catch (NoClassDefFoundError e) { throw familyless(); }
      SocketChannel channel = SocketChannel.open(StandardProtocolFamily.UNIX);
      try {
        channel.configureBlocking(false);
        if (!channel.connect(to)) throw new IOException("Resource temporarily unavailable");
        return new Socket(channel);
      } catch (IOException e) {
        channel.close();
        if (String.valueOf(e.getMessage()).equals("Unix domain path too long")) throw tooLong();
        throw e;
      }
    });
  }
  private static Row.Failed tooLong() { return new Row.Failed(Row.INVALID_PATH, "File name too long"); }

  // CONNECTIONS

  static final class Socket {
    final SocketChannel channel;
    final Set<Parked> parked = new LinkedHashSet<>();
    /** What a read took and gave back (D1045), in the order it was read. */
    final TreeMap<Long, byte[]> kept = new TreeMap<>();
    long taken;
    boolean closed;
    Socket(SocketChannel channel) throws IOException {
      this.channel = channel;
      channel.configureBlocking(false);
      if (channel.getLocalAddress() instanceof InetSocketAddress) try { channel.setOption(StandardSocketOptions.TCP_NODELAY, true); } catch (IOException e) { /* a connection already gone says so when it is read */ }
    }
    void answer(Task.Wait wait, long at, byte[] piece) { wait.succeed(piece, back -> { if (!closed) kept.put(at, piece); }); }
  }

  /** The program's thread's, for every read. */
  private static final ByteBuffer INTO = ByteBuffer.allocateDirect(Handle.CHUNK);
  /** What a write is handed at a time: Java copies all it is handed, and an untaken part again. */
  private static final int PIECE = 1 << 17;

  public static Task read(Object socket) {
    Socket it = (Socket) socket;
    return Task.binding(wait -> {
      if (it.closed) { wait.fail(Row.badHandle().code); return null; }
      if (!it.kept.isEmpty()) {
        Map.Entry<Long, byte[]> first = it.kept.pollFirstEntry();
        it.answer(wait, first.getKey(), first.getValue());
        return null;
      }
      return new Parked(wait, it.parked) {
        @Override boolean tried() throws IOException {
          INTO.clear();
          int n = it.channel.read(INTO);
          if (n == 0) return false;
          byte[] piece = new byte[Math.max(n, 0)];
          INTO.flip().get(piece);
          it.answer(wait, it.taken++, piece);
          return true;
        }
      }.begin(it.channel, SelectionKey.OP_READ);
    });
  }

  /** As much of what is left as the connection takes now. */
  private static void put(SocketChannel channel, ByteBuffer left) throws IOException {
    int end = left.limit();
    try {
      while (left.position() < end) {
        left.limit(Math.min(end, left.position() + PIECE));
        channel.write(left);
        if (left.hasRemaining()) return;
      }
    } finally {
      left.limit(end);
    }
  }

  public static Task write(Object socket, byte[] bytes) {
    Socket it = (Socket) socket;
    return Task.binding(wait -> {
      if (it.closed) { wait.fail(Row.badHandle().code); return null; }
      ByteBuffer left = ByteBuffer.wrap(bytes);
      return new Parked(wait, it.parked) {
        @Override boolean tried() throws IOException {
          put(it.channel, left);
          if (left.hasRemaining()) return false;
          wait.succeed(null);
          return true;
        }
      }.begin(it.channel, SelectionKey.OP_WRITE);
    });
  }
  public static Task writeSome(Object socket, byte[] bytes) {
    Socket it = (Socket) socket;
    return Row.now(() -> {
      if (it.closed) throw Row.badHandle();
      ByteBuffer left = ByteBuffer.wrap(bytes);
      // What went before a failure went: the next write says why.
      try { put(it.channel, left); } catch (IOException e) { if (left.position() == 0) throw e; }
      return left.position();
    });
  }
  public static Task writable(Object socket) {
    Socket it = (Socket) socket;
    return Task.binding(wait -> {
      if (it.closed) { wait.fail(Row.badHandle().code); return null; }
      return new Parked(wait, it.parked) {
        private boolean asked;
        @Override boolean tried() {
          if (asked) wait.succeed(null);
          boolean ready = asked;
          asked = true;
          return ready;
        }
      }.begin(it.channel, SelectionKey.OP_WRITE);
    });
  }
  /** Java has no TCP_NOTSENT_LOWAT: a write waits for the system's own buffer, as on Windows. */
  public static Task limitUnsent(Object socket, int bytes) {
    return Row.now(() -> { if (((Socket) socket).closed) throw Row.badHandle(); return null; });
  }
  public static Task close(Object socket) {
    Socket it = (Socket) socket;
    return Task.binding(wait -> {
      if (it.closed) { wait.fail(Row.badHandle().code); return null; }
      it.closed = true;
      it.kept.clear();
      giveUp(it.parked);
      closed(it.channel, wait);
      return null;
    });
  }

  // LISTENERS

  static final class Listener {
    final ServerSocketChannel channel;
    final Set<Parked> parked = new LinkedHashSet<>();
    /** Connections an accept took and gave back. */
    final ArrayDeque<Socket> kept = new ArrayDeque<>();
    boolean closed;
    Listener(ServerSocketChannel channel) { this.channel = channel; }
    void answer(Task.Wait wait, Socket socket) {
      wait.succeed(socket, back -> {
        if (!closed) kept.add(socket);
        else try { Poll.close(socket.channel, () -> {}); } catch (IOException e) { /* nobody has it */ }
      });
    }
  }

  public static Task listen(byte[] entry, int port) {
    return Row.now(() -> {
      ServerSocketChannel channel;
      try { channel = openServer(entry); } catch (UnsupportedOperationException e) { throw familyless(); }
      try {
        // On Windows it would let another program take the port.
        if (!Row.WINDOWS) channel.setOption(StandardSocketOptions.SO_REUSEADDR, true);
        channel.bind(address(entry, port), 4096);
        channel.configureBlocking(false);
        return new Listener(channel);
      } catch (IOException e) {
        channel.close();
        throw e;
      }
    });
  }
  public static Task listenerPort(Object listener) {
    return Row.now(() -> ((InetSocketAddress) ((Listener) listener).channel.getLocalAddress()).getPort());
  }
  public static Task accept(Object listener) {
    Listener it = (Listener) listener;
    return Task.binding(wait -> {
      if (it.closed) { wait.fail(Row.badHandle().code); return null; }
      if (!it.kept.isEmpty()) { it.answer(wait, it.kept.remove()); return null; }
      return new Parked(wait, it.parked) {
        @Override boolean tried() throws IOException {
          SocketChannel one = it.channel.accept();
          if (one == null) return false;
          it.answer(wait, new Socket(one));
          return true;
        }
      }.begin(it.channel, SelectionKey.OP_ACCEPT);
    });
  }
  public static Task listenerClose(Object listener) {
    Listener it = (Listener) listener;
    return Task.binding(wait -> {
      if (it.closed) { wait.fail(Row.badHandle().code); return null; }
      it.closed = true;
      for (Socket each : it.kept) { each.closed = true; try { Poll.close(each.channel, () -> {}); } catch (IOException e) { /* nobody has it */ } }
      it.kept.clear();
      giveUp(it.parked);
      closed(it.channel, wait);
      return null;
    });
  }
}
