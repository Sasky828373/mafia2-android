#!/usr/bin/env python3
"""Inventory every tracked file and archive member; run available syntax checks.

A successful result is a static integrity/syntax screen, NOT an exhaustive
semantic review, build, Vulkan correctness test or performance measurement.
"""
import argparse
import ast
import io
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile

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
    args=parser.parse_args()
    result=audit(args.root)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=True)+"\n")
    print(f"Repository audit: {result['tracked_files']} tracked files; "
          f"{result['entries']} entries including ZIP members; {result['failed']} failed checks")
    for item in result["files"]:
        if not item["ok"]:
            print(item["path"],item["error"])
    # Report-only until historical/archive inputs have been screened on CI.
