# V104 DispatchCPU

Actual issue in V27's native import dispatcher: the fast path requires g_trace_until_ns to be zero. The debug command writes a deadline but does not reset it. After the deadline passes, calls can continue taking the slow path, copying Slot strings under SlotMutex and checking the clock. V104 atomically clears expired deadlines and preserves a concurrently rearmed different deadline. Active tracing, environment tracing, profiling and unresolved-import diagnostics remain. This is most relevant after a debug trace; no such issue if the deadline was never set.

Withdrawn (see repair note below): Normal native indirect import calls now reuse the validated arena offset instead of calling InImportArea and then reloading and validating the base again in DispatchImport. The thunk base is permanent after its initial release publication in V27. Slot alignment, acquire handler loads, null-handler diagnostics, TLS context save/restore and unresolved-target fallback remain. No changes to emulated instructions, graphics, FPS or scheduling. The internal offset API must be called only with the result of ImportOffset for the same target.

Repair note (independent review, Issue #2): the ImportOffset change in the paragraph above was written against the V27 dispatcher and is withdrawn. V36's host.patch later removed InImportArea and CallImport, made RecompDispatch and RecompDispatchSlowIC call DispatchImport once, and moved the TLS context guard into DispatchImport. After V36 the InImportArea/DispatchImport block, the CallImport function and the two InImportArea call sites that this script used to rewrite no longer exist, so the cumulative host chain would stop at the first of those edits. Every import is already classified once since V36, so only the expired-trace fix is applied. work.hpp still provides importOffset and test.cpp still checks it, but the engine does not use it. Found by static anchor screening (tools/screen_host_chain.py); not compiled with the engine and not run on a device.

CI run 47208364468 passed the V78–V104 isolated C++ preflight; full host integration stopped at V83. No device performance measurement. The ARM64 renderer stage passed in that run, but the complete APK was not linked.

Build retry requested: trigger cumulative V104 ARM64 workflow on the performance branch.

Retry cumulative build after billing update.

Build verification: cumulative V104 with independent Copilot repair, V83 integration correction and early host-chain checks.

Build verification: preserve existing V50/V52 work in V103; add independent Turnip sysmem comparison.
