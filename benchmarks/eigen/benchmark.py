#!/usr/bin/env python3
"""Single-core performance campaign. Run parity.py separately for correctness."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
from statistics import median

from cases import cases, inputs, invoke, provenance
from analysis import analyse, write_tables

LIBRARIES = ("lagomath", "eigen")
HERE = Path(__file__).resolve().parent


def timings(case, data, lib, calls, batches):
    rows = invoke(case, data, lib, calls, batches)
    if any(row[0] <= 0 or not all(map(math.isfinite, row)) for row in rows):
        raise RuntimeError(f"Invalid timing or result for {case.name} {lib}")
    return [row[0] for row in rows]


def calibrate(case, lib, args):
    # Keep QR scratch bounded. A sample can combine several separately timed
    # native batches, so work-buffer replenishment stays outside the timer.
    pilot = 64 if case.op == "qr" else 128 if case.group != 1 else 4096
    data = inputs(case, 0)
    ns = median(timings(case, data, lib, pilot, 8)[3:])
    target = args.batch_ms * 1e6
    limit = 64 if case.op == "qr" else 10_000_000
    calls = min(limit, max(1, math.ceil(target / ns)))
    duration = calls * median(timings(case, data, lib, calls, 8)[3:])
    group = max(1, math.ceil(target / duration)) if calls == limit else 1
    return dict(calls=calls, group=group, estimated_ns=duration*group)


def split_samples(values, floor, samples, min_batches):
    # Use only discarded samples to decide where measurement starts.
    total = 0
    for end, value in enumerate(values[:-samples], 1):
        total += value
        if end >= min_batches and total >= floor:
            previous = median(values[end-12:end-6])
            recent = median(values[end-6:end])
            if abs(recent / previous - 1) <= 0.05:
                return end, True
    return len(values) - samples, False


def collect(case, data, lib, plan, args):
    calls, group = plan["calls"], plan["group"]
    floor = args.warmup_ms * 1e6 / (calls * group)
    reserve = max(args.warmup, math.ceil(1.5 * args.warmup_ms * 1e6 / plan["estimated_ns"])) + 12
    for attempt in range(3):
        raw = timings(case, data, lib, calls, (reserve + args.samples) * group)
        values = [sum(raw[i:i+group])/group for i in range(0, len(raw), group)]
        end, stable = split_samples(values, floor, args.samples, args.warmup)
        if sum(values[:end]) >= floor:
            return dict(warmup_ns=values[:end], stable=stable, ns=values[end:end+args.samples],
                        retries=attempt, warmup_ms=sum(values[:end])*calls*group/1e6)
        # A slow calibration can underestimate the number of warm-up batches.
        # Size the retry from discarded timings without changing the time floor.
        reserve = max(2 * reserve, math.ceil(1.5 * floor / median(values[:end])) + 12)
    raise RuntimeError(f"Warm-up duration too short for {case.name} {lib}")


def campaign(args, path):
    version = provenance()
    scripts = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in HERE.glob("*.py")}
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), platform.machine())
    report = dict(versions=version, options=vars(args), system=platform.platform(), cpu=cpu,
                  scripts=scripts, utc=path.stem.split("-")[-1], rows=[])
    workload = list(cases())
    rng = random.Random(42)
    for case in workload:
        plan = {lib: calibrate(case, lib, args) for lib in LIBRARIES}
        report["rows"].append(dict(case=case.name, calibration=plan, rounds=[]))
    # Interleave cases and balance the library that runs first for each case.
    orders = {}
    for case in workload:
        order = [i % 2 for i in range(args.rounds)]
        rng.shuffle(order)
        orders[case] = order
    jobs = list(zip(workload, report["rows"], strict=True))
    for seed in range(args.rounds):
        rng.shuffle(jobs)
        for case, row in jobs:
            data = inputs(case, seed)
            order = LIBRARIES[::-1] if orders[case][seed] else LIBRARIES
            pair = dict(seed=seed, first=order[0])
            for lib in order:
                pair[lib] = collect(case, data, lib, row["calibration"][lib], args)
            row["rounds"].append(pair)
        print(f"Completed paired round {seed+1}/{args.rounds}", flush=True)
    if provenance() != version:
        raise RuntimeError("Sources changed during measurement")
    analyse(report["rows"])
    path.write_text(json.dumps(report, indent=2))
    write_tables(report, path)
    print("Local report:", path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cpu", type=int, default=min(os.sched_getaffinity(0)))
    parser.add_argument("--rounds", type=int, default=24)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--warmup", type=int, default=12)
    parser.add_argument("--warmup-ms", type=float, default=10)
    parser.add_argument("--batch-ms", type=float, default=0.25)
    args = parser.parse_args()
    if args.rounds < 2 or args.samples < 2 or args.warmup < 12:
        parser.error("need at least 2 rounds, 2 samples and 12 warm-up batches")
    if not all(math.isfinite(x) and x > 0 for x in (args.warmup_ms, args.batch_ms)):
        parser.error("durations must be finite and positive")
    os.sched_setaffinity(0, {args.cpu})
    version = provenance()
    print("Comparison", version["id"], flush=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    folder = HERE / "results"
    folder.mkdir(exist_ok=True)
    campaign(args, folder / f"{version['id']}-{stamp}.json")


if __name__ == "__main__":
    main()
