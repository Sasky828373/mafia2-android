#!/usr/bin/env python3
from pathlib import Path
import runpy
import subprocess
import tempfile
import os
ROOT=Path(__file__).resolve().parents[1]
assignment=runpy.run_path(str(ROOT/"native-v117/apply.py"))["assignment"]
fixture="""#include <cassert>
namespace m2v117 { constexpr bool quiet=QUIET; }
struct Device {
    bool compositorScaling = false, detailedDrawTiming = false, sustainDiagnostics = false;
    void configure(bool requested) {
        sustainDiagnostics = requested;
        detailedDrawTiming = requested;
    }
};
int main(){
    Device d;
    d.configure(true);
    assert(d.sustainDiagnostics == !m2v117::quiet);
    assert(d.detailedDrawTiming == !m2v117::quiet);
    assert(!d.compositorScaling);
}
"""
for name in ("sustainDiagnostics","detailedDrawTiming"):
    fixture=assignment(fixture,name)
assert "bool compositorScaling = false, detailedDrawTiming = false, sustainDiagnostics = false;" in fixture
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/"test.cpp"
    for quiet in ("true","false"):
        p.write_text(fixture.replace("QUIET",quiet))
        binary=Path(tmp)/"test"
        subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-Wall","-Wextra","-Werror",str(p),"-o",str(binary)],check=True)
        subprocess.run([str(binary)],check=True)
print("V118: grouped declarations and both diagnostic policies compile and run")
