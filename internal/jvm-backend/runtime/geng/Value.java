package geng;

/** A value of Geng's that a library's host holds: the class of a record or a custom type is one of these. */
public abstract class Value {
  /** Never null, and never changed once it is here, so one thread may hand it to another. */
  protected final Object it;
  protected Value(Object it) { this.it = it; }
}
