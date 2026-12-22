# -----------------------------------------------------------------------------
# Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
#
# Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
# Licensed under the MIT License (see LICENSE file for details)
#
# Authors: scepticalrabbit (Lloyd Fletcher)
# -----------------------------------------------------------------------------

"""Audit ABI symbols and record native runtime dependencies on Linux."""
import json
from pathlib import Path
import re
import subprocess
ROOT=Path(__file__).resolve().parents[1]
required=set(re.findall(r'\b(lm_\w+)\(', (ROOT/'include/lagomath.h').read_text()))
report={}
libraries = {
    'zig': ROOT / 'zig-out/lib/liblagomath_zig.so',
    'zig_release': ROOT / 'build/cabi-release/lib/liblagomath_zig.so',
}
for name, path in libraries.items():
    symbols=subprocess.check_output(['nm','-D','--defined-only',path],text=True)
    names={line.split()[-1] for line in symbols.splitlines() if line.split()}
    if not required<=names:raise RuntimeError(f'{name}: missing exports {required-names}')
    dynamic=subprocess.check_output(['readelf','-d',path],text=True)
    report[name]={'path':str(path),'symbols':sorted(required),'dynamic_section':dynamic}
(ROOT/'build/abi-inspection.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'{len(required)} required ABI symbols verified in two libraries')
