# Lagomath and Eigen comparison

Run the commands below from the Lagomath repository root on Linux. The comparison
uses two native executables per case. Python supplies identical data, checks
results and summarises native timings. No Python packages are required.

## Set up

Install Git, a C++17 compiler with GNU-style inline assembly (tested with GCC 13),
Zig 0.17.x and Python 3.10 or later. Use the repository's existing uv environment
or create it once if it is absent.

```sh
test -x .venv/bin/python || uv venv --python 3.12 .venv
.venv/bin/python benchmarks/eigen/setup.py
.venv/bin/python benchmarks/eigen/build.py
```

The setup script checks the ignore rule, shallow-clones the official Eigen
repository into `benchmarks/eigen/vendor/eigen`, and verifies the 3.4.0 tag at
`3147391d946bb4b6c68edd901f2add6ac1f31f8c`. This private checkout supplies all
headers even if there is no system Eigen installation. Only the initial clone
needs network access. For offline use, place a clean Git checkout of that commit
at the same path, including its Git metadata, then run setup. The script leaves
an existing checkout intact and rejects a different revision or local edits.
To upgrade, update the tag and commit pin together in `setup.py`, fetch and
check out that revision in the ignored clone, then rebuild.

The build uses Zig ReleaseFast with native CPU targeting and C++ with
`-O3 -march=native -DNDEBUG -DEIGEN_DONT_PARALLELIZE`. Set `JOBS=1` for a
low-memory build or `CXX=g++` to select the compiler. Keep the same CXX setting
when running either script. Parallel compilation only affects setup. Build
outputs go under the ignored `benchmarks/eigen/build/`. Rebuild after changing
sources or compilers. For a clean build on another CPU remove that build
directory first.

## Check parity independently

```sh
.venv/bin/python benchmarks/eigen/parity.py
.venv/bin/python benchmarks/eigen/parity.py --seeds 10
```

The default checks three deterministic seeds in both precisions. A mismatch
prints the operation, shape, precision, input family and seed and exits nonzero.
The script compares full numerical outputs. With `n` columns, the per-entry
bound is `64*n*epsilon*max(1, abs(x), abs(y))`. This gives an absolute allowance
near zero and scales with precision and accumulation length for the small,
well-conditioned test cases. Rank comparisons are exact.

| Operation | Cases and reference |
| --- | --- |
| Gaussian elimination and LU | Pivoted systems against Eigen PartialPivLU, including separate LU factor reuse |
| Cholesky | Positive definite systems against LLT, direct and reused factors |
| Matrix tools | Matrix products, matrix-vector products, outer products and Frobenius norms at 2, 3, 4, 6 and 12, plus inverse and determinant at 2, 3 and 4 |
| Symmetric spectra | SelfAdjointEigenSolver at 2, 3, 6 and 9, with and without vectors |
| Right singular direction | JacobiSVD with full V for 4×4 stereo and 8×9 homography systems |
| Column-pivoted QR | Q4 and Q9 windows with 9, 25, 49 and 225 rows and three RHS columns |

The direct and reused square solves use the same five sizes as the matrix tools.
Parity checks solve residuals, sorted spectra, orthogonality and A Q = Q D.
Repeated eigenvalues allow different orthonormal bases. Singular vectors are
compared up to sign, with unit norm and null residual checks where applicable.
Extra parity inputs include dense SVD matrices, irregular QR windows and
collinear rank-deficient designs. Both QR implementations normalise columns
and use a relative cutoff of `max(m,n)*epsilon` against the largest pivot.
This overrides Eigen's default. Only full-rank cases compare coefficients.

Coverage is by algorithm through Lagomath's scalar fixed-size APIs and the
dynamic-row QR solver. Equivalent view, checked and SIMD entry points are
outside this comparison. Eigen's LU is a reference for Gaussian elimination,
so their timing comparison includes algorithm differences.

## Run single-threaded performance comparisons

```sh
.venv/bin/python benchmarks/eigen/benchmark.py
# Optional settings, using a logical CPU allowed by your environment
.venv/bin/python benchmarks/eigen/benchmark.py --cpu 4 --rounds 4 --samples 7
```

Run parity first when validating a new build. The timing script runs independently.
It pins itself and its sequential child processes to one logical CPU, defaulting
to the first allowed CPU. Eigen parallelism is disabled. The compiler can still
vectorise native code and Eigen can use its normal vector instructions.

Each round uses a deterministic input shared by both libraries and alternates
which library runs first. Each process discards three warm-up batches and
records seven batches by default. Each batch times 4096 ordinary operations,
512 spectral operations or 64 QR fits with CLOCK_MONOTONIC. Compiler barriers
keep inputs and complete results observable. Native timing excludes process
startup, input generation, serialisation, scratch preparation and factorisation
for reuse cases. Direct solves include factorisation. Each QR fit receives fresh
row-major buffers prepared before timing. Normalisation, factorisation, rank
checking, solution and coefficient rescaling are timed. Any internal work or
allocation performed by a library call remains part of its cost.

The table reports median nanoseconds per call across all measured batches.
The ratio is Eigen time divided by Lagomath time. Values above one favour
Lagomath. Category summaries use the geometric mean of per-case ratios,
weighting each shape and precision equally. Very short kernels can be sensitive
to loop overhead, CPU frequency and system load. Inspect samples and repeat
close comparisons on an idle host.

## Versions and local files

Both scripts print a SHA-256 comparison ID over the Eigen commit, the latest
Lagomath commit affecting `src/`, and a digest of the current Zig source paths
and contents. This includes uncommitted library edits and stays stable across
harness-only commits. Both scripts reject stale build metadata. The timing
script writes a timestamped CSV summary and JSON with raw samples, toolchain,
driver and Python hashes, CPU and options to `benchmarks/eigen/results/`.

Only commit the harness and its documentation. Verify the local exclusions with

```sh
git check-ignore -v benchmarks/eigen/vendor/eigen/Eigen/Core \
  benchmarks/eigen/build/lagomath benchmarks/eigen/results/report.json
```
