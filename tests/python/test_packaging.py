# -----------------------------------------------------------------------------
# Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
#
# Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
# Licensed under the MIT License (see LICENSE file for details)
#
# Authors: scepticalrabbit (Lloyd Fletcher)
# -----------------------------------------------------------------------------

import subprocess
import sys
from validate_cases import ROOT


def test_api_manifest():
    subprocess.run(
        [sys.executable, ROOT / 'tools/audit_api.py', '--check'],
        cwd=ROOT,
        check=True,
    )
