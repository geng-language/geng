package geng;

/** One of a library's exports by its number, as a function: its own geng/Exports is the only class of these. */
public abstract class Entry extends Fn {
  protected final int n;
  protected Entry(int n) { super(0); this.n = n; }
  @Override protected final Fn hold(Object[] held) { throw new AssertionError(); }
}
