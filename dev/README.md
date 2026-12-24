# Lagomath Developer Guide

Run the commands in this guide from the repository root.

## Shared numerical fixtures, C ABI, and SIMD verification

Set up the development environment with `uv sync --locked`. The Python
suite checks the frozen numerical fixtures against Zig builds in
`Debug` and `ReleaseFast`, exercises the optional C ABI in both modes,
and runs assertion and explicit SIMD checks. The C ABI tests load Linux
shared libraries.

```sh
.venv/bin/python tests/python/validate_cases.py
.venv/bin/python -m pytest -q tests/python
.venv/bin/python tools/check_source_package.py
.venv/bin/python tools/inspect_cabi.py
```

To build the optional C shared library separately:

```sh
zig build cabi -Doptimize=ReleaseFast
```

The [shared test contract](../docs/shared_test_contract.md) describes the
fixtures and verification tooling. To deliberately regenerate the regression
fixtures, run `.venv/bin/python tests/python/generate_regression.py` and
review the resulting changes before committing them.

## Performance Benchmarks

### Scalar benchmark suite

Run a quick smoke check:

```sh
.venv/bin/python benchmarks/python/run_benchmarks.py --label zig-smoke --samples 2 --runs 2
```

Run the full scalar suite (add `--include-slow` for 512/1024 matrix sizes, and `--cpu native` for host-specific tuning):

```sh
.venv/bin/python benchmarks/python/run_benchmarks.py --label zig-scalar --cpu native --include-slow
```

### SIMD A/B benchmarks and performance reports

To benchmark scalar/auto-vectorised Zig against explicit 256-bit or 512-bit SIMD kernels using a shared timing schedule and regenerate the reports in `dev/perf_simd_256.md` and `dev/perf_simd_512.md`:

```sh
# 256-bit SIMD
.venv/bin/python tools/run_simd_benchmarks.py --label-prefix zig-simd-256 --simd-bits 256 --samples 10 --target-ms 10 --include-slow
.venv/bin/python tools/analyze_simd_performance.py --prefix zig-simd-256 --bits 256

# 512-bit (AVX-512) SIMD
.venv/bin/python tools/run_simd_benchmarks.py --label-prefix zig-simd-512 --simd-bits 512 --samples 10 --target-ms 10 --include-slow
.venv/bin/python tools/analyze_simd_performance.py --prefix zig-simd-512 --bits 512
```

Raw JSONL timings, per-case CSVs, and summary JSON artifacts are written under gitignored `benchmarks/results/`.
