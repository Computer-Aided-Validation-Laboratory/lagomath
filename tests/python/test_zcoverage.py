# -----------------------------------------------------------------------------
# Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
#
# Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
# Licensed under the MIT License (see LICENSE file for details)
#
# Authors: scepticalrabbit (Lloyd Fletcher)
# -----------------------------------------------------------------------------

import sys
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[2]/'tools'))
from coverage_report import report

def test_complete_backend_matrix():assert report()>0
