import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.io.File;
public class ExportV20Functions extends GhidraScript {
    @Override public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1) throw new IllegalArgumentException("Expected CSV path");
        File out = new File(args[0]);
        out.getParentFile().mkdirs();
        int count = 0;
        try (PrintWriter w = new PrintWriter(out, StandardCharsets.UTF_8.name())) {
            w.println("address,size,thunk,name");
            FunctionIterator it = currentProgram.getFunctionManager().getFunctions(true);
            while (it.hasNext()) {
                monitor.checkCancelled();
                Function f = it.next();
                w.printf("%08x,%d,%b,%s%n", f.getEntryPoint().getOffset(), f.getBody().getNumAddresses(), f.isThunk(), f.getName().replace(',', '_'));
                ++count;
            }
        }
        println("Exported " + count + " functions");
        if (count < 1000) throw new IllegalStateException("Unexpectedly small function list");
    }
}
