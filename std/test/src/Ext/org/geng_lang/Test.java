package org.geng_lang;

import geng.Crash;
import geng.Fn;

/**
 * Test.Runner.runThunkWith on the JVM (geng-lang docs/m6-jvm.md JV20): a crash in the thunk, a Debug.todo or
 * the stack exhausted, is answered as the error, which the runner makes the test's failure, instead of ending
 * the run. The two callbacks build the Result, as on the other targets.
 */
public final class Test {
  private Test() {}

  public static Object runThunkWith(Fn ok, Fn err, Fn thunk, Object arg) {
    Object value;
    try {
      value = thunk.call(arg);
    } catch (Crash e) {
      return err.call(e.getMessage());
    } catch (StackOverflowError e) {
      return err.call("stack exhausted: the program recursed deeper than its 1 GiB stack");
    }
    return ok.call(value);
  }
}
