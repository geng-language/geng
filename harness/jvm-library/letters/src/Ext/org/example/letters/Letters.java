package org.example.letters;

import geng.Fn;
import java.util.ArrayList;
import java.util.List;

/** Names the runtime's classes, generic types of its own, and a class by its own name's text, which is not moved. */
public final class Letters {
  private Letters() {}

  static final class Tally<T extends Fn> {
    final List<Tally<T>> of = new ArrayList<>();
    int n;
  }

  public static String mapped(Fn f, String text) {
    StringBuilder b = new StringBuilder();
    for (int k = 0; k < text.length(); k++) b.append((char) (int) (Integer) f.call((int) text.charAt(k)));
    return b.toString();
  }

  public static int counted(String text) {
    Tally<Fn> all = new Tally<>();
    for (int k = 0; k < text.length(); k++) { all.of.add(new Tally<>()); all.of.forEach(t -> t.n++); }
    return all.of.isEmpty() ? 0 : all.of.get(0).n;
  }
}
