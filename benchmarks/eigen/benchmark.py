#!/usr/bin/env python3
"""Single-core performance campaign. Run parity.py separately for correctness."""
import argparse
from collections import defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
from statistics import median, geometric_mean

from cases import cases, inputs, invoke, provenance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cpu", type=int, default=min(os.sched_getaffinity(0)))
    parser.add_argument("--rounds", type=int, default=4)
    parser.add_argument("--samples", type=int, default=7)
    args = parser.parse_args()
    if args.rounds < 1 or args.samples < 1:
        parser.error("rounds and samples must be positive")
    os.sched_setaffinity(0, {args.cpu})
    version = provenance()
    print("Comparison", version["id"])
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    here = Path(__file__).resolve().parent
    scripts = {file.name: hashlib.sha256(file.read_bytes()).hexdigest() for file in here.glob("*.py")}
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), platform.machine())
    report = dict(versions=version, options=vars(args), system=platform.platform(), cpu=cpu,
                  scripts=scripts, utc=stamp, rows=[])
    summary = defaultdict(list)
    print(f"{'case':38} {'Zig ns':>11} {'Eigen ns':>11} {'Eigen/Zig':>10}")
    for case in cases():
        times = {"lagomath": [], "eigen": []}
        count = 64 if case.op == "qr" else 512 if case.op in ("svd", "eigen", "values") else 4096
        for index in range(args.rounds):
            data = inputs(case, index)
            for lib in (list(times) if index % 2 == 0 else list(reversed(times))):
                rows = invoke(case, data, lib, count, args.samples+3)
                for elapsed, *out in rows[3:]:
                    if elapsed <= 0 or not all(map(math.isfinite, out)):
                        raise RuntimeError(f"Invalid sample: {case.name} {lib}")
                    times[lib].append(elapsed)
        zig, eigen = (median(values) for values in times.values())
        ratio = eigen / zig
        print(f"{case.name:38} {zig:11.2f} {eigen:11.2f} {ratio:10.3f}")
        report["rows"].append(dict(case=case.name, calls=count, ns=times, eigen_over_zig=ratio))
        summary[case.op].append(ratio)
    print("Geometric mean of Eigen ns / Zig ns by operation (>1 favours Lagomath)")
    for op, ratios in summary.items():
        print(f"{op:15} {geometric_mean(ratios):7.3f}  {sum(x>1 for x in ratios)}/{len(ratios)}")
    folder = here / "results"
    folder.mkdir(exist_ok=True)
    path = folder / f"{version['id']}-{stamp}.json"
    with path.with_suffix(".csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["case", "lagomath_ns", "eigen_ns", "eigen_over_lagomath"])
        for row in report["rows"]:
            writer.writerow([row["case"], median(row["ns"]["lagomath"]),
                             median(row["ns"]["eigen"]), row["eigen_over_zig"]])
    path.write_text(json.dumps(report, indent=2))
    print("Local report:", path)


if __name__ == "__main__":
    main()
