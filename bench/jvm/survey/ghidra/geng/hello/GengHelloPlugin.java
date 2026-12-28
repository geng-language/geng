package geng.hello;
import ghidra.app.plugin.PluginCategoryNames; import ghidra.app.plugin.ProgramPlugin; import ghidra.framework.plugintool.*; import ghidra.framework.plugintool.util.PluginStatus;
/** A tool plugin, which only the GUI starts; the probe checks that Ghidra finds it. */
@PluginInfo(status = PluginStatus.UNSTABLE, packageName = "GengHello", category = PluginCategoryNames.EXAMPLES, shortDescription = "A probe", description = "A probe")
public class GengHelloPlugin extends ProgramPlugin { public GengHelloPlugin(PluginTool t) { super(t); } }
