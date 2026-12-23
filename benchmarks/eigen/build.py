#!/usr/bin/env python3
import concurrent.futures
import os
from pathlib import Path
import subprocess
import hashlib
import json
from setup import EIGEN, REVISION, git, verify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = HERE / "build"
GROUPS = {
    1: (("gauss", "lu", "chol", "lu_reuse", "chol_reuse", "matmul", "matvec", "outer", "frobenius", "inverse", "det"), (2, 3, 4, 6, 12)),
    2: (("eigen", "values"), (2, 3, 6, 9)),
    3: (("svd",), (4, 9)),
    4: (("qr",), (4, 9)),
}


def compile_cpp(job):
    group, n, dtype = job
    target = BUILD / f"eigen-{group}-{n}-{dtype}"
    cmd = [os.environ.get("CXX", "g++"), "-std=c++17", "-O3", "-march=native", "-DNDEBUG",
           "-DEIGEN_DONT_PARALLELIZE", "-isystem", str(EIGEN), f"-DGROUP={group}",
           f"-DSIZE={n}", "-DREAL=" + ("float" if dtype == "f32" else "double"),
           str(HERE / "eigen.cpp"), "-o", str(target)]
    subprocess.run(cmd, check=True)


def versions():
    verify()
    digest = hashlib.sha256()
    for path in sorted((ROOT / "src").rglob("*.zig")):
        digest.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes())
    revision = git(ROOT, "log", "-1", "--format=%H", "--", "src")
    version = {"eigen": REVISION, "lagomath": revision, "src_sha256": digest.hexdigest()}
    version["id"] = hashlib.sha256(json.dumps(version, sort_keys=True).encode()).hexdigest()
    version["driver"] = hashlib.sha256(b"".join((HERE / f).read_bytes() for f in
        ("build.py", "eigen.cpp", "lagomath.zig"))).hexdigest()
    version["cpp"] = hashlib.sha256((HERE / "eigen.cpp").read_bytes() + Path(__file__).read_bytes()).hexdigest()
    version["zig"] = subprocess.check_output(["zig", "version"], text=True).strip()
    version["cxx"] = subprocess.check_output([os.getenv("CXX", "g++"), "--version"], text=True).splitlines()[0]
    return version


if __name__ == "__main__":
    version = versions()
    BUILD.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = BUILD / "versions.json"
    previous = json.loads(stamp.read_text()) if stamp.exists() else {}
    stamp.unlink(missing_ok=True)
    jobs = [(g, n, t) for g, (_, sizes) in GROUPS.items() for n in sizes for t in ("f32", "f64")]
    if all(previous.get(k) == version[k] for k in ("eigen", "cxx", "cpp")):
        jobs = [(g, n, t) for g, n, t in jobs if not (BUILD / f"eigen-{g}-{n}-{t}").is_file()]
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", 4))) as pool:
        list(pool.map(compile_cpp, jobs))
    subprocess.run(["zig", "build-exe", "-OReleaseFast", "-mcpu=native", "-lc",
                    "--dep", "lagomath", "-Mroot=benchmarks/eigen/lagomath.zig",
                    "--dep", "shared_cases", "-Mlagomath=src/lagomath.zig",
                    "-Mshared_cases=tests/cases/data.zig", f"-femit-bin={BUILD / 'lagomath'}"],
                   cwd=ROOT, check=True)
    (BUILD / "versions.json").write_text(json.dumps(version, indent=2))
    print("Built", version["id"])
