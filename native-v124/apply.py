#!/usr/bin/env python3
"""V124: allow exact load/store omission with a zero color write mask."""
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V124 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def renderer(root):
    p=root/"src/renderer.cpp"
    r=p.read_text()
    # The backend already disables blending for zero write-mask attachments.
    # Require the actual cumulative code and the write/clear guards.
    for proof in ("if (!attachment.colorWriteMask)", "attachment.blendEnable = VK_FALSE;",
                  "A draw cannot write a color attachment whose stores are omitted",
                  "A clear cannot write a color attachment whose stores are omitted"):
        if proof not in r:
            raise RuntimeError("V124 renderer safety proof missing: "+proof)
    p=root/"bridge.cpp"
    s=p.read_text()
    # V33 retains the complete color attachment. With mask zero, blending
    # cannot write any channel. All preserve, clear, query, retry, single
    # target and offscreen restrictions remain exactly the same.
    old="p.outputCount == 1 && p.outputs[0].target && !drawState.blend) {"
    new="p.outputCount == 1 && p.outputs[0].target) {"
    start=s.index("// Zero color write mask, single preserved offscreen attachment.")
    end=s.index("renderer->beginPass(p);",start)
    block=s[start:end]
    for proof in ("exactTileStores && !p.backbuffer && colorAttachments == 1",
                  "flags != 0, bool(coverage)", "p.outputs[0].keep, drawState.colorMask != 0",
                  "retry.depth != p.depthTarget || renderer->frameNumber() >= retry.retryAt",
                  "p.skipColorStoreMask |= 1u"):
        if proof not in block:
            raise RuntimeError("V124 V33 safety proof missing: "+proof)
    block=edit(block,old,new)
    s=s[:start]+block+s[end:]
    p.write_text(edit(s,"Mafia2 Vulkan V123 QuietTrace","Mafia2 Vulkan V124 MaskedStores",2))
    p=root/"tests/smoke.cpp"
    s=p.read_text()
    s=edit(s,"void verifyV48Work(const m2vk::VertexLayout& layout, bool validation) {",
           (HERE/"gpu_test.inc").read_text()+"\nvoid verifyV48Work(const m2vk::VertexLayout& layout, bool validation) {")
    s=edit(s,"    verifyV48Work(layout, options.validation);",
           "    verifyV48Work(layout, options.validation);\n    verifyV124MaskedStores(layout, options.validation);")
    p.write_text(s)
    print("V124: exact single preserved offscreen zero-mask stores eligible regardless of blend request")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer",))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
