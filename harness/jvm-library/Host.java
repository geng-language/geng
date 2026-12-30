import java.math.BigInteger;
import java.util.Arrays;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicReference;
import org.example.shapes.*;

/** A Java program that calls `src/Library.geng` for every kind of value (docs/m6-jvm.md JV28). It says ok, or what was not so. */
public class Host {
  static int bad = 0;
  static void is(String what, Object got, Object want) {
    if (java.util.Objects.deepEquals(got, want)) return;
    bad++;
    System.out.println(what + ": " + show(got) + ", and not " + show(want));
  }
  static String show(Object it) { return Arrays.deepToString(new Object[] {it}); }

  /** A call that throws GengException, and says so. */
  static void stops(String what, Callable<?> call, String says) {
    try { is(what, call.call(), "an exception"); }
    catch (GengException e) {
      if (!e.getMessage().contains(says)) is(what, e.getMessage(), says);
      if (Arrays.stream(e.getStackTrace()).noneMatch(f -> f.getClassName().startsWith("Host"))) is(what, "a trace without the caller", "one with it");
    }
    catch (Throwable e) { is(what, e.toString(), "a GengException"); }
  }

  static double byHand(Shape shape) {
    // No default: the compiler holds this to every constructor.
    return switch (shape) {
      case Shape.Circle c -> 3 * c.radius() * c.radius();
      case Shape.Rect r -> r.width() * r.height();
      case Shape.Empty e -> 0;
    };
  }
  static String place(Color color) {
    return switch (color) { case Red -> "r"; case Green -> "g"; case Blue -> "b"; };
  }

  public static void main(String[] args) throws Exception {
    is("add", Library.add(40, 2), 42);
    is("answer", Library.answer(), 42);
    is("table", Library.table(), new int[] {1, 2, 3, 4, 5});
    Library.table()[0] = 99;
    is("table written to", Library.table(), new int[] {1, 2, 3, 4, 5});
    is("int_", Library.int_(7), 7);
    is("ratio", Library.ratio(1.5f), 2.25f);
    is("longs", Library.longs(1L << 40, -1), (1L << 40) + 0xFFFFFFFFL);
    is("small", Library.small(-1, 200, -300, 60000), 60000);
    is("big", Library.big(new BigInteger("100000000000000000000")), new BigInteger("10000000000000000000000000000000000000000"));
    is("letter", Library.letter(0x1F600), "\uD83D\uDE00");
    is("longest", ((Maybe_String.Just) Library.longest(new String[] {"a", "ccc", "bb"})).value(), "ccc");
    is("longest of none", Library.longest(new String[0]) instanceof Maybe_String.Nothing, true);
    is("words", Library.words("a b  c"), new String[] {"a", "b", "c"});
    is("flags", Library.flags(new boolean[] {true, false}), new boolean[] {false, true});
    is("floats", Library.floats(new double[] {1.5, 2}), 3.5);
    is("reversed", Library.reversed(new byte[] {1, 2, -3}), new byte[] {-3, 2, 1});
    is("sum", Library.sum(new int[] {1, 2, 3}), 6);
    Library.nothing(3);

    // An array handed over is the host's to write to afterwards.
    int[] mine = {1, 2, 3};
    int[] same = Library.each(n -> n, mine);
    mine[0] = 9;
    is("each kept", same, new int[] {1, 2, 3});

    // Types no export names, which only an array of another has.
    Board board = Library.board(5);
    Cell cell = board.cells()[1];
    is("a cell's", cell.at(), 6);
    is("a cell's mark", cell.mark(), Mark.Nought);
    is("a move's spot", ((Move.To) board.moves()[0]).spots()[0].row(), 5);
    is("no move", board.moves()[1] instanceof Move.Pass, true);
    is("crosses", Library.crosses(new Board(new Cell[] {new Cell(1, Mark.Cross), cell, new Cell(2, Mark.Cross)}, new Move[0])), 2);

    // Records.
    Point p = new Point(3, 4);
    is("Point", p.x() * 10 + p.y(), 34);
    is("moved", Library.moved(p, 5).x(), 8);
    is("origin", Library.origin().y(), 0);
    is("named", Library.named("héllo").size(), 5);
    is("named", Library.named("héllo").name(), "héllo");

    // Custom types.
    is("area", Library.area(new Shape.Circle(p, 2)), 12.0);
    is("area", Library.area(new Shape.Rect(p, 2, 5)), 10.0);
    is("area", Library.area(new Shape.Empty()), 0.0);
    is("byHand", byHand(new Shape.Rect(p, 2, 5)), 10.0);
    is("corner", new Shape.Rect(p, 2, 5).corner().y(), 4);
    is("Wrapped", new Wrapped("it").value() + Library.unwrap(new Wrapped("so")), "itso");
    is("depth", Library.depth(Library.leaves(30)), 31);
    is("left", ((Tree.Leaf) ((Tree.Node) Library.leaves(1)).left()).value(), 7);
    is("nested", Library.nested(new Maybe_Maybe_Int.Just(new Maybe_Int.Just(5))), 5);
    is("nested", Library.nested(new Maybe_Maybe_Int.Just(new Maybe_Int.Nothing())), -1);
    is("nested", Library.nested(new Maybe_Maybe_Int.Nothing()), -2);
    Object split = Library.split("a=b"), not = Library.split("ab");
    is("split", split.getClass().getSimpleName() + not.getClass().getSimpleName(), "OkErr");

    // Enumerations.
    is("invert", Library.invert(Color.Red), Color.Green);
    is("values", Color.values().length + place(Color.valueOf("Blue")) + Color.Blue.ordinal(), "3b2");
    is("EnumMap", new java.util.EnumMap<Color, Integer>(java.util.Map.of(Color.Green, 1)).get(Color.Green), 1);
    is("mixed", Library.mixed(new Color[] {Color.Blue, Color.Red}, new Point[] {p}, new int[][] {{1}, {}, {2}}),
      new Color[] {Color.Red, Color.Green, Color.Red, Color.Blue, Color.Blue});

    // One the host may hold and not look into.
    Counter counter = Library.count("a", Library.count("a", Library.initial()));
    is("value", ((Maybe_Int.Just) Library.value("a", counter)).value(), 2);

    // Functions, both ways.
    is("each", Library.each(n -> n * n, new int[] {1, 2, 3}), new int[] {1, 4, 9});
    is("twice", Library.twice(n -> n * 3, 2), 18);
    is("next", Library.next(3, 4), 7);
    AtomicReference<String> seen = new AtomicReference<>("");
    is("rename", Library.rename((name, at) -> { seen.set(seen.get() + name + at.getClass().getSimpleName()); return at instanceof Maybe_Point.Just j && j.value().y() == 2 ? Color.Blue : Color.Red; }), new Color[] {Color.Red, Color.Blue});
    is("rename's", seen.get(), "aNothingbJust");
    // A function of the host's that calls the library again.
    is("again", Library.each(n -> Library.sum(new int[] {n, 1}), new int[] {1, 2}), new int[] {2, 3});

    // A package's Java, moved with the rest.
    is("shifted", Library.shifted(1, "HAL"), "IBM");
    is("letters", Library.letters("abcd"), 4);

    // The library's own Java.
    is("Shell", Shell.both(1, 2), 45);
    org.example.host.Plugin plugin = new Shell();
    is("a plugin", plugin.run(4), 50);

    // Deep, from a thread with little stack.
    is("deep", Library.deep(3_000_000), 3_000_000);

    // What stops a call and not the library.
    stops("crash", () -> Library.crash("on purpose"), "on purpose");
    stops("null", () -> Library.unwrap(null), "Library.unwrap: the caller gave null where the type says Wrapped");
    stops("null text", () -> Library.words(null), "Library.words: the caller gave null where the type says String");
    stops("null in an array", () -> Library.longest(new String[] {"a", null}), "gave null where the type says String");
    stops("null function", () -> Library.each(null, new int[1]), "gave null");
    stops("null from a function", () -> Library.rename((a, b) -> null), "gave null where the type says Color");
    stops("surrogate", () -> Library.words("\uD800"), "lone surrogate");
    stops("char", () -> Library.letter(0xD800), "Char");
    stops("null in a record", () -> new Shape.Circle(null, 1), "new Shape.Circle: the caller gave null where the type says Point");
    try { Library.each(n -> { throw new IllegalStateException("mine"); }, new int[1]); is("thrown", "nothing", "mine"); }
    catch (IllegalStateException e) { is("thrown", e.getMessage(), "mine"); }
    is("after", Library.add(1, 1), 2);

    // Several threads at once, a value none has read among what they read.
    ExecutorService many = Executors.newFixedThreadPool(16);
    CompletionService<Integer> done = new ExecutorCompletionService<>(many);
    for (int k = 0; k < 2000; k++) { int n = k; done.submit(() -> Library.add(n, Library.table().length) + Library.deep(n) - 2 * n); }
    for (int k = 0; k < 2000; k++) is("many", done.take().get(), 5);
    many.shutdown();

    // An interrupt is the host's, and is still there afterwards.
    Thread.currentThread().interrupt();
    is("interrupted", Library.add(1, 2), 3);
    is("still interrupted", Thread.interrupted(), true);

    // It uses nothing outside its own package but Java.
    try (var jar = new java.util.jar.JarFile(args[0])) {
      jar.stream().filter(e -> !e.getName().startsWith("org/example/shapes/") && !e.getName().startsWith("META-INF")).forEach(e -> is("a file", e.getName(), "one in org/example/shapes"));
    }
    if (bad == 0) System.out.println("ok");
    // No System.exit: nothing of the library's keeps this from ending.
  }
}
