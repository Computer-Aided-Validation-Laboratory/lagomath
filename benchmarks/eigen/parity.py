#!/usr/bin/env python3
"""Compare complete native results without running a performance campaign."""
import argparse
import math
import sys
from collections import Counter

from cases import cases, inputs, invoke, provenance


def check(case, data, left, right):
    a, b = data
    n, m = case.n, case.m
    eps = 2**(-23 if case.dtype == "f32" else -52)
    tol = 64*n*eps

    def require(condition, detail):
        if not condition:
            raise ValueError(detail)

    def close(x, y, label):
        error = max(abs(i-j)/max(1, abs(i), abs(j)) for i, j in zip(x, y, strict=True))
        require(error <= tol, f"{label} scaled error {error:.4g} > {tol:.4g}")

    require(all(map(math.isfinite, left+right)), "non-finite output")
    if case.op == "eigen":
        close(left[:n], right[:n], "spectrum")
        for result in (left, right):
            d, q = result[:n], result[n:]
            require(list(d) == sorted(d), "unordered spectrum")
            for i in range(n):
                for j in range(n):
                    dot = sum(q[k*n+i]*q[k*n+j] for k in range(n))
                    aq = sum(a[i*n+k]*q[k*n+j] for k in range(n))
                    close([dot, aq], [float(i == j), q[i*n+j]*d[j]], "orthogonality or A Q = Q D")
    elif case.op == "svd":
        sign = 1 if sum(x*y for x, y in zip(left, right)) >= 0 else -1
        close(left, [sign*y for y in right], "right singular direction")
        for v in (left, right):
            close([sum(x*x for x in v)], [1], "unit length")
            if m < n or case.family == "regular":
                close([sum(x*y for x, y in zip(a[i*n:(i+1)*n], v)) for i in range(m)],
                      [0]*m, "null residual")
    elif case.op == "qr":
        expected = (3 if n == 4 else 5) if case.family == "deficient" else n
        require(left[0] == right[0] == expected, f"rank {left[0]}, {right[0]}, expected {expected}")
        if expected == n:
            close(left[1:], right[1:], "QR coefficients")
    else:
        close(left, right, "result")
        if case.op in ("gauss", "lu", "lu_reuse", "chol", "chol_reuse"):
            for x in (left, right):
                close([sum(a[i*n+j]*x[j] for j in range(n)) for i in range(n)], b[:n], "solve residual")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=3)
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error("--seeds must be positive")
    print("Comparison", provenance()["id"])
    passed = Counter()
    failed = 0
    for case in cases(extra=True):
        for seed in range(args.seeds):
            data = inputs(case, seed)
            results = [invoke(case, data, lib)[0][1:] for lib in ("lagomath", "eigen")]
            try:
                check(case, data, *results)
                passed[case.op] += 1
            except ValueError as exc:
                print(f"FAIL {case.name} seed={seed}: {exc}", file=sys.stderr)
                failed += 1
    print(" ".join(f"{k}={v}" for k, v in passed.items()))
    print(f"{sum(passed.values())} passed, {failed} failed")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
