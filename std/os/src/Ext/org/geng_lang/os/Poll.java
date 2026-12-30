package org.geng_lang.os;

import geng.Task;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.channels.*;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ConcurrentLinkedQueue;

/**
 * Waits for connections to be ready (geng-lang docs/m6-jvm.md JV25): one thread and one selector for them all,
 * as native's scheduler has one poll. It reads and writes nothing. It says a channel is ready, by a post, and
 * the program's thread does the rest.
 */
final class Poll {
  private Poll() {}

  /** One wait for one thing, OP_READ, OP_WRITE, OP_ACCEPT or OP_CONNECT, which then happens once. */
  static final class Wait {
    private final SelectableChannel channel;
    private final int op;
    private final Runnable then;
    final Task.Post post = new Task.Post();
    private Wait(SelectableChannel channel, int op, Runnable then) { this.channel = channel; this.op = op; this.then = then; }
    void stop() { post.close(); hand(() -> remove(this)); }
    private void fire() { post.send(then); post.done(); }
  }

  private static final ConcurrentLinkedQueue<Runnable> jobs = new ConcurrentLinkedQueue<>();
  private static Selector selector;
  /** Never counted: what goes wrong in the thread is said through it. */
  private static Task.Post fault;

  static Wait when(SelectableChannel channel, int op, Runnable then) throws IOException {
    if (selector == null) {
      selector = Selector.open();
      fault = new Task.Post();
      fault.quiet(true);
      Thread t = new Thread(Poll::run, "geng-poll");
      t.setDaemon(true);
      t.start();
    }
    Wait it = new Wait(channel, op, then);
    hand(() -> add(it));
    return it;
  }

  /**
   * Closes a channel, and runs then once the system has. One a selector knows is not closed until the
   * selector's next turn, and a listener's port would be taken until then.
   */
  static void close(SelectableChannel channel, Runnable then) throws IOException {
    if (selector == null || !channel.isRegistered()) { channel.close(); then.run(); return; }
    Task.Post post = new Task.Post();
    hand(() -> {
      try { channel.close(); selector.selectNow(); } catch (IOException e) { /* it is given up whatever close says */ }
      post.send(then);
      post.done();
    });
  }

  private static void hand(Runnable job) { jobs.add(job); selector.wakeup(); }

  // THE THREAD'S OWN: a key's attachment is the waits on its channel.

  @SuppressWarnings("unchecked")
  private static List<Wait> waits(SelectionKey key) { return (List<Wait>) key.attachment(); }

  private static void run() {
    try {
      for (;;) {
        selector.select();
        for (Runnable job; (job = jobs.poll()) != null;) job.run();
        for (SelectionKey key : selector.selectedKeys()) if (key.isValid()) fire(key, key.readyOps());
        selector.selectedKeys().clear();
      }
    } catch (IOException e) {
      fault.send(() -> { throw new UncheckedIOException(e); });
    } catch (RuntimeException | Error e) {
      fault.send(() -> { throw e; });
    }
  }

  private static void add(Wait it) {
    try {
      SelectionKey key = it.channel.keyFor(selector);
      if (key == null) key = it.channel.register(selector, 0, new ArrayList<Wait>());
      waits(key).add(it);
      key.interestOps(key.interestOps() | it.op);
    } catch (ClosedChannelException | CancelledKeyException e) {
      // Its close has answered whoever waited.
      it.fire();
    }
  }
  private static void remove(Wait it) {
    SelectionKey key = it.channel.keyFor(selector);
    if (key != null && key.isValid() && waits(key).remove(it)) interest(key);
  }
  private static void interest(SelectionKey key) {
    int ops = 0;
    for (Wait each : waits(key)) ops |= each.op;
    key.interestOps(ops);
  }
  private static void fire(SelectionKey key, int ready) {
    waits(key).removeIf(each -> {
      if ((each.op & ready) == 0) return false;
      each.fire();
      return true;
    });
    interest(key);
  }
}
