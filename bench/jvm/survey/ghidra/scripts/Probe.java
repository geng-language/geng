import ghidra.app.script.GhidraScript; import ghidra.framework.plugintool.*; import ghidra.util.classfinder.ClassSearcher;
/** Run after analysis: does Ghidra's class search list the plugin, and read its annotation? */
public class Probe extends GhidraScript { @Override public void run() throws Exception {
  for (Class<? extends Plugin> c : ClassSearcher.getClasses(Plugin.class)) if (c.getName().startsWith("geng.")) println("PROBE plugin found: " + c.getName() + ", package " + c.getAnnotation(PluginInfo.class).packageName() + ", class loader shared with Ghidra: " + (c.getClassLoader() == Plugin.class.getClassLoader()));
  println("PROBE java " + Runtime.version()); } }
