package geng.api;

/**
 * What a call into a library of Geng's throws when Geng stopped (docs/m6-jvm.md JV28): a crash, a value that is
 * not of the type it was given as, or a stack or a heap run out. The library goes on, and the next call is as any.
 */
public class GengException extends RuntimeException {
  private static final long serialVersionUID = 1;

  public GengException(String message) { super(message); }
  public GengException(String message, Throwable cause) { super(message, cause); }
}
