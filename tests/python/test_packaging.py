import subprocess
import sys
from validate_cases import ROOT


def test_api_manifest():
    subprocess.run(
        [sys.executable, ROOT / 'tools/audit_api.py', '--check'],
        cwd=ROOT,
        check=True,
    )
