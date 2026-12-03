#!/usr/bin/env python3
"""Apply V36 to the native sources produced by the V35 build stages."""

import argparse
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=("renderer", "host"))
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    directory = Path(__file__).resolve().parent
    patches = [directory / f"{args.component}.patch"]
    if args.component == "renderer":
        patches.append(directory / "shader-lifetime.patch")
    for patch in patches:
        subprocess.run(["git", "apply", "--check", str(patch)], cwd=args.source, check=True)
        subprocess.run(["git", "apply", str(patch)], cwd=args.source, check=True)
    if args.component == "renderer":
        for name in ("query_progress.hpp", "uniform_delta.hpp"):
            shutil.copyfile(directory / name, args.source / "src" / f"v36_{name}")
    print(f"V36 {args.component} applied to the patched V35 source")


if __name__ == "__main__":
    main()
