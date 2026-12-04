#!/usr/bin/env python3
"""V117: quiet Android production build, retain PC CI instrumentation."""
import argparse
from pathlib import Path
import re
import shutil
HERE=Path(__file__).resolve().parent
QUIET="m2v117::quiet"
KEYS=("cpu_profile","cpu_profile_busiest","cpu_profile_top","perf_stats",
      "io_stats","import_profile","api_stats","gpu_profile","rt_stats",
      "lock_stats","present_stats","trace_files","dbg_port","watchdog")
ENV=("MAFIA2RE_TRACE_IMPORTS","MAFIA2RE_TRACE_FILES","MAFIA2RE_TRACE_READS",
     "MAFIA2RE_TRACE_D3D","MAFIA2RE_DBG","MAFIA2RE_VULKAN_PROFILE",
     "MAFIA2RE_VULKAN_VALIDATION","MAFIA2RE_UBWC_PROBE")
MARKERS=("mafia2-vulkan-diagnostic-full.enable","mafia2-vulkan-v111-uniform-path.enable",
         "mafia2-vulkan-ubwc.enable")
def edit(s,a,b,n=1):
    if s.count(a)!=n:raise RuntimeError(f"V117 expected {n}, found {s.count(a)}: {a[:110]}")
    return s.replace(a,b)
def gate_calls(s):
    # Keep argument evaluation intact on desktop; eliminate known diagnostic
    # environment/INI probes on Android, without changing unrelated settings.
    s=re.sub(r'(?<![\w:])(?:native::)?SettingInt\("(?:'+ "|".join(KEYS)+r')"\s*,\s*-?\d+\)',
             lambda m:f"({QUIET} ? 0 : {m.group(0)})",s)
    s=re.sub(r'(?<![\w:])(?:std::)?getenv\("(?:'+ "|".join(ENV)+r')"\)',
             lambda m:f"({QUIET} ? nullptr : {m.group(0)})",s)
    s=re.sub(r'(?<![\w:])(?:std::)?fopen\("(?:'+ "|".join(map(re.escape,MARKERS))+r')"\s*,\s*"r[b]?"\)',
             lambda m:f"({QUIET} ? nullptr : {m.group(0)})",s)
    s=re.sub(r'access\("mafia2-vulkan-diagnostic-full\.enable"\s*,\s*F_OK\)',
             lambda m:f"({QUIET} ? -1 : {m.group(0)})",s)
    # Restrict to literal diagnostic files; do not touch shader/pipeline
    # caches, saves, config, assets, crash recovery or arbitrary paths.
    s=re.sub(r'(?<![\w:])(?:std::)?fopen\("(?:mafia2-[^"\n]*\.(?:log|csv)|fnlog\.txt)"\s*,\s*"(?:w|a)[b+]?"\)',
             lambda m:f"({QUIET} ? nullptr : {m.group(0)})",s)
    return s
def enter(s,pattern,statement):
    matches=list(re.finditer(pattern,s))
    if len(matches)!=1:raise RuntimeError(f"V117 function anchor {pattern}: {len(matches)}")
    at=matches[0].end()
    return s[:at]+"\n    "+statement+s[at:]
def assignment(s,name,required=True):
    p=r'(?<![\w.])'+re.escape(name)+r'\s*=\s*([^;]+);'
    # Match option assignments (and their member initializers), not ==.
    p=r'(?<![\w.])'+re.escape(name)+r'\s*=(?!=)\s*([^;]+);'
    result,n=re.subn(p,lambda m:f"{name} = !{QUIET} && ({m.group(1)});",s)
    if required and not n:raise RuntimeError("V117 missing assignment "+name)
    return result
def host(root):
    d=root/"src/native"
    shutil.copyfile(HERE/"quiet.hpp",d/"v117_quiet.hpp")
    count=0
    for p in sorted(d.glob("*.cpp")):
        old=p.read_text()
        s=gate_calls(old)
        if p.name=="main.cpp":
            s=enter(s,r'void Log\(const char\* fmt, \.\.\.\)\s*\{',
                    f"if constexpr ({QUIET}) {{ (void)fmt; return; }}")
            s=edit(s,'    RedirectStderrToLogcat();',f'    if constexpr (!{QUIET}) RedirectStderrToLogcat();')
            s=edit(s,'    rename("mafia2-native.log", "mafia2-native.prev.log");',
                   f'    if constexpr (!{QUIET}) rename("mafia2-native.log", "mafia2-native.prev.log");')
            s=edit(s,'    StartProfiler();',f'    if constexpr (!{QUIET}) StartProfiler();')
            s=edit(s,'    StartDebugConsole();',f'    if constexpr (!{QUIET}) StartDebugConsole();')
            s=edit(s,'    StartWatchdog(&g_frames);',f'    if constexpr (!{QUIET}) StartWatchdog(&g_frames);')
            s=edit(s,'std::string(what) + "\\n\\nDetails are in mafia2-native.log."',
                   f'std::string(what) + ({QUIET} ? "" : "\\n\\nDetails are in mafia2-native.log.")')
            # Fatal failures still go to the existing crash-only sink.
            s=edit(s,'    Log("FATAL: %s", buf);',f'    if constexpr ({QUIET}) CrashWrite(buf); else Log("FATAL: %s", buf);')
        elif p.name=="profiler.cpp":
            s=enter(s,r'void StartProfiler\(\)\s*\{',f"if constexpr ({QUIET}) return;")
        elif p.name=="d3d9.cpp":
            # PerfStatsOn exists in the cumulative host chain. No changes
            # to stats used by visibility, frame scheduling or game logic.
            if re.search(r'\bbool PerfStatsOn\(\)\s*\{',s):
                s=enter(s,r'\bbool PerfStatsOn\(\)\s*\{',f"if constexpr ({QUIET}) return false;")
        if s!=old:
            p.write_text('#include "v117_quiet.hpp"\n'+s)
            count+=1
    print(f"V117 host: routine log sink, CPU sampling, debug and watchdog reporters, known diagnostic flags disabled; {count} sources changed")
def renderer(root):
    d=root/"src"
    shutil.copyfile(HERE/"quiet.hpp",d/"v117_quiet.hpp")
    p=root/"bridge.cpp"
    s=gate_calls(p.read_text())
    s=enter(s,r'bool gameMarker\(const char\* name\)\s*\{',
            f"if ({QUIET} && m2v117::diagnosticMarker(name)) return false;")
    s=enter(s,r'void logError\(const char\s*\*\s*label,\s*const char\s*\*\s*error\)\s*\{',
            f"if constexpr ({QUIET}) {{ (void)label; (void)error; return; }}")
    s=enter(s,r'void logUnsupported\(const char\s*\*\s*method,\s*std::atomic_flag\s*&\s*reported\)\s*\{',
            f"if constexpr ({QUIET}) {{ (void)method; (void)reported; return; }}")
    for name in ("sustainDiagnostics","detailedDrawTiming","o.sampleFrameTiming",
                 "o.profile","o.profilePasses","o.graphicsTrace","o.validation"):
        s=assignment(s,name)
    s=edit(s,"Mafia2 Vulkan V116 UniformWork","Mafia2 Vulkan V117 QuietProduction",2)
    p.write_text('#include "src/v117_quiet.hpp"\n'+s)
    p=d/"renderer.cpp"
    s=gate_calls(p.read_text())
    # The optional UBWC probe is observational; do not change default
    # image compression, memory type, queue or sysmem driver selection.
    s=assignment(s,"requestCompressionProbe")
    p.write_text('#include "v117_quiet.hpp"\n'+s)
    print("V117 renderer: no Android routine Vulkan logs, profiling CSV, frame/pass timestamp diagnostics, validation or graphics tracing; desktop tests unchanged")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("component",choices=("host","renderer"))
    p.add_argument("root",type=Path)
    a=p.parse_args()
    globals()[a.component](a.root)
