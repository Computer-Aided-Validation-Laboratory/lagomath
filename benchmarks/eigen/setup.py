#!/usr/bin/env python3
"""Fetch a pinned Eigen checkout without changing an existing checkout."""
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
EIGEN = HERE / "vendor/eigen"
REVISION = "3147391d946bb4b6c68edd901f2add6ac1f31f8c"


def git(folder, *args):
    return subprocess.check_output(["git", "-C", folder, *args], text=True).strip()


def verify():
    if not (EIGEN / ".git").exists() or git(EIGEN, "rev-parse", "HEAD") != REVISION:
        raise SystemExit(f"Expected Eigen 3.4.0 at {EIGEN}. Run setup.py.")
    if git(EIGEN, "status", "--porcelain"):
        raise SystemExit("Eigen has local changes. Use a clean checkout.")


if __name__ == "__main__":
    subprocess.run(["git", "-C", HERE, "check-ignore", "-q", "vendor/eigen/Eigen/Core"], check=True)
    if not EIGEN.exists():
        subprocess.run(["git", "clone", "--depth", "1", "--branch", "3.4.0",
                        "https://gitlab.com/libeigen/eigen.git", EIGEN], check=True)
    verify()
    print("Eigen 3.4.0", REVISION)
