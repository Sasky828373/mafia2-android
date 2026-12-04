#!/usr/bin/env python3
from pathlib import Path
import sys
p=Path(sys.argv[1])/"bridge.cpp"
s=p.read_text()
old="Mafia2 Vulkan V120 QuietDispatch"
assert s.count(old)==2
p.write_text(s.replace(old,"Mafia2 Vulkan V121 BuildFix"))
