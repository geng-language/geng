import com.android.tools.r8.D8;
import com.android.tools.r8.D8Command;
import com.android.tools.r8.Diagnostic;
import com.android.tools.r8.DiagnosticsHandler;
import com.android.tools.r8.origin.Origin;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.stream.IntStream;

/**
 * Hands each JAR named to Android's D8 at API 26, in one process, since nearly all of what D8 takes for a
 * small JAR is Java warming up: Dex JDK JAR... prints a line for each, "ok" or what D8 said, by its place.
 */
final class Dex {
  public static void main(String[] args) {
    String[] said = new String[args.length];
    IntStream.range(1, args.length).parallel().forEach(i -> said[i] = take(args[0], Path.of(args[i])));
    for (int i = 1; i < args.length; i++) System.out.println(said[i].replace("\n", " | "));
  }

  static String take(String jdk, Path jar) {
    List<String> said = Collections.synchronizedList(new ArrayList<>());
    DiagnosticsHandler hear = new DiagnosticsHandler() {
      @Override public void error(Diagnostic d) { said.add("error: " + d.getDiagnosticMessage()); }
      @Override public void warning(Diagnostic d) { said.add("warning: " + d.getDiagnosticMessage()); }
    };
    try {
      Path out = jar.resolveSibling("dex");
      Files.createDirectories(out);
      D8.run(D8Command.parse(new String[] {"--min-api", "26", "--lib", jdk, "--output", out.toString(), jar.toString()}, Origin.unknown(), hear).build());
      if (said.isEmpty() && !Files.exists(out.resolve("classes.dex"))) said.add("no classes.dex");
    } catch (Exception e) {
      said.add(e.toString());
    }
    return said.isEmpty() ? "ok" : String.join("\n", said);
  }
}
