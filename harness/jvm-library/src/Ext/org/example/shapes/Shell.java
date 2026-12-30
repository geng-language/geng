package org.example.shapes;

/** The library's own Java, which calls it: what a host would load by name. */
public final class Shell implements org.example.host.Plugin {
  @Override public int run(int n) { return both(n, n); }
  public static int both(int a, int b) { return Library.add(a, b) + Library.answer(); }
}
