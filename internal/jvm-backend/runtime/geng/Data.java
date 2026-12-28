package geng;

/** A boxed custom type's value: each constructor is a generated subclass, and a match switches on the tag. */
public abstract class Data {
  public final int tag;
  protected Data(int tag) { this.tag = tag; }
}
