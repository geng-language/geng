import geng.Task;

/** The host side of D71's mailbox, as Emitter.js is: a row is handed the source and may emit into it and close it, and nothing else. */
public final class Emitter {
  private Emitter() {}

  public static Task burst(Task.Source events, String label, int count) {
    return Task.binding(wait -> { for (int i = 0; i < count; i++) events.emit(label + i); wait.succeed(null); return null; });
  }
  /** Emits after the reader has already parked on next, which is the path every real subscription takes. */
  public static Task later(Task.Source events, String value) {
    return Task.binding(wait -> { Task.after(1, () -> events.emit(value)); wait.succeed(null); return null; });
  }
  public static Task shut(Task.Source events) {
    return Task.binding(wait -> { events.close(); wait.succeed(null); return null; });
  }
  /** An event emitted after the source was closed must not reach the program. */
  public static Task afterClose(Task.Source events) {
    return Task.binding(wait -> { events.close(); events.emit("ignored"); wait.succeed(null); return null; });
  }
}
