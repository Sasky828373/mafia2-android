#!/usr/bin/env python3
"""V50: allocation-light path normalization, one-stat exact path lookup."""
import argparse
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
def edit(p,old,new,n=1):
    s=p.read_text()
    if s.count(old)!=n:
        raise RuntimeError(f"{p}: expected {n}, found {s.count(old)}: {old[:120]}")
    p.write_text(s.replace(old,new))
def host(root):
    p=root/"src/native/kernel32.cpp"
    shutil.copyfile(HERE/"path.hpp",p.parent/"v50_path.hpp")
    edit(p,'#include <string>','#include <string>\n#include "v50_path.hpp"')
    edit(p,r'''std::string Normalize(const std::string& path) {
    // Absolute Windows path with "." and ".." resolved, backslashes.
    std::vector<std::string> parts;
    std::string drive = path.substr(0, 2);
    size_t i = 2;
    while (i <= path.size()) {
        size_t j = path.find_first_of("\\/", i);
        if (j == std::string::npos) j = path.size();
        std::string p = path.substr(i, j - i);
        if (p == "..") {
            if (!parts.empty()) parts.pop_back();
        } else if (!p.empty() && p != ".") {
            parts.push_back(p);
        }
        i = j + 1;
    }
    std::string r = drive;
    for (auto& p : parts) r += "\\" + p;
    if (parts.empty()) r += "\\";
    return r;
}''','''std::string Normalize(const std::string& path) {
    return m2v50::normalize(path);
}''')
    edit(p,r'''    size_t i = 0;
    while (i < rest.size()) {
        if (rest[i] == '\\') {
            ++i;
            continue;
        }
        size_t j = rest.find('\\', i);
        if (j == std::string::npos) j = rest.size();
        host += "/" + MatchCase(host, rest.substr(i, j - i));
        i = j;
    }
    return host;''','''    return m2v50::resolve(std::move(host), rest,
        [](const std::string& path) {
            struct stat st{};
            return stat(path.c_str(), &st) == 0;
        }, MatchCase);''')
    # Immutable interface name lookup accepts const char* without a
    # temporary std::string allocation. No COM lifetimes or locks changed.
    p=root/"src/native/d3d9.cpp"
    edit(p,"std::map<std::string, uint32_t> g_vtables;",
         "std::map<std::string, uint32_t, std::less<>> g_vtables;")
    print("V50: native path normalization, exact complete-path probe, allocation-light COM name lookup")
def renderer(root):
    edit(root/"bridge.cpp","Mafia2 Vulkan V49 GraphicsDebug","Mafia2 Vulkan V50 StreamingPaths",2)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("renderer","host"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
