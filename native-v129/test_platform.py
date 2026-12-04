#!/usr/bin/env python3
"""Compile the actual V126 generated marker statement in both platform modes."""
from pathlib import Path
import tempfile
import subprocess
import os
ROOT=Path(__file__).resolve().parents[1]
s=(ROOT/"native-v126/apply.py").read_text()
a=s.index("#if defined(__ANDROID__)\n                    static const bool allowMixed")
b=s.index("#endif",a)+len("#endif")
snippet=s[a:b]
assert "gameMarker" in snippet and "#else" in snippet
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/"test.cpp"
    p.write_text('''
#include <cassert>
#ifdef __ANDROID__
unsigned reads=0;
bool gameMarker(const char*){++reads;return false;}
#endif
bool allow(){
'''+snippet+'''
return allowMixed;
}
int main(){
    for(unsigned i=0;i<1000;++i)assert(allow());
#ifdef __ANDROID__
    assert(reads==1);
#endif
}
''')
    for extra in ([],["-D__ANDROID__"]):
        binary=Path(tmp)/"check"
        subprocess.run([os.environ.get("CXX","c++"),"-std=c++17","-Wall","-Wextra","-Werror",*extra,str(p),"-o",str(binary)],check=True)
        subprocess.run([str(binary)],check=True)
print("V129: V126 actual generated marker statement compiles on desktop and Android-mode fixture; one Android probe")
