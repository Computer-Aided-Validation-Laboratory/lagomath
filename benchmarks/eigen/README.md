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
.venv/bin/python benchmarks/eigen/benchmark.py --cpu 4 --rounds 24 --samples 20
```

Run parity first when validating a new build. The timing script runs independently.
It pins itself and its sequential child processes to one logical CPU, defaulting
to the first allowed CPU. Eigen parallelism is disabled. The compiler can still
vectorise native code and Eigen can use its normal vector instructions.

The default collects **24 paired rounds × 20 samples = 480 measured samples
per library per case**. Each round uses one shared input seed and a new process
for each library. Case order is shuffled across rounds and library order is
randomised with balanced counts. Use an idle host to reduce scheduling noise.

### Timing and warm-up

Two untimed-for-analysis pilot runs calibrate calls per sample for each
library and case, targeting 0.25 ms (`--batch-ms`). QR combines separately
timed batches of up to 64 solves to bound scratch memory. The target is an
estimate. Actual durations depend on the input and machine.

Each process discards at least 12 samples (`--warmup`) and at least 10 ms of
timed work (`--warmup-ms`). Once both minima are met, two consecutive windows
of six warm-up samples must have medians within 5% to declare stability.
The harness scans forward within a bounded reserve for a stable start.
It retries a short warm-up with a larger reserve, then fails if the time
minimum still cannot be reached. A flag counts processes that met both minima
but exhausted the stability check. Their measurements remain visible. Inspect
flagged cases before drawing conclusions. No measured outliers are trimmed.

Native batches use CLOCK_MONOTONIC. Compiler barriers keep inputs and complete
results observable. Native timing excludes startup, input generation,
serialisation, scratch preparation and factorisation for reuse cases. Direct
solves include factorisation. QR times column normalisation, factorisation,
rank checking, solution and coefficient rescaling on fresh row-major buffers.
Any internal work or allocation performed by a library call remains timed.

### Reading significance and scatter

The independent units for inference are **paired process rounds**. Each pair
contributes the log of the ratio of Eigen to Lagomath median sample times.
The table reports median round times and the exponential of the median paired
log ratio. This ratio can differ from the quotient of the displayed medians.
Values above one favour Lagomath. Geometric means by operation are descriptive.

A `*` marks a two-sided **Wilcoxon signed-rank** p-value below 0.01 after
Holm correction across every case in that campaign. The exact test drops zero
differences, assigns midranks to tied absolute differences, and counts all sign
assignments by dynamic programming. It assumes independent rounds and symmetric
log differences under the null. The paired sign test, corrected separately
across cases, checks whether the direction is consistent without the symmetry
assumption. It does not control the star. Treat disagreement as a reason to
inspect individual rounds. A blank significance column does not establish parity.
Small runs can have insufficient power to earn a star even with unanimous signs.

The pointwise 99% median ratio interval inverts the exact binomial sign test.
It can be unbounded for small samples. It is neither simultaneous across cases
nor the signed-rank test interval. Relative IQR is 100 times the interquartile
range divided by the median. Between-round IQR captures input changes as well
as process variability. CSV includes median within-round relative IQR, plus
batch and round summaries including SD, MAD, CV, extrema and percentiles.

Run the analysis and warm-up unit tests with
`.venv/bin/python -m unittest discover -s benchmarks/eigen`.

## Versions and local files

Both scripts print a SHA-256 comparison ID over the Eigen commit, the latest
Lagomath commit affecting `src/`, and a digest of the current Zig source paths
and contents. This includes uncommitted library edits and stays stable across
harness-only commits. Both scripts reject stale build metadata. The timing
script writes timestamped CSV and Markdown tables plus JSON with measured
and warm-up samples, calibration, execution order, toolchain,
driver and Python hashes, CPU and options to `benchmarks/eigen/results/`.

Only commit the harness and its documentation. Verify the local exclusions with

```sh
git check-ignore -v benchmarks/eigen/vendor/eigen/Eigen/Core \
  benchmarks/eigen/build/lagomath benchmarks/eigen/results/report.json
```
