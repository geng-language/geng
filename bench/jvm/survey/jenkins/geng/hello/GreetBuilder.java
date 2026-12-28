package geng.hello;
import hudson.*; import hudson.model.*; import hudson.tasks.*; import org.kohsuke.stapler.DataBoundConstructor;
/** The shell: annotations, a superclass and persisted fields, which Geng cannot say; all the work is a call. */
public class GreetBuilder extends Builder {
  private final String who;
  @DataBoundConstructor public GreetBuilder(String who) { this.who = who; }
  public String getWho() { return who; }
  @Override public boolean perform(AbstractBuild<?, ?> b, Launcher l, BuildListener out) { out.getLogger().println(Core_.greet(who)); return true; }
  @Extension public static final class D extends BuildStepDescriptor<Builder> {
    @Override public boolean isApplicable(Class<? extends AbstractProject> t) { return true; }
    @Override public String getDisplayName() { return "Geng greet"; }
  }
}
