# V104 DispatchCPU

Actual issue in V27's native import dispatcher: the fast path requires g_trace_until_ns to be zero. The debug command writes a deadline but does not reset it. After the deadline passes, calls can continue taking the slow path, copying Slot strings under SlotMutex and checking the clock. V104 atomically clears expired deadlines and preserves a concurrently rearmed different deadline. Active tracing, environment tracing, profiling and unresolved-import diagnostics remain. This is most relevant after a debug trace; no such issue if the deadline was never set.

Normal native indirect import calls now reuse the validated arena offset instead of calling InImportArea and then reloading and validating the base again in DispatchImport. The thunk base is permanent after its initial release publication in V27. Slot alignment, acquire handler loads, null-handler diagnostics, TLS context save/restore and unresolved-target fallback remain. No changes to emulated instructions, graphics, FPS or scheduling. The internal offset API must be called only with the result of ImportOffset for the same target.

Actual local x86-64 execution: g++ -std=c++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -no-pie: 100000 randomized import range decisions, 100000 deadline states, 100000 repeated expired trace checks, and a simulated concurrent deadline rearm passed. Once the expired deadline was cleared, the repeated checks needed zero additional clock calls. These are isolated helper tests, not game benchmarks. Full cumulative host/renderer integration and ARM64 build are not yet tested. CI deliberately skipped per quota. No measured total CPU reduction.

Build retry requested: trigger cumulative V104 ARM64 workflow on the performance branch.

Retry cumulative build after billing update.
