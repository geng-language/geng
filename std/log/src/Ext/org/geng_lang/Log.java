package org.geng_lang;

import geng.Task;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

/**
 * Log's externs on the JVM (geng-lang docs/m6-jvm.md JV20): JavaScript's line on standard error (D441), since
 * a program run from a terminal has no logging framework to hand a report to.
 *
 * The threshold is notice, OTP's default, unless GENG_LOG_LEVEL names another level, read at the first line;
 * setLevel moves it. A line is its time in UTC, its level, its message and its fields, which the Geng side
 * renders only for a line enabled says is kept; the fields' Handle is the BEAM's and is not read here.
 */
public final class Log {
  private Log() {}

  private static final List<String> LEVELS = Arrays.asList("emergency", "alert", "critical", "error", "warning", "notice", "info", "debug");
  private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("uuuu-MM-dd'T'HH:mm:ss.SSS'Z'", Locale.ROOT).withZone(ZoneOffset.UTC);
  private static int threshold = -1;

  private static int current() {
    if (threshold < 0) {
      String env = System.getenv("GENG_LOG_LEVEL");
      int named = env == null ? -1 : LEVELS.indexOf(env.toLowerCase(Locale.ROOT));
      threshold = named >= 0 ? named : LEVELS.indexOf("notice");
    }
    return threshold;
  }

  public static Task enabled(String level) {
    return Task.binding(wait -> { int rank = LEVELS.indexOf(level); wait.succeed(rank >= 0 && rank <= current()); return null; });
  }

  public static Task log(String level, String message, Object fields, String[] rendered) {
    return Task.binding(wait -> {
      StringBuilder line = new StringBuilder(TIME.format(Instant.now())).append(' ').append(level).append(' ');
      // The message's control characters escaped, as Log.js does, so that it cannot start a line of its own.
      for (int k = 0; k < message.length(); k++) {
        char c = message.charAt(k);
        if (c == '\n') line.append("\\n");
        else if (c == '\r') line.append("\\r");
        else if (c == '\t') line.append("\\t");
        else if (c < 0x20 || c == 0x7f) line.append(String.format("\\x%02x", (int) c));
        else line.append(c);
      }
      for (String field : rendered) line.append(' ').append(field);
      byte[] out = line.append('\n').toString().getBytes(StandardCharsets.UTF_8);
      System.err.write(out, 0, out.length);
      System.err.flush();
      wait.succeed(null);
      return null;
    });
  }

  public static Task setLevel(String level) {
    return Task.binding(wait -> { int rank = LEVELS.indexOf(level); if (rank >= 0) threshold = rank; wait.succeed(null); return null; });
  }
}
