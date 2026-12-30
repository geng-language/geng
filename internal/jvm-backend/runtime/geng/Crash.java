package geng;

/** A Geng program stopped (D19, D21): never a Geng value. */
public final class Crash extends geng.api.GengException {
  private static final long serialVersionUID = 1;

  public Crash(String message) { super(message); }
}
