#!/usr/bin/env python3
"""Inventory every tracked file and archive member; run available syntax checks.

A successful result is a static integrity/syntax screen, NOT an exhaustive
semantic review, build, Vulkan correctness test or performance measurement.
"""
import argparse
import ast
import io
import json
import re
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile

# These are review candidates, not detected bugs or proof of a hot path.
PATTERNS = {
    "cpu-loop": r"\b(?:for|while)\s*\(",
    "allocation-copy": r"\b(?:malloc|calloc|realloc|mmap|memcpy|memmove|new|reserve|resize|push_back)\b",
    "synchronization": r"\b(?:mutex|lock_guard|unique_lock|atomic|fetch_add|compare_exchange\w*)\b",
    "wait-wakeup": r"\b(?:sleep_for|sleep_until|usleep|nanosleep|wait_for|wait_until|notify_one|notify_all|sched_yield)\b",
    "logging-io": r"\b(?:Log|logError|fprintf|fopen|fwrite|fflush|printf|__android_log_print)\s*\(",
    "gpu-commands": r"\b(?:vk)?(?:CmdDraw\w*|CmdCopy\w*|CmdBlit\w*|CmdClear\w*|CmdPipelineBarrier\w*|QueueSubmit\w*|QueuePresent\w*|WaitForFences|DeviceWaitIdle|FreeDescriptorSets)\s*\(",
    "power-policy": r"\b(?:PerfHint\w*|TU_DEBUG|sched_setaffinity|preferredDisplayModeId|fps_limit|shader_prewarm)\b",
}
COMPILED = {k:re.compile(v) for k,v in PATTERNS.items()}

def source_notes(data):
    lines=data.decode("utf-8").splitlines()
    result={}
    for category,pattern in COMPILED.items():
        matches=[i for i,line in enumerate(lines,1) if pattern.search(line)]
        if matches:result[category]={"count":len(matches),"lines":matches}
    return {"line_count":len(lines),"review_candidates":result,
            "semantic_review":"not-established-by-automatic-scan"}

def effective_sources(root):
    # Only checked-in host and fully patched renderer directories, not
    # private game assets or generated guest instruction dumps.
    suffixes={".c",".cpp",".h",".hpp",".inc",".java"}
    return [{"path":str(p.relative_to(root)),**source_notes(p.read_bytes())}
            for p in sorted(root.rglob("*"))
            if p.is_file() and not p.is_symlink() and p.suffix in suffixes]

def audit(root):
    tracked=subprocess.check_output(["git","-C",str(root),"ls-files","-z"]).split(b"\0")
    entries=[]
    def inspect(name,data,archived=False):
        suffix=Path(name).suffix.lower()
        record={"path":name,"bytes":len(data),"check":"inventory-only","ok":True}
        entries.append(record)
        try:
            if suffix==".py":
                ast.parse(data,filename=name)
                record["check"]="python-syntax"
            elif suffix==".sh":
                subprocess.run(["bash","-n"],input=data,check=True,capture_output=True)
                record["check"]="bash-syntax"
            elif suffix==".xml":
                ET.fromstring(data)
                record["check"]="xml-syntax"
            elif suffix==".zip" and not archived:
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    bad=archive.testzip()
                    if bad is not None:
                        raise ValueError("CRC failed: "+bad)
                    record["check"]="zip-crc-and-member-inventory"
                    for member in archive.infolist():
                        if not member.is_dir():
                            inspect(name+"!/"+member.filename,archive.read(member),True)
            elif suffix==".png":
                if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise ValueError("invalid PNG signature")
                record["check"]="png-signature"
            elif suffix in {".cpp",".c",".h",".hpp",".inc",".java",".patch",".md",".txt",".yml",".yaml"}:
                data.decode("utf-8")
                record["check"]="utf8-only"
                if suffix in {".cpp",".c",".h",".hpp",".inc",".java",".patch"}:
                    record.update(source_notes(data))
        except (ValueError,SyntaxError,UnicodeError,ET.ParseError,zipfile.BadZipFile,OSError,subprocess.CalledProcessError) as exc:
            record["ok"]=False
            record["error"]=str(exc)
    for raw in tracked:
        if not raw:
            continue
        name=raw.decode("utf-8","surrogateescape")
        path=root/name
        try:
            if path.is_symlink():
                entries.append({"path":name,"check":"symlink-inventory","ok":True})
            else:
                inspect(name,path.read_bytes())
        except OSError as exc:
            entries.append({"path":name,"check":"read","ok":False,"error":str(exc)})
    return {"tracked_files":sum(bool(x) for x in tracked),
            "entries":len(entries),"failed":sum(not e["ok"] for e in entries),
            "files":entries}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("."))
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--effective-host",type=Path)
    parser.add_argument("--effective-renderer",type=Path)
    args=parser.parse_args()
    if args.effective_host or args.effective_renderer:
        result={}
        for name,path in (("host",args.effective_host),("renderer",args.effective_renderer)):
            if path:
                if not path.is_dir():raise SystemExit(f"missing effective source: {path}")
                result[name]=effective_sources(path)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(result,indent=2,ensure_ascii=True)+"\n")
        print("Effective source review candidates:",{k:len(v) for k,v in result.items()})
        raise SystemExit(0)
    result=audit(args.root)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=True)+"\n")
    print(f"Repository audit: {result['tracked_files']} tracked files; "
          f"{result['entries']} entries including ZIP members; {result['failed']} failed checks")
    for item in result["files"]:
        if not item["ok"]:
            print(item["path"],item["error"])
    # Report-only until historical/archive inputs have been screened on CI.
