package geng;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import java.util.PriorityQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

/**
 * A task, and the scheduler that runs one: docs/m1b-bracket.md E18 on one thread, after native's
 * geng_rt.c, whose names these are. A task's value is an Object, boxed where its shape is not P, and a
 * closure is called boxed, so no call here needs to know a shape. What is native's alone is its memory.
 *
 * A node is a value and holds nothing that changes, but for an answer's give-back; what moves is the
 * process's.
 */
public abstract class Task {
  static final Object UNIT = 0;

  // NODES

  /** What goes on from a task's value or error. */
  interface Then { Task call(Object value); }
  /** A release handler, or what a cancellation left to do. */
  interface Thunk { Task run(); }
  /** What stops a wait; it answers a task its cancellation has left to do, or null. */
  public interface Cancel { Task run(); }
  /** What a binding begins. It answers the wait now, later or never, and may answer a way to cancel. */
  public interface Start { Cancel run(Wait wait); }

  static final class Done extends Task {
    final boolean ok; final Object value;
    Done(boolean ok, Object value) { this.ok = ok; this.value = value; }
    // An answer a kill before it is read hands back (D377, D1045), once: a source's own, or a race's
    // that carries one on (Dnene122).
    boolean carried; Then giveBack; Object given;
  }
  static final class Bound extends Task { final Start start; Bound(Start start) { this.start = start; } }
  static final class AndThen extends Task {
    final boolean ok; final Then then; final Task task;
    AndThen(boolean ok, Then then, Task task) { this.ok = ok; this.then = then; this.task = task; }
  }
  /** Acquires with its task what release and use take. */
  static final class Bracketed extends Task { final Then release, use; final Task task; Bracketed(Then release, Then use, Task task) { this.release = release; this.use = use; this.task = task; } }
  static final class Context extends Task {}
  static final class With extends Task { final Object context; final Task task; With(Object context, Task task) { this.context = context; this.task = task; } }

  public static Task succeed(Object value) { return new Done(true, value); }
  public static Task fail(Object error) { return new Done(false, error); }
  public static Task binding(Start start) { return new Bound(start); }

  static Object call(Object f, Object... args) { return Fn.apply(f, args); }
  static Task andThen(Object f, Object task) { return new AndThen(true, v -> (Task) call(f, v), (Task) task); }
  static Task onError(Object f, Object task) { return new AndThen(false, e -> (Task) call(f, e), (Task) task); }
  static Task map(Object f, Object task) { return new AndThen(true, v -> succeed(call(f, v)), (Task) task); }
  /** concurrent of two, but where one is settled already (D606). */
  static Task map2(Object f, Object a, Object b) {
    if (a instanceof Done) return ((Done) a).ok ? new AndThen(true, v -> succeed(call(f, ((Done) a).value, v)), (Task) b) : (Task) a;
    if (b instanceof Done && ((Done) b).ok) return new AndThen(true, v -> succeed(call(f, v, ((Done) b).value)), (Task) a);
    return scope(new Task[] {(Task) a, (Task) b}, false, both -> call(f, both));
  }
  static Task bracket(Object acquire, Object release, Object use) {
    return new Bracketed(it -> (Task) call(release, it), it -> (Task) call(use, it), (Task) acquire);
  }

  // PROCESSES

  static final class Frame {
    static final int OK = 0, FAILED = 1, RELEASE = 2, RESTORE = 3, ACQUIRING = 4, RELEASING = 5;
    final int tag; final Then then; Thunk release; final Object context; Frame rest;
    /** An ACQUIRING's (Dnene251), whose use is its then. */
    Then releaseOf;
    /** A RELEASING's: what the process goes on with when its handler ends, and the kills waiting for that (Dnene252). */
    Done outcome; List<Wait> ending; boolean ended;
    Frame(int tag, Then then, Thunk release, Object context, Frame rest) { this.tag = tag; this.then = then; this.release = release; this.context = context; this.rest = rest; }
  }

  static final class Process {
    Task root; Frame stack; Wait wait; Cancel cancel; Object context;
    /** The reader's answer it last stepped, until it next waits, and the race it is a branch of (Dnene122). */
    Done held; Scope race;
    Process(Task root) { this.root = root; }
  }

  /** One wait of one process. Only the first answer to it counts, and none after a kill. */
  public static final class Wait {
    final Process process;
    Wait(Process process) { this.process = process; }
    public void succeed(Object value) { answer(Task.succeed(value)); }
    /** What a row took to answer with, and how it goes back if a race or a kill leaves the answer unread (D1045). */
    public void succeed(Object value, java.util.function.Consumer<Object> giveBack) {
      Done it = new Done(true, value);
      it.giveBack = given -> { giveBack.accept(given); return null; };
      it.given = value;
      answer(it);
    }
    public void fail(Object error) { answer(Task.fail(error)); }
    void answer(Task task) {
      Process p = process;
      if (p.wait != this) return;
      p.wait = null;
      p.cancel = null;
      p.root = task;
      enqueue(p);
    }
  }

  private static List<Process> queue = new ArrayList<>();
  private static boolean working;
  private static Process current;
  private static final Object NO_CONTEXT = Arr.made(new Object[0]);

  /** Run in batches, so that no process steps inside another's step (E18.3). */
  private static void enqueue(Process p) {
    queue.add(p);
    if (working) return;
    working = true;
    while (!queue.isEmpty()) {
      List<Process> batch = queue;
      queue = new ArrayList<>();
      for (Process next : batch) step(next);
    }
    working = false;
  }

  private static Process spawn(Task task) {
    Process p = new Process(task);
    p.context = current != null ? current.context : NO_CONTEXT;
    enqueue(p);
    return p;
  }

  private static void step(Process p) {
    Process outer = current;
    current = p;
    stepIn(p);
    current = outer;
  }

  private static void stepIn(Process p) {
    while (p.root != null) {
      Task root = p.root;
      if (root instanceof Done) {
        Done done = (Done) root;
        if (done.giveBack != null) {
          // Read from here on, so a kill from inside the continuation must not give it back. The process
          // holds it, for a race to carry while only pure work follows.
          Done held = new Done(true, null);
          held.giveBack = done.giveBack;
          held.given = done.given;
          p.held = held;
          done.giveBack = null;
          if (!done.carried && p.race != null) p.race.commit(p);
        }
        int want = done.ok ? Frame.OK : Frame.FAILED;
        Frame f = p.stack;
        while (f != null && f.tag != want && f.tag != Frame.RELEASE && f.tag != Frame.RELEASING && !(f.tag == Frame.ACQUIRING && done.ok)) {
          if (f.tag == Frame.RESTORE) p.context = f.context;
          f = f.rest;
        }
        if (f == null) {
          p.stack = null;
          return;
        } else if (f.tag == Frame.RELEASE) {
          p.stack = new Frame(Frame.RELEASING, null, null, p.context, f.rest);
          p.stack.outcome = done;
          p.stack.ending = new ArrayList<>();
          p.root = f.release.run();
        } else if (f.tag == Frame.RELEASING) {
          p.stack = f.rest;
          p.context = f.context;
          p.root = f.outcome;
          f.ended = true;
          for (Wait wait : f.ending) wait.succeed(UNIT);
        } else if (f.tag == Frame.ACQUIRING) {
          p.stack = new Frame(Frame.RELEASE, null, releasing(f, done.value), null, f.rest);
          p.root = f.then.call(done.value);
        } else {
          p.stack = f.rest;
          p.root = f.then.call(done.value);
        }
      } else if (root instanceof AndThen) {
        AndThen it = (AndThen) root;
        p.stack = new Frame(it.ok ? Frame.OK : Frame.FAILED, it.then, null, null, p.stack);
        p.root = it.task;
      } else if (root instanceof Bound) {
        p.held = null;
        Wait wait = new Wait(p);
        p.wait = wait;
        p.cancel = null;
        Cancel cancel = ((Bound) root).start.run(wait);
        if (p.wait == wait) p.cancel = cancel;
        return;
      } else if (root instanceof Bracketed) {
        p.stack = acquiring((Bracketed) root, p.stack);
        p.root = ((Bracketed) root).task;
      } else if (root instanceof Context) {
        p.root = succeed(p.context);
      } else {
        With it = (With) root;
        p.stack = new Frame(Frame.RESTORE, null, null, p.context, p.stack);
        p.context = it.context;
        p.root = it.task;
      }
    }
  }

  private static Frame acquiring(Bracketed it, Frame rest) {
    Frame f = new Frame(Frame.ACQUIRING, it.use, null, null, rest);
    f.releaseOf = it.release;
    return f;
  }
  private static Thunk releasing(Frame acquiring, Object resource) {
    Then release = acquiring.releaseOf;
    return () -> release.call(resource);
  }

  // CANCELLATION (E18.5)

  /** The steps one after another, as one task, or null if there are none. */
  private static Task inOrder(List<Thunk> steps) {
    if (steps.isEmpty()) return null;
    Task chain = steps.get(0).run();
    for (Thunk step : steps.subList(1, steps.size())) chain = new AndThen(true, v -> step.run(), chain);
    return chain;
  }

  private static void giveBack(Done answer) {
    Then back = answer.giveBack;
    answer.giveBack = null;
    if (back != null) back.call(answer.given);
  }

  /**
   * A process answered and not stepped since may have acquired what a bracket is to release (Dnene251, E19).
   * If it is acquiring, this runs what is pure between the answer and the resource, and adds the resource's
   * release to the steps. A wait is not begun: what needs one had not acquired. The release handlers it
   * passes are innermost, so they go first.
   */
  private static void acquired(Task root, Frame stack, Object context, List<Thunk> steps) {
    int acquiring = 0;
    for (Frame f = stack; f != null; f = f.rest) if (f.tag == Frame.ACQUIRING) acquiring++;
    while (acquiring > 0) {
      if (root instanceof Done) {
        Done done = (Done) root;
        Frame f = stack;
        stack = f.rest;
        if (f.tag == (done.ok ? Frame.OK : Frame.FAILED)) {
          root = f.then.call(done.value);
        } else if (f.tag == Frame.ACQUIRING) {
          if (done.ok) { steps.add(releasing(f, done.value)); return; }
          acquiring--;
        } else if (f.tag == Frame.RELEASE && f.release != null) {
          steps.add(f.release);
          f.release = null;
        } else if (f.tag == Frame.RESTORE) {
          context = f.context;
        }
      } else if (root instanceof AndThen) {
        AndThen it = (AndThen) root;
        stack = new Frame(it.ok ? Frame.OK : Frame.FAILED, it.then, null, null, stack);
        root = it.task;
      } else if (root instanceof Context) {
        root = succeed(context);
      } else if (root instanceof With) {
        stack = new Frame(Frame.RESTORE, null, null, context, stack);
        context = ((With) root).context;
        root = ((With) root).task;
      } else {
        return;
      }
    }
  }

  private static void releases(Frame stack, List<Thunk> steps) {
    for (Frame f = stack; f != null; f = f.rest) {
      if (f.tag == Frame.RELEASE && f.release != null) {
        steps.add(f.release);
        f.release = null;
      }
    }
  }

  /** What this cancellation has left to do, or null if it is finished. */
  static Task kill(Process p) {
    List<Thunk> steps = new ArrayList<>();
    // Inside a release handler, the outermost if one is inside another, the process runs on to its end,
    // wait and all, with nothing after it (Dnene252, E20). What was after it is done from here, from the
    // outcome the handler was run on.
    Frame found = null;
    for (Frame f = p.stack; f != null; f = f.rest) if (f.tag == Frame.RELEASING) found = f;
    if (found != null) {
      Frame handler = found, below = handler.rest;
      handler.rest = null;
      steps.add(() -> binding(wait -> {
        if (handler.ended) wait.succeed(UNIT);
        else handler.ending.add(wait);
        return null;
      }));
      acquired(handler.outcome, below, handler.context, steps);
      releases(below, steps);
      return inOrder(steps);
    }
    if (p.wait == null && p.root instanceof Done && ((Done) p.root).giveBack != null) giveBack((Done) p.root);
    else if (p.wait == null && p.root != null) acquired(p.root, p.stack, p.context, steps);
    if (p.wait != null) {
      Cancel cancel = p.cancel;
      // First, so that an answer from inside the cancel is ignored.
      p.wait = null;
      p.cancel = null;
      Task left = cancel == null ? null : cancel.run();
      if (left != null) steps.add(() -> left);
    }
    releases(p.stack, steps);
    // Only the root: a kill can come from inside a continuation this process is part-way through.
    p.root = null;
    return inOrder(steps);
  }

  static Task spawning(Object task) { return binding(wait -> { wait.succeed(spawn((Task) task)); return null; }); }

  static Task killing(Object process) {
    return binding(wait -> {
      Task left = kill((Process) process);
      if (left == null) wait.succeed(UNIT);
      // A release handler that kills its own process: it cannot wait for its own end, so the kill takes
      // effect when it gets there.
      else if (process == current) { spawn(left); wait.succeed(UNIT); }
      else spawn(new AndThen(true, v -> { wait.succeed(UNIT); return succeed(UNIT); }, left));
      return null;
    });
  }

  // SCOPES (E18.6)

  interface Combine { Object of(Object[] results); }

  static final class Scope {
    final Wait wait; final boolean race; final Combine combine;
    final Process[] children; final Object[] results;
    /** What cancelling a committed race's other branches left to do, which the settle runs. */
    Task left;
    int count; boolean settled, abandoned, committed;
    Scope(Wait wait, boolean race, Combine combine, int n) { this.wait = wait; this.race = race; this.combine = combine; children = new Process[n]; results = new Object[n]; }

    private Task cancel(Process but) {
      List<Thunk> steps = new ArrayList<>();
      Task before = left;
      left = null;
      if (before != null) steps.add(() -> before);
      for (Process child : children) {
        Task pending = child == null || child == but ? null : kill(child);
        if (pending != null) steps.add(() -> pending);
      }
      return inOrder(steps);
    }

    /** A branch has read an event, so no other may be killed later holding one it took. */
    void commit(Process winner) {
      if (committed || settled || abandoned) return;
      committed = true;
      left = cancel(winner);
    }

    void settle(Task outcome) {
      if (settled || abandoned) return;
      settled = true;
      Task pending = cancel(null);
      if (pending == null) { wait.answer(outcome); return; }
      spawn(new AndThen(true, v -> {
        if (!abandoned) wait.answer(outcome);
        // Nobody takes the answer, so what it carries goes back.
        else if (outcome instanceof Done) giveBack((Done) outcome);
        return succeed(UNIT);
      }, pending));
    }

    Task succeeded(int index, Object value) {
      Done held = current.held;
      current.held = null;
      if (race) {
        Done outcome = new Done(true, value);
        if (held != null) { outcome.carried = true; outcome.giveBack = held.giveBack; outcome.given = held.given; }
        settle(outcome);
      } else {
        results[index] = value;
        if (++count == results.length) settle(succeed(combine.of(results)));
      }
      return succeed(UNIT);
    }
  }

  private static Task scope(Task[] tasks, boolean race, Combine combine) {
    return binding(wait -> {
      Scope s = new Scope(wait, race, combine, tasks.length);
      for (int k = 0; k < tasks.length; k++) {
        int index = k;
        Task success = new AndThen(true, v -> s.succeeded(index, v), tasks[k]);
        Process child = spawn(new AndThen(false, e -> { s.settle(fail(e)); return succeed(UNIT); }, success));
        s.children[k] = child;
        if (race) child.race = s;
      }
      return () -> { s.abandoned = true; return s.cancel(null); };
    });
  }

  static Task concurrent(Object tasks, String shape) {
    int n = Arr.length(tasks);
    if (n == 0) return succeed(array(shape));
    Task[] all = new Task[n];
    for (int k = 0; k < n; k++) all[k] = (Task) Arr.getP(tasks, k);
    return scope(all, false, results -> array(shape, results));
  }

  static Task race(Object first, Object rest) {
    Task[] all = new Task[Arr.length(rest) + 1];
    all[0] = (Task) first;
    for (int k = 1; k < all.length; k++) all[k] = (Task) Arr.getP(rest, k - 1);
    return scope(all, true, null);
  }

  /** An array of boxed values as its element's shape has it. */
  static Object array(String shape, Object... values) {
    int n = values.length;
    switch (shape) {
      case "I1": { byte[] a = new byte[n]; for (int k = 0; k < n; k++) a[k] = (byte) (int) (Integer) values[k]; return Arr.made(a); }
      case "I2": { short[] a = new short[n]; for (int k = 0; k < n; k++) a[k] = (short) (int) (Integer) values[k]; return Arr.made(a); }
      case "I4": case "U": { int[] a = new int[n]; for (int k = 0; k < n; k++) a[k] = (Integer) values[k]; return Arr.made(a); }
      case "I8": { long[] a = new long[n]; for (int k = 0; k < n; k++) a[k] = (Long) values[k]; return Arr.made(a); }
      case "F4": { float[] a = new float[n]; for (int k = 0; k < n; k++) a[k] = (Float) values[k]; return Arr.made(a); }
      case "F8": { double[] a = new double[n]; for (int k = 0; k < n; k++) a[k] = (Double) values[k]; return Arr.made(a); }
      default: return Arr.made(java.util.Arrays.copyOf(values, n, Object[].class));
    }
  }

  // SOURCES (D71, E18.8)

  /** What a row emits into, on the program's own thread: another thread sends a Post one that does. */
  public static class Source {
    final String shape;
    private final ArrayDeque<Object> queue = new ArrayDeque<>();
    private Wait waiting;
    private boolean closed;
    Source(String shape) { this.shape = shape; }

    /** A reader's answer: an array of the one event, which can go back (D377). */
    private Task answer(Object value) {
      Done it = new Done(true, array(shape, value));
      it.giveBack = given -> { put(given, true); return null; };
      it.given = value;
      return it;
    }
    private void put(Object value, boolean front) {
      Wait reader = waiting;
      if (reader != null) { waiting = null; reader.answer(answer(value)); }
      else if (front) queue.addFirst(value);
      else queue.addLast(value);
    }
    /** Whether the source took it, which a closed one does not. */
    public boolean emit(Object value) {
      if (closed) return false;
      put(value, false);
      return true;
    }
    public void close() {
      closed = true;
      Wait reader = waiting;
      waiting = null;
      if (reader != null) reader.succeed(array(shape));
    }
    Cancel next(Wait wait) {
      if (!queue.isEmpty()) { wait.answer(answer(queue.removeFirst())); return null; }
      if (closed) { wait.succeed(array(shape)); return null; }
      waiting = wait;
      return () -> { waiting = null; return null; };
    }
  }

  static Task sourceNew(String shape) { return binding(wait -> { wait.succeed(new Source(shape)); return null; }); }
  static Task sourceNext(Object source) { return binding(((Source) source)::next); }
  static Task sourceClose(Object source) { return binding(wait -> { ((Source) source).close(); wait.succeed(UNIT); return null; }); }
  static Task sourceEmit(Object source, Object value) { return binding(wait -> { ((Source) source).emit(value); wait.succeed(UNIT); return null; }); }
  /** Bool's constructors by their order: True is 0. */
  static Task sourceDeliver(Object source, Object value) { return binding(wait -> { wait.succeed(((Source) source).emit(value) ? 0 : 1); return null; }); }

  // TIMERS

  public static final class Timer implements Comparable<Timer> {
    private static long orders;
    final double deadline; final long order = orders++; final Runnable fire;
    private boolean cancelled;
    Timer(double deadline, Runnable fire) { this.deadline = deadline; this.fire = fire; }
    @Override public int compareTo(Timer o) {
      int c = Double.compare(deadline, o.deadline);
      return c != 0 ? c : Long.compare(order, o.order);
    }
    public void cancel() { cancelled = true; }
  }

  private static final PriorityQueue<Timer> timers = new PriorityQueue<>();
  static double now() { return System.nanoTime() / 1e6; }
  public static Timer after(double ms, Runnable fire) {
    Timer t = new Timer(now() + Math.max(0, ms), fire);
    timers.add(t);
    return t;
  }

  // POSTS

  /**
   * How a thread that is not the program's hands the loop something to do, as native's geng_post does
   * (D897). Only the program's thread may touch a wait, a source or a process. It opens a post; any thread
   * sends it what to run, which the program's thread runs in the order sent, and is done once, after its
   * last. After a close nothing of the post's runs. One that is neither done nor closed is a wait: the
   * program has not stalled while there is one, unless it is quiet (D774).
   */
  public static final class Post {
    private boolean open = true, counted = true;
    public Post() { waits++; }
    /** From any thread. */
    public void send(Runnable run) { posted.add(() -> { if (open) run.run(); }); }
    /** From any thread: nothing more is sent. */
    public void done() { posted.add(this::close); }
    public void close() { open = false; quiet(true); }
    /** Whether the stall rule passes it over. A closed one is not counted again. */
    public void quiet(boolean quiet) {
      boolean count = open && !quiet;
      if (count != counted) waits += count ? 1 : -1;
      counted = count;
    }
  }
  private static final LinkedBlockingQueue<Runnable> posted = new LinkedBlockingQueue<>();
  private static int waits;

  /** Work a thread of its own does, since it may wait. It answers what the program's thread then does. */
  public interface Work { Runnable run(); }
  private static final java.util.concurrent.ExecutorService THREADS = java.util.concurrent.Executors.newCachedThreadPool(run -> {
    Thread t = new Thread(run, "geng-row");
    t.setDaemon(true);
    return t;
  });
  /** Starts it, and answers its post, to close if what it answers is no longer wanted. A fault in it ends the program, as one in a row does. */
  public static Post start(Work work) {
    Post post = new Post();
    THREADS.execute(() -> {
      Runnable then;
      try { then = work.run(); }
      catch (RuntimeException | Error e) { then = () -> { throw e; }; }
      post.send(then);
      post.done();
    });
    return post;
  }

  // MAIN (E18.7)

  private static boolean mainDone;

  /** Runs main to its end, and answers the program's status. */
  static int run(Task main) {
    mainDone = false;
    spawn(new AndThen(true, v -> { mainDone = true; return succeed(v); }, main));
    while (!mainDone) {
      while (!timers.isEmpty() && timers.peek().cancelled) timers.remove();
      // A turn is the first timer that is due and what was sent by then, so neither keeps the other waiting.
      double wait = timers.isEmpty() ? Double.POSITIVE_INFINITY : timers.peek().deadline - now();
      if (wait <= 0) timers.remove().fire.run();
      int sent = posted.size();
      for (int k = 0; k < sent && !mainDone; k++) posted.remove().run();
      if (mainDone || wait <= 0 || sent > 0) continue;
      if (timers.isEmpty() && waits == 0) {
        // A post's senders are done by a message of its own, so what was sent has been run.
        Core.write(2, "main cannot complete: it is waiting for an event that nothing still running can deliver\n");
        return 1;
      }
      try {
        Runnable next = timers.isEmpty() ? posted.take() : posted.poll((long) (Math.min(wait, 1e9) * 1e6), TimeUnit.NANOSECONDS);
        if (next != null) next.run();
      } catch (InterruptedException e) {
        Thread.currentThread().interrupt();
        return 1;
      }
    }
    return 0;
  }
}
