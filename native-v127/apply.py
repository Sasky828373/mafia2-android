#!/usr/bin/env python3
"""V127: avoid physical occlusion queries for segments with no recorded draw."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V127 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    s=p.read_text()
    # The logical query flag continues to guard batching, early tests,
    # shader selection, submission and pass closure, even before activation.
    for proof in ("if (!options.batchAdjacentIndexedDraws || queryActive",
                  "End all occlusion queries before closing a pass",
                  "if (vk.appendIndexed(program, info)) return;",
                  "--frame.queries[i]->unsubmitted;"):
        if proof not in s:raise RuntimeError("V127 missing query safety guard: "+proof)
    s=edit(s,"    bool queryActive = false;",'''    bool queryActive = false;
    std::shared_ptr<Coverage> deferredCoverage;
    void activateCoverage();''')
    a=s.index("void Renderer::beginOcclusion(")
    b=s.index("bool Renderer::canSubmitOcclusion(",a)
    block=s[a:b]
    old='''    vk.flushIndexed();
    auto& frame = *vk.current;'''
    if old not in block:raise RuntimeError("V127 begin guard changed")
    start=block.index("    auto& frame = *vk.current;")
    end=block.index("    vk.queryActive = true;",start)
    record=block[start:end]
    for proof in ("frame.queries.push_back(result);","++result->pending;",
                  "++result->unsubmitted;","vk.CmdBeginQuery("):
        if proof not in record:raise RuntimeError("V127 physical query record guard missing: "+proof)
    block=block[:start]+'''    vk.deferredCoverage = result;
    vk.queryActive = true;
    if (vk.options.graphicsReference)
        vk.activateCoverage();
''' + block[end+len("    vk.queryActive = true;\n"):]
    # Reuse the exact original Vulkan allocation, pending counters and flags.
    activation='''void Renderer::Impl::activateCoverage() {
    if (!deferredCoverage)
        return;
    auto& vk = *this;
    const auto& result = deferredCoverage;
'''+record+'''    deferredCoverage.reset();
}

'''
    block=edit(block,'''    auto& frame = *vk.current;
    vk.CmdEndQuery(frame.cmd, frame.occlusion, static_cast<std::uint32_t>(frame.queries.size() - 1));''',
           '''    if (vk.deferredCoverage) {
        // No real draw was recorded. No pending result was ever added;
        // the accumulated sample count (possibly from earlier segments)
        // is already correct.
        vk.deferredCoverage.reset();
    } else {
        auto& frame = *vk.current;
        vk.CmdEndQuery(frame.cmd, frame.occlusion, static_cast<std::uint32_t>(frame.queries.size() - 1));
    }''')
    s=s[:a]+activation+block+s[b:]
    # Verify both direct draw branches are covered. Indexed batching
    # already rejects any logical query, including a deferred one.
    a=s.index("void Renderer::draw(const Draw& info)")
    b=s.index("void Renderer::clear(",a)
    draw=s[a:b]
    if draw.count("vk.CmdDrawIndexed(")!=1 or draw.count("vk.CmdDraw(")!=1:
        raise RuntimeError("V127 draw emission paths changed")
    draw=edit(draw,"    const auto offsets = vk.bindGeometry(program, info);",
              "    const auto offsets = vk.bindGeometry(program, info);\n    if (vk.queryActive) vk.activateCoverage();")
    s=s[:a]+draw+s[b:]
    # Conservatively keep old query scoping around explicit clears too.
    # This never delays a clear or changes its accounting.
    a=s.index("void Renderer::clear(")
    b=s.index("void Renderer::Impl::activateCoverage()",a)
    clear=s[a:b]
    clear=edit(clear,"    vk.flushIndexed();",
               "    vk.flushIndexed();\n    if (vk.queryActive) vk.activateCoverage();")
    s=s[:a]+clear+s[b:]
    p.write_text(s)
    p=root/"bridge.cpp"
    p.write_text(edit(p.read_text(),"Mafia2 Vulkan V126 AspectStores","Mafia2 Vulkan V127 LazyCoverage",2))
    p=root/"tests/smoke.cpp"
    s=p.read_text()
    s=edit(s,"void verifyV125CanonicalBlend(const m2vk::VertexLayout& layout, bool validation) {",
           (HERE/"gpu_test.inc").read_text()+"\nvoid verifyV125CanonicalBlend(const m2vk::VertexLayout& layout, bool validation) {")
    s=edit(s,"    verifyV125CanonicalBlend(layout, options.validation);",
           "    verifyV125CanonicalBlend(layout, options.validation);\n    verifyV127LazyCoverage(layout, options.validation);")
    p.write_text(s)
    print("V127: no physical query/reset/readback slot for empty segments; real draw/clear activation, exact query flags and progress")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
