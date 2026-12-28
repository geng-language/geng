package geng.hello;
import ghidra.app.services.*; import ghidra.app.util.importer.MessageLog; import ghidra.program.model.address.AddressSetView; import ghidra.program.model.listing.Program; import ghidra.util.Msg; import ghidra.util.task.TaskMonitor;
/** The shell: Ghidra finds it because its name ends in Analyzer. */
public class GengHelloAnalyzer extends AbstractAnalyzer {
  public GengHelloAnalyzer() { super("Geng Hello", "A probe", AnalyzerType.BYTE_ANALYZER); setDefaultEnablement(true); setPriority(AnalysisPriority.LOW_PRIORITY); }
  @Override public boolean canAnalyze(Program p) { return true; }
  @Override public boolean added(Program p, AddressSetView s, TaskMonitor m, MessageLog log) { Msg.info(this, "PROBE analyzer: " + Core_.describe(p.getName(), p.getFunctionManager().getFunctionCount())); return true; }
}
