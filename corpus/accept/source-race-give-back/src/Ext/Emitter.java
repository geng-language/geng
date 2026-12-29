import geng.Task;

/** The host side of the case, as Emitter.js is: each row settles or emits in one call, so the scheduler sees both before either runs. */
public final class Emitter {
  private Emitter() {}

  public static Task burst(Task.Source events, String value) {
    return Task.binding(wait -> { events.emit(value); wait.succeed(null); return null; });
  }
  public static Task shut(Task.Source events) {
    return Task.binding(wait -> { events.close(); wait.succeed(null); return null; });
  }
  /** The deadline's process is woken first and the reader second. */
  public static Task failThenEmit(Task.Source events, String value) {
    return Task.binding(wait -> { wait.fail("deadline"); events.emit(value); return null; });
  }
  /** The reader is woken first and reads the event before the deadline. */
  public static Task emitThenFail(Task.Source events, String value) {
    return Task.binding(wait -> { events.emit(value); wait.fail("deadline"); return null; });
  }
}
