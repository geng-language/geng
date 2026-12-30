import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/**
 * Many libraries of Geng's in one Java program (docs/m6-jvm.md JV28): each is `package jar out`, all are in one
 * class loader, as an application's plugins can be, and each one's `Library.output` is called from four threads at
 * once. What it answered is written to `out`, and anything that went wrong instead of it.
 */
public class Libraries {
  public static void main(String[] args) throws Exception {
    URL[] jars = new URL[args.length / 3];
    for (int k = 0; k < jars.length; k++) jars[k] = Path.of(args[3 * k + 1]).toUri().toURL();
    ExecutorService threads = Executors.newFixedThreadPool(16, run -> { Thread t = new Thread(run); t.setDaemon(true); return t; });
    try (URLClassLoader loader = new URLClassLoader(jars)) {
      List<Future<?>> all = new ArrayList<>();
      for (int k = 0; k < jars.length; k++) {
        String name = args[3 * k];
        Path out = Path.of(args[3 * k + 2]);
        List<Future<String>> four = new ArrayList<>();
        for (int j = 0; j < 4; j++) four.add(threads.submit(() -> (String) loader.loadClass(name + ".Library").getMethod("output").invoke(null)));
        String said;
        try {
          Set<String> each = new LinkedHashSet<>();
          for (Future<String> one : four) each.add(one.get());
          said = String.join("AND FROM ANOTHER THREAD\n", each);
        } catch (ExecutionException e) {
          Throwable why = e.getCause();
          said = "IT THREW " + (why instanceof java.lang.reflect.InvocationTargetException ? why.getCause() : why) + "\n";
        }
        Files.writeString(out, said);
      }
    }
  }
}
