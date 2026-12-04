#!/usr/bin/env python3
"""Exercise the actual V117 and V120 transformations together."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import os
ROOT=Path(__file__).resolve().parents[1]
gate=runpy.run_path(str(ROOT/"native-v117/apply.py"))["gate_calls"]
patch=runpy.run_path(str(ROOT/"native-v120/apply.py"))["imports"]
fixture=r'''
#include <cassert>
#include <atomic>
#include <cstdint>
#include <chrono>
#include <cstdlib>
#include "native-v117/quiet.hpp"
#include "native-v120/dispatch.hpp"
unsigned reads=0, traces=0;
struct Mode {
    int value=-1;
    int load(std::memory_order) {++reads;return value;}
    void store(int v,std::memory_order){value=v;}
} g_import_slow;
struct Deadline {
    uint64_t load(std::memory_order){++traces;return 0;}
} g_trace_until_ns;
namespace m2v104 {
template<class T,class Now> bool traceActive(T& d,Now){return d.load(std::memory_order_relaxed)!=0;}
}
bool ImportProfiling(){return false;}
int dispatch(bool valid) {
    int slow = g_import_slow.load(std::memory_order_relaxed);
    if (__builtin_expect(slow < 0, 0)) {
        slow = (getenv("MAFIA2RE_TRACE_IMPORTS") || ImportProfiling()) ? 1 : 0;
        g_import_slow.store(slow, std::memory_order_relaxed);
    }
    if (__builtin_expect(!slow && !m2v104::traceActive(g_trace_until_ns,[]{
            return uint64_t(std::chrono::steady_clock::now().time_since_epoch().count());
        }), 1)) {
        if(valid)return 1;
    }
    if (uint64_t until = g_trace_until_ns.load(std::memory_order_relaxed);
        until != 0) return 2;
    return 3;
}
int main(){
    unsetenv("MAFIA2RE_TRACE_IMPORTS");
    assert(dispatch(true)==1);
    assert(dispatch(false)==3);
    if constexpr(m2v117::quiet) assert(reads==0&&traces==0);
    else assert(reads==2&&traces==3);
}
'''
patched=patch(gate(fixture))
assert patched.count("m2v120::diagnosticMode")==1
assert patched.count("m2v120::fastAllowed")==1
assert 'm2v117::quiet ? 0 : g_trace_until_ns.load' in patched
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/"test.cpp"
    p.write_text(patched)
    binary=Path(tmp)/"test"
    for extra in ([],["-DM2V117_TEST_QUIET"]):
        subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-O2","-Wall","-Wextra","-Werror","-I",str(ROOT),*extra,str(p),"-o",str(binary)],check=True)
        subprocess.run([str(binary)],check=True)
print("V121: actual V117 -> V120 import patch compiles and executes in quiet and desktop modes")
