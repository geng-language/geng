package geng;

import geng.api.GengException;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Future;
import java.util.concurrent.SynchronousQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

/**
 * A host's call into a library (docs/m6-jvm.md JV28, Dnene277): it runs on a thread of Geng's, whose stack is a
 * program's, and the host's thread waits for it. A thread is kept ten seconds for the next call, so that a library
 * nobody calls holds none, and none keeps a host from ending.
 */
public final class Host {
  private Host() {}

  private static final class Deep extends Thread {
    Deep(Runnable run) { super(null, run, "geng", 1L << 30); setDaemon(true); }
  }
  private static final ThreadPoolExecutor threads = new ThreadPoolExecutor(0, Integer.MAX_VALUE, 10, TimeUnit.SECONDS, new SynchronousQueue<>(), Deep::new);

  /** The function at its arguments, which are Geng's, boxed. */
  public static Object apply(Fn f, Object[] args) {
    // A function of the host's that Geng called may call Geng again: it is on such a thread already.
    if (Thread.currentThread() instanceof Deep) return f.applyBoxed(args);
    ClassLoader loader = Thread.currentThread().getContextClassLoader();
    Future<Object> made;
    try {
      made = threads.submit(() -> {
        Thread.currentThread().setContextClassLoader(loader);
        try { return f.applyBoxed(args); }
        finally { Thread.currentThread().setContextClassLoader(null); }
      });
    } catch (OutOfMemoryError e) {
      throw new GengException("out of memory", e);
    }
    boolean interrupted = false;
    try {
      for (;;) {
        try { return made.get(); }
        // The host's to act on once Geng, which nothing here interrupts, has answered.
        catch (InterruptedException e) { interrupted = true; }
      }
    } catch (ExecutionException e) {
      Throwable why = e.getCause();
      // A new one where the host waits, so that its trace is the host's; the cause's is Geng's.
      if (why instanceof GengException) throw new GengException(why.getMessage(), why);
      if (why instanceof StackOverflowError) throw new GengException("stack exhausted: the call recursed deeper than its 1 GiB stack", why);
      if (why instanceof OutOfMemoryError) throw new GengException("out of memory", why);
      // Whatever a function of the host's threw goes back to the host as it was.
      throw Host.<RuntimeException>same(why);
    } finally {
      if (interrupted) Thread.currentThread().interrupt();
    }
  }
  @SuppressWarnings("unchecked")
  private static <T extends Throwable> T same(Throwable why) throws T { throw (T) why; }
}
