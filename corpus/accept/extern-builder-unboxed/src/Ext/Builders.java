import geng.Fn;
import geng.Task;

/** A case's own rows handed a Geng function (D757): an Int64 crosses as a long, and a function of two is called with both at once. */
public final class Builders {
  private Builders() {}

  public static Task seven(Fn build) {
    return Task.binding(wait -> { wait.succeed(build.call(7L)); return null; });
  }
  public static Task pair(Fn build) {
    return Task.binding(wait -> { wait.succeed(build.call(3L, 4L)); return null; });
  }
}
