package org.geng_lang.os;

import geng.Fn;
import geng.Task;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Os.Signal's rows (geng-lang docs/m6-jvm.md JV26), over sun.misc.Signal, which is all Java has and which
 * every JDK does have, in jdk.unsupported. Java runs a handler on a thread of its own, and it does no more
 * than post the signal's number. It is called by reflection, since javac warns of every use of its name and
has no way to be told not to.
 */
public final class Signals {
  private Signals() {}

  private static final class Listener {
    final int set; final Task.Source into; final Fn build;
    Listener(int set, Task.Source into, Fn build) { this.set = set; this.into = into; this.build = build; }
  }
  private static final List<Listener> listeners = new ArrayList<>();
  /** The signals somebody listens for, by number, and what each did before. */
  private static final Map<Integer, Object> taken = new HashMap<>();
  /** While anything listens: a wait, as native's descriptor is. */
  private static Task.Post post;

  /** Os.Signal.number's, by the names Java knows. */
  private static final Map<Integer, String> NAMES = Map.of(1, "HUP", 2, "INT", 3, "QUIT", 15, "TERM", 10, "USR1", 12, "USR2", 28, "WINCH", 20, "TSTP", 18, "CONT");

  /** Signal.handle: what is done for a signal from now on, and answers what was. */
  private static Object handle(int number, Object handler) {
    try {
      Class<?> signal = Class.forName("sun.misc.Signal"), handles = Class.forName("sun.misc.SignalHandler");
      Method handle = signal.getMethod("handle", signal, handles);
      return handle.invoke(null, signal.getConstructor(String.class).newInstance(NAMES.get(number)), handler);
    } catch (InvocationTargetException e) {
      if (e.getCause() instanceof IllegalArgumentException) throw (IllegalArgumentException) e.getCause();
      throw new IllegalStateException(e.getCause());
    } catch (ReflectiveOperationException e) {
      throw new IllegalArgumentException(e);
    }
  }
  /** A SignalHandler, whose own method is handle. A proxy is asked for Object's too. */
  private static Object handler(Runnable run) throws ClassNotFoundException {
    return Proxy.newProxyInstance(Signals.class.getClassLoader(), new Class<?>[] {Class.forName("sun.misc.SignalHandler")}, (self, method, arguments) -> {
      switch (method.getName()) {
        case "handle": run.run(); return null;
        case "equals": return self == arguments[0];
        case "hashCode": return System.identityHashCode(self);
        default: return "os's signals";
      }
    });
  }

  private static void deliver(int number) {
    for (Listener each : new ArrayList<>(listeners))
      if ((each.set & 1 << number) != 0 && !each.into.emit(each.build.call((Object) number))) listeners.remove(each);
    giveBack();
  }

  /** What a signal nobody listens for did, it does again. */
  private static void giveBack() {
    int wanted = 0;
    for (Listener each : listeners) wanted |= each.set;
    int still = wanted;
    taken.entrySet().removeIf(each -> {
      if ((still & 1 << each.getKey()) != 0) return false;
      handle(each.getKey(), each.getValue());
      return true;
    });
    if (taken.isEmpty() && post != null) { post.close(); post = null; }
  }

  public static Task listen(int set, Task.Source into, Fn build) {
    return Row.now(() -> {
      Listener it = new Listener(set, into, build);
      if (post == null) post = new Task.Post();
      Task.Post to = post;
      for (int number : NAMES.keySet()) {
        if ((set & 1 << number) == 0 || taken.containsKey(number)) continue;
        try {
          taken.put(number, handle(number, handler(() -> to.send(() -> deliver(number)))));
        } catch (IllegalArgumentException | ClassNotFoundException e) {
          giveBack();
          throw new Row.Failed(Row.OTHER, "Java does not let a program listen for SIG" + NAMES.get(number) + " here");
        }
      }
      listeners.add(it);
      giveBack();
      return it;
    });
  }
  public static Task stop(Object listener) {
    return Row.now(() -> { if (listeners.remove((Listener) listener)) giveBack(); return null; });
  }
}
