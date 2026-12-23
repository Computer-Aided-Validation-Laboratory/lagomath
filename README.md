# Lagomath

Vector, matrix and small-system mathematics in Zig. For rabbits.

The development API uses `Vec`, `Mat`, `VecView`, `MatView` and `NDArray`. Fixed-size values use inline storage; views borrow contiguous caller storage. Numerical kernels use caller-owned output/scratch and have no hidden heap allocation. Gaussian elimination, LU and Cholesky support factor reuse and global magnitude scaling. 

Zig 0.17.1 is the verified compiler. Zig remains a source-only standard-library dependency: Python and the optional C library are not required by a Zig consumer. The verified C binary environment is Linux x86-64.

## Import with one namespace

```zig
const lm = @import("lagomath");
const Vec3 = lm.Vec(3, f64);
const v = Vec3.initSlice(&.{ 3, 4, 0 });
const length = v.normL2();
```

Use `lm.vecops`, `lm.matops`, `lm.rowops` and `lm.linsolve` for operations, including the `Checked` suffix. All vector representations provide `normL1`, `normL2` and `normL2Square`.

Standard kernels assert programmer preconditions and assume finite input. Standard solvers return legitimate numerical failures; `Checked` variants additionally validate input/storage contracts. The optional C ABI always validates its boundary arguments. 

## Zig source dependency

For local development, declare a path dependency in the consumer's build.zig.zon:

```zig
.dependencies = .{
    .lagomath = .{ .path = "../lagomath" },
},
```

Expose `b.dependency("lagomath", .{ .target = target, .optimize = optimize }).module("lagomath")` through the consumer module's imports. [integration/consumer](integration/consumer) is a complete separate build using only the public package entrypoint. Normal release consumers should pin a published archive with `zig fetch --save-exact`; this development API has not been published as a new release tag.

```sh
zig build test -Doptimize=Debug
zig build test -Doptimize=ReleaseFast
zig build run-example
zig build run -Doptimize=Debug --build-file integration/consumer/build.zig
zig build run -Doptimize=ReleaseFast --build-file integration/consumer/build.zig
```

root.zig remains in src/. Type definitions are now vectype.zig, mattype.zig, vecviewtype.zig, matviewtype.zig and ndarraytype.zig. Old source filenames and VecStack/MatStack/VecSlice/MatSlice names remain compatibility shims. Existing convenience namespaces remain available. Ambiguous legacy norm names retain their original semantics; use the explicit norm names for new code.

## Development environment and shared verification

```sh
uv sync --locked
.venv/bin/python tests/python/validate_cases.py
.venv/bin/python tools/audit_api.py --check
.venv/bin/python -m pytest -q tests/python
```

pytest builds native runners and the C library, then verifies the same frozen JSON cases in Zig Debug/ReleaseFast and both C ABI build configurations. Child processes isolate assertion and library failures. Numerical inputs/answers, integrity metadata and regeneration tools live under tests/. To deliberately regenerate references:

```sh
.venv/bin/python tests/python/generate_regression.py
.venv/bin/python tools/audit_api.py
```

Successful native commands and wrappers print compact summaries; detailed records require --jsonl or --verbose and are captured by wrappers in build/logs or JSON artifacts. Review changed fixtures and the API manifest before committing them. [The test contract](docs/shared_test_contract.md) explains the current migration status, including the historical test migration ledger and enforced method coverage.

## Examples

The nine numbered examples teach types, borrowed views, NDArray, vector operations, matrix operations, row operations, Gaussian elimination, LU reuse and Cholesky reuse:

```sh
zig build examples
zig build run-ex07_GAUSS
```

Every example imports Lagomath as `lm`.

NDArray retains Riley's split ownership and historical slicing contracts. In Zig, free initFlat/dupe element storage separately from deinit metadata. Every dimension must be positive. The NDARRAY example demonstrates the contract.

## C library and scalar performance

```sh
zig build cabi -Doptimize=ReleaseFast
.venv/bin/python -m pytest -q tests/python/test_cabi.py
.venv/bin/python benchmarks/python/run_benchmarks.py --label zig-current
```

Use `--samples 2 --runs 2` for benchmark smoke runs. Raw runs and coverage reports remain machine-local under ignored build/ and benchmarks/results/. Performance measurements and raw JSONL/CSV logs are machine-local and are not versioned.

## Testing

### Zig unit tests and examples (no Python required)

```sh
zig fmt --check src/ build.zig build.zig.zon examples/ integration/
zig build test -Doptimize=Debug
zig build test -Doptimize=ReleaseFast
zig build test-verbose
zig build run-example
zig build examples
(cd integration/consumer && zig build run -Doptimize=Debug)
(cd integration/consumer && zig build run -Doptimize=ReleaseFast)
```

### Shared numerical fixtures, C ABI, and SIMD verification

Set up the Python environment once with `uv sync --locked`, then run:

```sh
.venv/bin/python tests/python/validate_cases.py
.venv/bin/python tools/audit_api.py --check
.venv/bin/python -m pytest -q tests/python
.venv/bin/python tools/check_source_package.py
.venv/bin/python tools/inspect_cabi.py
```

`pytest` runs the frozen JSON numerical corpus in Zig `Debug` and `ReleaseFast`, C ABI tests in both build modes, precondition assertion contract tests, explicit SIMD verification (`tools/run_simd_cases.py`), and statistical helper tests.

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
