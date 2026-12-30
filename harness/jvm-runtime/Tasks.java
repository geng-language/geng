package geng;

import java.util.ArrayList;
import java.util.List;

/**
 * The scheduler's rules that a corpus case holds only through a row of its own, which a program here
 * cannot have yet (docs/m6-jvm.md JV15): what a wait does with an answer that comes twice or too late,
 * and with its cancel (docs/m1b-bracket.md E18.4, E18.5), and a kill at a bracket's edges (E19, E20).
 */
final class Tasks {
  static final List<String> said = new ArrayList<>();

  static Fn fn(java.util.function.Function<Object, Object> f) {
    return new Fn(1) {
      @Override public Object applyBoxed(Object[] args) { return f.apply(args[0]); }
      @Override protected Fn hold(Object[] held) { throw new AssertionError(); }
    };
  }
  static Task then(Task t, java.util.function.Function<Object, Task> f) { return Task.andThen(fn(f::apply), t); }
  static Task say(String s) { return Task.binding(w -> { said.add(s); w.succeed(Task.UNIT); return null; }); }
  static Task sleep(double ms) { return (Task) Core.processSleep(ms); }
  static Task seq(Task... all) { Task t = all[0]; for (int k = 1; k < all.length; k++) { Task next = all[k]; t = then(t, v -> next); } return t; }
  static Object tasks(Task... all) { return Arr.made(java.util.Arrays.copyOf(all, all.length, Object[].class)); }

  static void check(String what, Task main, int status, String... want) {
    said.clear();
    int got = Task.run(main);
    if (got != status || !said.equals(List.of(want))) throw new AssertionError(what + ": " + got + " " + said + ", not " + status + " " + List.of(want));
  }

  public static void main(String[] args) {
    Task.Wait[] kept = new Task.Wait[1];
    Task park = Task.binding(w -> { kept[0] = w; return null; });
    Task wake = Task.binding(w -> { kept[0].succeed(Task.UNIT); w.succeed(Task.UNIT); return null; });

    check("a wait answered from elsewhere", then(Task.spawning(seq(park, say("woken"))), p -> seq(wake, sleep(1), say("end"))), 0, "woken", "end");
    check("a late answer to a killed wait", then(Task.spawning(seq(park, say("ran on"))), p -> seq(Task.killing(p), wake, sleep(1), say("end"))), 0, "end");
    check("a second answer", then(Task.spawning(seq(park, say("woken"), sleep(2), say("slept"))), p -> seq(wake, wake, sleep(6), say("end"))), 0, "woken", "slept", "end");
    check("two answers at once", then(Task.binding(w -> { w.succeed("first"); w.succeed("second"); w.fail("third"); return null; }), v -> say((String) v)), 0, "first");
    check("a cancel of what answered at once",
      then(Task.spawning(seq(Task.binding(w -> { w.succeed(Task.UNIT); return () -> { said.add("cancelled"); return null; }; }), sleep(50))), p -> seq(sleep(1), Task.killing(p), say("end"))), 0, "end");
    check("a cancel's own task is waited for",
      then(Task.spawning(Task.binding(w -> () -> { said.add("cancelled"); return seq(sleep(2), say("cleaned up")); })), p -> seq(Task.killing(p), say("end"))), 0, "cancelled", "cleaned up", "end");
    Task held = Task.bracket(say("acquired"), fn(v -> seq(sleep(1), say("released"))), fn(v -> park));
    check("a release runs once", then(Task.spawning(held), p -> seq(sleep(1), Task.killing(p), Task.killing(p), say("end"))), 0, "acquired", "released", "end");

    // Killed between the acquisition and the body (Dnene251, m1b-bracket.md E19).
    check("a kill as the acquisition is answered", then(Task.spawning(held), p -> seq(Task.killing(p), say("end"))), 0, "acquired", "released", "end");
    Task mapped = Task.bracket(then(say("acquired"), v -> Task.succeed("it")), fn(v -> say("released " + v)), fn(v -> park));
    check("and what is pure on the way to the resource is run", then(Task.spawning(mapped), p -> seq(Task.killing(p), say("end"))), 0, "acquired", "released it", "end");
    Task twice = Task.bracket(seq(say("one"), say("two")), fn(v -> say("released")), fn(v -> park));
    check("a wait on the way is not begun", then(Task.spawning(twice), p -> seq(Task.killing(p), say("end"))), 0, "one", "end");
    Task fails = Task.bracket(then(say("tried"), v -> Task.fail("no")), fn(v -> say("released")), fn(v -> park));
    check("a failure acquires nothing", then(Task.spawning(fails), p -> seq(Task.killing(p), say("end"))), 0, "tried", "end");
    Task inner = Task.bracket(Task.succeed("lock"), fn(v -> say("unlocked")), fn(v -> say("opened")));
    check("a bracket passed on the way releases first",
      then(Task.spawning(Task.bracket(inner, fn(v -> say("closed")), fn(v -> park))), p -> seq(Task.killing(p), say("end"))), 0, "opened", "unlocked", "closed", "end");

    // Killed inside a release handler (Dnene252, E20).
    Task slow = Task.bracket(say("acquired"), fn(v -> seq(say("releasing"), sleep(4), say("released"))), fn(v -> Task.succeed(Task.UNIT)));
    check("a handler begun runs to its end", then(Task.spawning(seq(slow, say("ran on"))), p -> seq(sleep(1), Task.killing(p), say("end"))), 0, "acquired", "releasing", "released", "end");
    check("and every kill waits for it",
      then(Task.spawning(slow), p -> then(Task.concurrent(tasks(seq(sleep(1), Task.killing(p), say("k1")), seq(sleep(2), Task.killing(p), say("k2"))), "U"), v -> say("end"))), 0, "acquired", "releasing", "released", "k1", "k2", "end");
    check("and the bracket around it releases after",
      then(Task.spawning(Task.bracket(say("outer"), fn(v -> say("outer released")), fn(v -> seq(slow, say("ran on"))))), p -> seq(sleep(1), Task.killing(p), say("end"))), 0,
      "outer", "acquired", "releasing", "released", "outer released", "end");
    Object[] self = new Object[1];
    Task suicide = Task.bracket(sleep(1), fn(v -> seq(then(Task.succeed(0), u -> Task.killing(self[0])), say("handler's end"))), fn(v -> Task.succeed(Task.UNIT)));
    check("a handler that kills its own process", then(Task.spawning(seq(suicide, say("ran on"))), p -> { self[0] = p; return seq(sleep(4), say("end")); }), 0, "handler's end", "end");

    check("a scope waits for what it cancels", Task.onError(fn(e -> say((String) e)), then(Task.concurrent(tasks(held, seq(sleep(1), Task.fail("failed"))), "P"), v -> say("no"))), 0, "acquired", "released", "failed");
    check("a race's timeout", then(Task.race(seq(sleep(1), Task.succeed("timeout")), tasks(held)), v -> say((String) v)), 0, "acquired", "released", "timeout");
    check("timers in order, and those due together as they were set",
      then(Task.concurrent(tasks(seq(sleep(4), say("c")), seq(sleep(2), say("b")), seq(sleep(0), say("a")), seq(sleep(0), say("a2"))), "U"), v -> say("end")), 0, "a", "a2", "b", "c", "end");
    check("a stall", seq(say("parked"), park, say("no")), 1, "parked");
    check("a stall in an endless sleep", seq(sleep(Double.POSITIVE_INFINITY), say("no")), 1);

    // Sources: what a race's loser took goes back where it was, and only a reader's own answer commits.
    Task.Source src = new Task.Source("P");
    Task next = then(Task.sourceNext(src), a -> say("read " + Arr.getP(a, 0)));
    check("an event given back is the first", seq(Task.sourceEmit(src, "a"), Task.sourceEmit(src, "b"), Task.race(Task.sourceNext(src), tasks(Task.succeed("at once"))), next, next), 0, "read a", "read b");
    check("a cancelled reader takes nothing", seq(Task.race(Task.sourceNext(src), tasks(sleep(1))), Task.sourceEmit(src, "c"), next), 0, "read c");
    check("a carried answer leaves the race around it open",
      seq(Task.sourceEmit(src, "d"), Task.race(seq(Task.race(Task.sourceNext(src), tasks()), sleep(4), say("inner")), tasks(seq(sleep(1), say("sibling")))), say("end")), 0, "sibling", "end");
    check("a reader's own answer does not",
      seq(Task.sourceEmit(src, "e"), Task.race(seq(Task.sourceNext(src), sleep(4), say("inner")), tasks(seq(sleep(1), say("sibling")))), say("end")), 0, "inner", "end");
    if (new Task.Timer(5, null).compareTo(new Task.Timer(5, null)) >= 0) throw new AssertionError("timers due together");

    // Posts (JV23): another thread's answer, after native's `harness/c-runtime/loop.c`.
    Task elsewhere = Task.binding(w -> { Task.Post post = Task.start(() -> { pause(20); return () -> w.succeed("answered"); }); return () -> { post.close(); return null; }; });
    check("another thread's answer, beside a timer", then(Task.concurrent(tasks(then(elsewhere, v -> say((String) v)), seq(sleep(2), say("timer"))), "U"), v -> say("end")), 0, "timer", "answered", "end");
    check("nothing but a thread to wait for", then(elsewhere, v -> say((String) v)), 0, "answered");
    check("a late answer to a closed post", then(Task.race(elsewhere, tasks(seq(sleep(1), Task.succeed("timeout")))), v -> seq(say((String) v), sleep(40), say("end"))), 0, "timeout", "end");
    check("a closed post is not waited for", then(Task.race(elsewhere, tasks(Task.succeed("at once"))), v -> seq(say((String) v), park)), 1, "at once");
    check("a thread that ends without its answer is a stall", Task.binding(w -> { Task.start(() -> () -> said.add("nothing")); return null; }), 1, "nothing");
    Task.Post[] quiet = new Task.Post[1];
    check("a quiet post is a stall", Task.binding(w -> { quiet[0] = new Task.Post(); quiet[0].quiet(true); return null; }), 1);
    check("and counts again when it is asked to", Task.binding(w -> { quiet[0].quiet(false); new Thread(() -> { pause(5); quiet[0].send(() -> w.succeed(Task.UNIT)); quiet[0].done(); }).start(); return null; }), 0);
    int[] turns = {0};
    check("a flood of posts does not hold a timer", Task.race(sleep(20), tasks(Task.binding(w -> { Task.Post p = new Task.Post(); Runnable[] again = new Runnable[1]; again[0] = () -> { turns[0]++; p.send(again[0]); }; p.send(again[0]); return () -> { p.close(); return null; }; }))), 0);
    if (turns[0] < 100) throw new AssertionError("the flood ran " + turns[0] + " times");
    check("many threads, each message once and in its thread's order", Task.binding(w -> {
      int[] left = {8}, due = new int[8];
      for (int t = 0; t < 8; t++) {
        int me = t;
        Task.Post p = new Task.Post();
        new Thread(() -> {
          for (int k = 0; k < 10_000; k++) { int n = k; p.send(() -> { if (due[me]++ != n) said.add("out of order"); if (n == 9_999 && --left[0] == 0) w.succeed(Task.UNIT); }); }
          p.done();
        }).start();
      }
      return null;
    }), 0);
    Task taken = Task.binding(w -> { w.succeed("it", back -> said.add("given back " + back)); return null; });
    check("a row's answer nobody reads goes back", then(Task.spawning(then(taken, v -> say("read"))), p -> seq(Task.killing(p), say("end"))), 0, "given back it", "end");
    check("one that is read does not", then(taken, v -> say("read " + v)), 0, "read it");
    try { Task.run(Task.binding(w -> { Task.start(() -> { throw new Crash("a row's fault"); }); return null; })); throw new AssertionError("a thread's fault was passed over"); }
    catch (Crash e) { if (!e.getMessage().equals("a row's fault")) throw e; }

    // A million deep either way, on this thread's ordinary stack.
    Task deep = Task.succeed(0);
    for (int k = 0; k < 1_000_000; k++) deep = Task.andThen(fn(v -> Task.succeed((Integer) v + 1)), deep);
    check("a deep chain", then(deep, v -> say("" + v)), 0, "1000000");
    check("a long loop", then(count(0), v -> say("" + v)), 0, "1000000");
    System.out.println("ok");
  }
  static void pause(int ms) { try { Thread.sleep(ms); } catch (InterruptedException e) { throw new AssertionError(e); } }
  static Task count(int n) { return n == 1_000_000 ? Task.succeed(n) : Task.andThen(fn(v -> count(n + 1)), Task.succeed(0)); }
}
