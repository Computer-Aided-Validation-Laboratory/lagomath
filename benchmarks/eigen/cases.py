"""Shared input generation and native runner protocol. No timing or assertions in Python."""
from dataclasses import dataclass
import json
import math
import random
import struct
import subprocess

from build import BUILD, GROUPS, versions


@dataclass(frozen=True)
class Case:
    group: int
    op: str
    dtype: str
    n: int
    m: int
    family: str = "regular"

    @property
    def name(self):
        return f"{self.op}/{self.dtype}/{self.m}x{self.n}/{self.family}"


def cases(extra=False):
    for dtype in ("f32", "f64"):
        for group, (ops, sizes) in GROUPS.items():
            for op in ops:
                for n in sizes:
                    if op in ("inverse", "det") and n > 4:
                        continue
                    if op == "qr":
                        for m in (9, 25, 49, 225):
                            yield Case(group, op, dtype, n, m)
                        if extra:
                            for family in ("partial", "deficient"):
                                yield Case(group, op, dtype, n, 25, family)
                    else:
                        m = 8 if op == "svd" and n == 9 else n
                        yield Case(group, op, dtype, n, m)
                        if extra and op in ("eigen", "values"):
                            yield Case(group, op, dtype, n, m, "repeated")
                        if extra and op == "svd":
                            yield Case(group, op, dtype, n, m, "dense")


def inputs(case, seed=0):
    n, m, op = case.n, case.m, case.op
    rng = random.Random(1000 * seed + n)
    rand = lambda: rng.uniform(-1, 1)
    a = [rand() for _ in range(n*n)]
    b = [rand() for _ in range(n*n)]
    if op in ("chol", "chol_reuse", "eigen", "values"):
        # Symmetric, strictly diagonally dominant. Shift eigen cases to include negatives.
        shift = n+1 if op.startswith("chol") else 0
        a = [(a[i*n+j]+a[j*n+i])/2 + shift*(i == j) for i in range(n) for j in range(n)]
        if case.family == "repeated":
            a = [float(i == j) + (1 if n > 2 else 0) for i in range(n) for j in range(n)]
    elif op in ("lu", "lu_reuse", "gauss", "inverse", "det"):
        for i in range(n):
            a[i*n+i] += n+1
        a = a[n:] + a[:n]  # force pivoting
    elif op == "qr":
        a, b = [], []
        side = math.isqrt(m)
        for i in range(m):
            x, y = 2*(i % side)/(side-1)-1, 2*(i // side)/(side-1)-1
            if case.family == "partial":
                x, y = rand(), rand()
            elif case.family == "deficient":
                y = x
            row = [1, x, y, x*y] if n == 4 else [1, x, y, x*x, x*y, y*y, x*x*y, x*y*y, x*x*y*y]
            a.extend(row)
            for k in range(3):
                b.append(sum(t*(j+k+1)/n for j, t in enumerate(row)) + 0.001*rand())
    elif op == "svd":
        if case.family == "dense":
            a = [rand() for _ in range(m*n)]
        elif n == 4:
            x, y, z = 2+rand(), rand(), 4+rand()
            a = [1, 0, -x/z, 0, 0, 1, -y/z, 0, 1, 0, (1-x)/z, -1, 0, 1, -y/z, 0]
        else:
            a = []
            for x, y in ((-1,-1), (1,-1), (1,1), (-1,1)):
                u = (2*x+y+0.1)/(1+0.25*x+0.125*y)
                v = (-x+2*y+0.2)/(1+0.25*x+0.125*y)
                a.extend([x,y,1,0,0,0,-u*x,-u*y,-u,0,0,0,x,y,1,-v*x,-v*y,-v])
    return a, b


def provenance():
    current = versions()
    path = BUILD / "versions.json"
    if not path.exists() or json.loads(path.read_text()) != current:
        raise SystemExit("Missing or stale build. Run benchmarks/eigen/build.py.")
    return current


def invoke(case, data, library, count=1, samples=1):
    a, b = data
    raw = struct.pack("=2700d", *a, *([0]*(2025-len(a))), *b, *([0]*(675-len(b))))
    if library == "eigen":
        cmd = [BUILD / f"eigen-{case.group}-{case.n}-{case.dtype}"]
    else:
        cmd = [BUILD / "lagomath", case.dtype, str(case.n)]
    cmd += [case.op, str(case.m), str(count), str(samples)]
    output = subprocess.check_output(cmd, input=raw)
    n = case.n
    length = {"inverse": n*n, "matmul": n*n, "outer": n*n, "det": 1, "frobenius": 1,
              "eigen": n+n*n, "qr": 1+3*n}.get(case.op, n)
    if len(output) != samples * 8 * (1+length):
        raise RuntimeError(f"{case.name}: invalid {library} response length")
    return list(struct.iter_unpack(f"={1+length}d", output))
