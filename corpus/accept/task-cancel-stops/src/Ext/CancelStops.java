import geng.Task;
import java.util.ArrayList;
import java.util.List;

/** Waits that end only when wake ends them, as CancelStops.js's do. */
public final class CancelStops {
  private CancelStops() {}

  private static List<Task.Wait> parked = new ArrayList<>();

  /** No cancel, as most task externs have none: a cancelled caller is still parked, and wake still answers it, which is dropped. */
  public static Task park(String label) {
    return Task.binding(wait -> { parked.add(wait); return null; });
  }
  /** Its cancel takes this run's wait out. */
  public static Task parkShared() {
    return Task.binding(wait -> { parked.add(wait); return () -> { parked.remove(wait); return null; }; });
  }
  /** Answers everything still parked, and how many that was. */
  public static Task wake() {
    return Task.binding(wait -> {
      List<Task.Wait> all = parked;
      parked = new ArrayList<>();
      for (Task.Wait it : all) it.succeed(null);
      wait.succeed(all.size());
      return null;
    });
  }
}
