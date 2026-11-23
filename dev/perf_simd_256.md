# 256-bit manual SIMD: Wilcoxon rank-sum analysis

Dataset: `simd-rerun-open`, AMD Ryzen 7 8845HS; 1,114 workloads in each of Zig and Mojo. Each comparison uses ten automatic and ten manual timing samples.

Measured window (UTC, including traversal controls): 2026-11-20T21:30:20.510888+00:00 to 2026-11-20T21:47:49.052884+00:00. SciPy 1.18.1.

## Statistical method

- Two-sided Wilcoxon rank-sum / Mann–Whitney U test on `elapsed_ns / repetitions`, treating the two implementations as independent samples. This is the rank-sum test, not the paired Wilcoxon signed-rank test. No normal distribution of timings is assumed.
- Exact U distribution when all 20 observations are distinct; with ties, enumerate all 184,756 allocations of the 20 observations into groups of ten using an exact permutation test of U. No normal approximation is used. The CSV records the method used for every case.
- Primary threshold: Benjamini–Hochberg adjusted p-value (`q_bh`) < 0.05 across all 2,228 language/workload comparisons for this width. The 116 matching-traversal controls form a separate test family. Raw p-value and more conservative Benjamini–Yekutieli results are also reported.
- Significant cases are labelled faster/slower only when median and rank directions agree. “Not significant” means insufficient evidence of a distribution difference, not equivalent speed. “Not faster” includes both this group and significant slowdowns.
- Speedup = automatic median / manual median. Rank effect size `P(manual faster)` counts all cross-sample pairs, with half weight for ties. Neither statistical significance nor this probability implies a useful absolute saving.
- These are sequential batches from one run per implementation, not ten independent process runs. Thermal/frequency drift and serial correlation can violate independence; the tests cannot remove run-order bias. BH assumes independent or suitable positively dependent tests; BY is included as sensitivity to dependence between cases. Neither adjustment repairs dependence within timing samples.
- Zig ReleaseFast and Mojo `-O3`, native CPU target, FP contraction disabled; compiler automatic vectorisation enabled. Manual width: 8 f32 / 4 f64 lanes. Allocation/JSON/setup excluded; dispatch, barriers and case-specific resets/copies included. No suspend detected.
- Sample bounds are batch-average timings. The previous min/max-overlap classification has been replaced by the statistical rule above.

References: [SciPy Mann–Whitney U](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mannwhitneyu.html), [SciPy multiple-test correction](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.false_discovery_control.html).

## Counts

| Language | Significant faster | Not significant | Significant slower | Not faster |
|---|---:|---:|---:|---:|
| Zig | 637 | 146 | 331 | 477 |
| Mojo | 915 | 51 | 148 | 199 |

Sensitivity to multiple-testing correction (columns retain the same directional classification):

| Language / correction | Faster | Not significant | Slower |
|---|---:|---:|---:|
| Zig / Unadjusted p < 0.05 | 637 | 146 | 331 |
| Zig / BH q < 0.05 (primary) | 637 | 146 | 331 |
| Zig / BY q < 0.05 | 600 | 223 | 291 |
| Mojo / Unadjusted p < 0.05 | 915 | 51 | 148 |
| Mojo / BH q < 0.05 (primary) | 915 | 51 | 148 |
| Mojo / BY q < 0.05 | 873 | 113 | 128 |

## Findings and practical interpretation

- **Zig size trend:** dimensions up to 16 have 325/760 significant wins and 306 slowdowns; dimensions above 16 have 312/354 wins and 25 slowdowns. Median speedups across these mixed-operation groups are 1.001× and 2.503× respectively. Larger cases are more consistent candidates; this does not establish one universal dispatch threshold.
- **Zig `dotBatch3`:** 1 faster / 0 inconclusive / 7 slower; median ratio 0.814×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Zig `lu`:** 46 faster / 4 inconclusive / 22 slower; median ratio 1.077×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Zig `cholesky`:** 21 faster / 0 inconclusive / 27 slower; median ratio 0.967×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Zig `luReuse`:** 12 faster / 10 inconclusive / 14 slower; median ratio 0.998×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Zig million-element dot:** f32: 7.91× (faster), f64: 2.95× (faster). These measured gains support explicit SIMD for long reductions; lane count alone does not predict every kernel's speedup.
- **Zig reduction scaling:** f64 dot speedup narrows from 4.09× at 4,096 elements to 2.95× at 1,048,576. This is consistent with larger working sets limiting the gain, but this experiment does not isolate memory bandwidth from other causes.
- **Mojo size trend:** dimensions up to 16 have 577/760 significant wins and 139 slowdowns; dimensions above 16 have 338/354 wins and 9 slowdowns. Median speedups across these mixed-operation groups are 1.159× and 3.269× respectively. Larger cases are more consistent candidates; this does not establish one universal dispatch threshold.
- **Mojo `dotBatch3`:** 6 faster / 2 inconclusive / 0 slower; median ratio 1.088×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Mojo `lu`:** 72 faster / 0 inconclusive / 0 slower; median ratio 1.317×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Mojo `cholesky`:** 41 faster / 7 inconclusive / 0 slower; median ratio 1.130×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Mojo `luReuse`:** 17 faster / 6 inconclusive / 13 slower; median ratio 1.007×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Mojo million-element dot:** f32: 7.85× (faster), f64: 3.02× (faster). These measured gains support explicit SIMD for long reductions; lane count alone does not predict every kernel's speedup.
- **Mojo reduction scaling:** f64 dot speedup narrows from 4.03× at 4,096 elements to 3.02× at 1,048,576. This is consistent with larger working sets limiting the gain, but this experiment does not isolate memory bandwidth from other causes.
- **Lane utilisation:** the block-based slice kernels require at least 8 f32 or 4 f64 elements to enter their SIMD loop; shorter inputs use scalar tails. Widening also leaves more unused lanes in some fixed-size cofactor kernels. This is a source-level reason to test small sizes separately, not evidence that every small-case difference is caused by lane occupancy.
- **Statistical versus practical value:** small repeatable differences can be significant even when min/max bounds overlap. The CSV includes absolute nanoseconds and median ratios so a statistically detectable few-percent change is not confused with a major performance improvement.
- **GEMM interpretation:** compare with the matching-traversal controls below before crediting explicit vector instructions. Widening the vectors also widens the column microtile, so traversal effects remain part of the existing-implementation comparison.
- **Recommendation:** retain selective opt-in kernels. Prioritise long reductions and the operation/size combinations with clear absolute savings; do not replace all small, reused-factor or batched-vector operations globally.


## Trends by operation

Counts below are descriptive, using the primary classification; these subgroup summaries are not additional significance tests. Median speedup includes every case in the row, including inconclusive ones. Each workload has equal weight, so counts and medians do not estimate application-wide speedup.

### Zig

| Operation | Faster | Not significant | Slower | Median speedup |
|---|---:|---:|---:|---:|
| add | 14 | 1 | 7 | 1.372× |
| addMatrix | 16 | 0 | 0 | 2.619× |
| addScaledRow | 4 | 2 | 2 | 1.008× |
| allFinite | 6 | 0 | 2 | 2.847× |
| axpy | 9 | 9 | 4 | 1.026× |
| cholesky | 21 | 0 | 27 | 0.967× |
| choleskyBatch16 | 2 | 7 | 15 | 0.986× |
| choleskyReuse | 1 | 15 | 20 | 0.991× |
| det | 1 | 2 | 3 | 0.984× |
| div | 6 | 0 | 2 | 2.958× |
| divMatrix | 8 | 0 | 0 | 4.024× |
| dot | 28 | 4 | 4 | 1.337× |
| dotBatch3 | 1 | 0 | 7 | 0.814× |
| factorCholesky | 17 | 1 | 18 | 0.997× |
| factorLU | 28 | 3 | 5 | 1.213× |
| fill | 5 | 1 | 2 | 1.068× |
| fillMatrix | 3 | 2 | 3 | 0.996× |
| gauss | 36 | 2 | 22 | 1.050× |
| inv | 2 | 1 | 3 | 0.995× |
| lu | 46 | 4 | 22 | 1.077× |
| luBatch16 | 7 | 7 | 10 | 0.999× |
| luReuse | 12 | 10 | 14 | 0.998× |
| matmul | 32 | 8 | 34 | 0.994× |
| matmulRect | 9 | 5 | 10 | 1.002× |
| matrixAllFinite | 8 | 0 | 0 | 3.016× |
| matrixMaxAbs | 6 | 0 | 2 | 1.617× |
| matrixNorm | 7 | 1 | 0 | 4.096× |
| matvec | 46 | 19 | 11 | 1.243× |
| matvecRect | 13 | 5 | 2 | 1.017× |
| max | 13 | 3 | 6 | 1.406× |
| maxAbs | 6 | 0 | 2 | 1.369× |
| mean | 7 | 1 | 0 | 2.903× |
| min | 8 | 0 | 0 | 2.803× |
| mul | 13 | 2 | 7 | 1.377× |
| mulMatrix | 8 | 0 | 0 | 2.032× |
| normL1 | 6 | 1 | 1 | 2.792× |
| normL2 | 14 | 2 | 6 | 1.066× |
| normL2Square | 7 | 0 | 1 | 2.714× |
| outer | 20 | 0 | 0 | 1.123× |
| outerAdd | 23 | 2 | 5 | 1.167× |
| permute | 2 | 2 | 4 | 0.983× |
| rowops | 14 | 3 | 7 | 1.016× |
| rowopsRect | 10 | 4 | 6 | 1.008× |
| scale | 5 | 1 | 2 | 1.360× |
| scaleMatrix | 7 | 0 | 1 | 2.658× |
| scaleRow | 4 | 2 | 2 | 1.000× |
| stream | 14 | 0 | 0 | 5.867× |
| sub | 6 | 0 | 2 | 1.291× |
| subMatrix | 8 | 0 | 0 | 2.044× |
| sum | 14 | 5 | 3 | 2.952× |
| trace | 5 | 2 | 1 | 1.272× |
| transpose | 21 | 4 | 15 | 1.029× |
| transposeRect | 8 | 3 | 9 | 0.977× |

### Mojo

| Operation | Faster | Not significant | Slower | Median speedup |
|---|---:|---:|---:|---:|
| add | 22 | 0 | 0 | 1.385× |
| addMatrix | 16 | 0 | 0 | 4.671× |
| addScaledRow | 4 | 2 | 2 | 1.003× |
| allFinite | 8 | 0 | 0 | 2.521× |
| axpy | 22 | 0 | 0 | 1.332× |
| cholesky | 41 | 7 | 0 | 1.130× |
| choleskyBatch16 | 1 | 4 | 19 | 0.924× |
| choleskyReuse | 17 | 3 | 16 | 0.998× |
| det | 4 | 1 | 1 | 1.188× |
| div | 8 | 0 | 0 | 2.727× |
| divMatrix | 8 | 0 | 0 | 4.107× |
| dot | 31 | 0 | 5 | 1.463× |
| dotBatch3 | 6 | 2 | 0 | 1.088× |
| factorCholesky | 34 | 2 | 0 | 1.162× |
| factorLU | 36 | 0 | 0 | 1.761× |
| fill | 8 | 0 | 0 | 1.648× |
| fillMatrix | 8 | 0 | 0 | 2.922× |
| gauss | 57 | 1 | 2 | 1.367× |
| inv | 4 | 0 | 2 | 1.043× |
| lu | 72 | 0 | 0 | 1.317× |
| luBatch16 | 2 | 4 | 18 | 0.928× |
| luReuse | 17 | 6 | 13 | 1.007× |
| matmul | 58 | 0 | 16 | 1.604× |
| matmulRect | 14 | 1 | 9 | 1.076× |
| matrixAllFinite | 8 | 0 | 0 | 3.647× |
| matrixMaxAbs | 8 | 0 | 0 | 7.993× |
| matrixNorm | 8 | 0 | 0 | 3.981× |
| matvec | 63 | 3 | 10 | 1.322× |
| matvecRect | 12 | 3 | 5 | 1.089× |
| max | 17 | 2 | 3 | 1.583× |
| maxAbs | 8 | 0 | 0 | 4.817× |
| mean | 7 | 0 | 1 | 3.110× |
| min | 6 | 0 | 2 | 2.236× |
| mul | 22 | 0 | 0 | 1.361× |
| mulMatrix | 8 | 0 | 0 | 3.615× |
| normL1 | 8 | 0 | 0 | 2.938× |
| normL2 | 20 | 1 | 1 | 1.440× |
| normL2Square | 7 | 1 | 0 | 2.788× |
| outer | 18 | 2 | 0 | 1.343× |
| outerAdd | 29 | 0 | 1 | 1.227× |
| permute | 8 | 0 | 0 | 1.264× |
| rowops | 23 | 0 | 1 | 1.180× |
| rowopsRect | 10 | 3 | 7 | 1.050× |
| scale | 8 | 0 | 0 | 2.347× |
| scaleMatrix | 8 | 0 | 0 | 6.747× |
| scaleRow | 4 | 2 | 2 | 1.012× |
| stream | 14 | 0 | 0 | 4.774× |
| sub | 8 | 0 | 0 | 1.370× |
| subMatrix | 8 | 0 | 0 | 2.111× |
| sum | 18 | 1 | 3 | 2.729× |
| trace | 8 | 0 | 0 | 4.329× |
| transpose | 39 | 0 | 1 | 1.815× |
| transposeRect | 12 | 0 | 8 | 1.166× |

## Trends by size, scalar type and representation

Size is the largest logical shape dimension (matrix side for square cases, not total elements). A batched-dot size is the number of vectors. These broad buckets mix operations; consult operation tables before interpreting them.

### size_bucket

| Language | Group | Faster | Not significant | Slower | Median speedup |
|---|---|---:|---:|---:|---:|
| Zig | 1–4 | 128 | 83 | 147 | 0.999× |
| Zig | 5–16 | 197 | 46 | 159 | 1.007× |
| Zig | 17–64 | 94 | 5 | 17 | 1.525× |
| Zig | 65–256 | 74 | 3 | 3 | 2.814× |
| Zig | 257–4,096 | 100 | 7 | 3 | 3.416× |
| Zig | >4,096 | 44 | 2 | 2 | 3.910× |
| Mojo | 1–4 | 254 | 29 | 75 | 1.096× |
| Mojo | 5–16 | 323 | 15 | 64 | 1.340× |
| Mojo | 17–64 | 108 | 1 | 7 | 1.689× |
| Mojo | 65–256 | 78 | 0 | 2 | 3.925× |
| Mojo | 257–4,096 | 105 | 5 | 0 | 3.966× |
| Mojo | >4,096 | 47 | 1 | 0 | 3.940× |

### dtype

| Language | Group | Faster | Not significant | Slower | Median speedup |
|---|---|---:|---:|---:|---:|
| Zig | f32 | 304 | 85 | 168 | 1.030× |
| Zig | f64 | 333 | 61 | 163 | 1.063× |
| Mojo | f32 | 449 | 21 | 87 | 1.267× |
| Mojo | f64 | 466 | 30 | 61 | 1.286× |

### representation

| Language | Group | Faster | Not significant | Slower | Median speedup |
|---|---|---:|---:|---:|---:|
| Zig | Mat | 95 | 75 | 134 | 0.997× |
| Zig | MatView | 358 | 39 | 135 | 1.095× |
| Zig | NDArray | 14 | 0 | 0 | 5.867× |
| Zig | Vec | 20 | 12 | 10 | 1.022× |
| Zig | VecView | 19 | 2 | 1 | 3.439× |
| Zig | slice | 131 | 18 | 51 | 1.411× |
| Mojo | Mat | 227 | 28 | 49 | 1.149× |
| Mojo | MatView | 432 | 16 | 84 | 1.261× |
| Mojo | NDArray | 14 | 0 | 0 | 4.774× |
| Mojo | Vec | 42 | 0 | 0 | 1.346× |
| Mojo | VecView | 17 | 0 | 5 | 3.318× |
| Mojo | slice | 183 | 7 | 10 | 1.530× |

## Matrix multiplication: isolate traversal changes

The manual implementation also changes blocking and traversal. Large speedups against the existing implementation therefore measure a combined algorithm/layout improvement. Below, the comparator is scalar source using the same microtile traversal and allowing compiler vectorisation; this better isolates explicit SIMD. Control q-values are corrected across their own 116 comparisons.

| Language | Faster than control | Not significant | Slower than control |
|---|---:|---:|---:|
| Zig | 48 | 1 | 9 |
| Mojo | 36 | 5 | 17 |

| Language | f64 square side | Control median | Manual median | Speedup vs control | q (BH) | Outcome |
|---|---:|---:|---:|---:|---:|---|
| Zig | 16 | 270.818 ns | 220.952 ns | 1.226× | 1.87e-05 | Faster |
| Zig | 64 | 15.927 µs | 13.715 µs | 1.161× | 1.87e-05 | Faster |
| Zig | 128 | 120.287 µs | 112.710 µs | 1.067× | 1.87e-05 | Faster |
| Zig | 256 | 1.271 ms | 1.311 ms | 0.970× | 0.0158 | Slower |
| Zig | 512 | 30.227 ms | 26.665 ms | 1.134× | 0.000496 | Faster |
| Mojo | 16 | 214.980 ns | 209.037 ns | 1.028× | 0.00137 | Faster |
| Mojo | 64 | 12.964 µs | 12.394 µs | 1.046× | 0.00137 | Faster |
| Mojo | 128 | 108.256 µs | 98.954 µs | 1.094× | 0.00337 | Faster |
| Mojo | 256 | 1.026 ms | 1.107 ms | 0.927× | 0.0548 | Not significant |
| Mojo | 512 | 26.937 ms | 25.990 ms | 1.036× | 0.17 | Not significant |

## Representative wins, losses and inconclusive cases

For each language and outcome, the three examples with greatest absolute median time difference are shown. This selection highlights absolute cost rather than cherry-picking the largest ratios. Full classifications are retained in the CSV.

| Language | Case | Automatic median | Manual median | Speedup | q (BH) | Outcome |
|---|---|---:|---:|---:|---:|---|
| Zig | `bench.matmul.MatView.512.f64` | 744.877 ms | 26.665 ms | 27.934× | 1.71e-05 | Faster |
| Zig | `bench.matmul.MatView.512.f32` | 332.483 ms | 5.245 ms | 63.396× | 1.71e-05 | Faster |
| Zig | `bench.matmul.MatView.256.f64` | 29.495 ms | 1.311 ms | 22.502× | 1.71e-05 | Faster |
| Zig | `bench.choleskyReuse.MatView.512.f32` | 326.272 µs | 322.091 µs | 1.013× | 0.152 | Not significant |
| Zig | `bench.choleskyReuse.MatView.512.f64` | 728.089 µs | 729.780 µs | 0.998× | 0.917 | Not significant |
| Zig | `bench.scaleRow.MatView.512.f64` | 34.098 µs | 34.432 µs | 0.990× | 0.292 | Not significant |
| Zig | `bench.dotBatch3.slice.65537.f32` | 31.105 µs | 42.824 µs | 0.726× | 1.71e-05 | Slower |
| Zig | `bench.dotBatch3.slice.65537.f64` | 34.277 µs | 43.809 µs | 0.782× | 1.71e-05 | Slower |
| Zig | `bench.choleskyBatch16.Mat.12x12.f64` | 1.780 µs | 3.437 µs | 0.518× | 1.71e-05 | Slower |
| Mojo | `bench.matmul.MatView.512.f64` | 733.993 ms | 25.990 ms | 28.242× | 1.71e-05 | Faster |
| Mojo | `bench.matmul.MatView.512.f32` | 270.778 ms | 4.871 ms | 55.591× | 1.71e-05 | Faster |
| Mojo | `bench.matmul.MatView.256.f64` | 25.713 ms | 1.107 ms | 23.221× | 1.71e-05 | Faster |
| Mojo | `bench.addScaledRow.MatView.512.f32` | 118.002 µs | 119.082 µs | 0.991× | 0.0684 | Not significant |
| Mojo | `bench.scaleRow.MatView.512.f64` | 124.211 µs | 123.434 µs | 1.006× | 0.493 | Not significant |
| Mojo | `bench.scaleRow.MatView.512.f32` | 117.058 µs | 116.353 µs | 1.006× | 0.64 | Not significant |
| Mojo | `bench.choleskyBatch16.MatView.12x12.f64` | 2.504 µs | 3.103 µs | 0.807× | 1.71e-05 | Slower |
| Mojo | `bench.choleskyBatch16.Mat.12x12.f64` | 3.133 µs | 3.676 µs | 0.852× | 1.71e-05 | Slower |
| Mojo | `bench.choleskyBatch16.Mat.6x6.f64` | 846.157 ns | 1.380 µs | 0.613× | 1.71e-05 | Slower |

## Every case grouped by result

Compact case IDs: `bench.<operation>.<container>.<variant>.<dtype>`. The variant column retains all shape and input-pattern suffixes. Each case occurs exactly once per language.

### Zig

#### Faster

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| add | slice | f32 | `7`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| add | slice | f64 | `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| addMatrix | MatView | f32 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| addMatrix | MatView | f64 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| addScaledRow | MatView | f32 | `33`, `128` |
| addScaledRow | MatView | f64 | `33`, `128` |
| allFinite | slice | f32 | `33`, `4096`, `65537` |
| allFinite | slice | f64 | `33`, `4096`, `65537` |
| axpy | Vec | f32 | `2` |
| axpy | Vec | f64 | `3`, `4` |
| axpy | slice | f32 | `33`, `4096`, `65537` |
| axpy | slice | f64 | `33`, `4096`, `65537` |
| cholesky | Mat | f32 | `6`, `8`, `6x6.signed_alternating` |
| cholesky | Mat | f64 | `3`, `4`, `3x3.signed_alternating` |
| cholesky | MatView | f32 | `6`, `8`, `12`, `6x6.signed_alternating`, `12x12.signed_alternating`, `16`, `32`, `64`, `128`, `256`, `512` |
| cholesky | MatView | f64 | `64`, `128`, `256`, `512` |
| choleskyBatch16 | Mat | f64 | `4x4` |
| choleskyBatch16 | MatView | f32 | `2x2` |
| choleskyReuse | MatView | f32 | `256` |
| det | Mat | f64 | `4x4` |
| div | slice | f32 | `33`, `4096`, `65537` |
| div | slice | f64 | `33`, `4096`, `65537` |
| divMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| divMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| dot | Vec | f32 | `6`, `8`, `12`, `16` |
| dot | Vec | f64 | `4`, `6`, `8`, `12`, `16` |
| dot | VecView | f32 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| dot | VecView | f64 | `1`, `3`, `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| dotBatch3 | slice | f64 | `3` |
| factorCholesky | Mat | f32 | `6x6`, `8x8`, `12x12` |
| factorCholesky | Mat | f64 | `4x4` |
| factorCholesky | MatView | f32 | `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorCholesky | MatView | f64 | `8x8`, `64`, `128`, `256`, `512` |
| factorLU | Mat | f32 | `3x3`, `4x4`, `8x8`, `12x12` |
| factorLU | Mat | f64 | `4x4`, `6x6`, `8x8`, `12x12` |
| factorLU | MatView | f32 | `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorLU | MatView | f64 | `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| fill | slice | f32 | `4096`, `65537` |
| fill | slice | f64 | `33`, `4096`, `65537` |
| fillMatrix | MatView | f32 | `33`, `128` |
| fillMatrix | MatView | f64 | `33` |
| gauss | Mat | f32 | `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| gauss | Mat | f64 | `3`, `4`, `12`, `12x12.pivot_required`, `3x3.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `12x12.dense_random` |
| gauss | MatView | f32 | `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| gauss | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| inv | Mat | f32 | `4x4` |
| inv | Mat | f64 | `3x3` |
| lu | Mat | f32 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| lu | Mat | f64 | `3`, `4`, `3x3.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| lu | MatView | f32 | `2`, `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `128`, `256`, `512` |
| lu | MatView | f64 | `2`, `4`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `128`, `256`, `512` |
| luBatch16 | MatView | f32 | `2x2`, `4x4`, `6x6`, `8x8` |
| luBatch16 | MatView | f64 | `2x2`, `3x3`, `4x4` |
| luReuse | MatView | f32 | `2`, `3`, `4`, `256`, `512` |
| luReuse | MatView | f64 | `2`, `3`, `4`, `64`, `128`, `256`, `512` |
| matmul | Mat | f32 | `4` |
| matmul | Mat | f64 | `3`, `3x3.signed_alternating` |
| matmul | MatView | f32 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512` |
| matmul | MatView | f64 | `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512` |
| matmulRect | Mat | f32 | `12x6x3` |
| matmulRect | Mat | f64 | `12x6x3` |
| matmulRect | MatView | f32 | `6x12x8`, `32x128x16`, `128x32x64` |
| matmulRect | MatView | f64 | `2x3x4`, `6x12x8`, `32x128x16`, `128x32x64` |
| matrixAllFinite | MatView | f32 | `3`, `33`, `128`, `512` |
| matrixAllFinite | MatView | f64 | `3`, `33`, `128`, `512` |
| matrixMaxAbs | MatView | f32 | `33`, `128`, `512` |
| matrixMaxAbs | MatView | f64 | `33`, `128`, `512` |
| matrixNorm | MatView | f32 | `3`, `33`, `128`, `512` |
| matrixNorm | MatView | f64 | `33`, `128`, `512` |
| matvec | Mat | f32 | `2` |
| matvec | Mat | f64 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| matvec | MatView | f32 | `2`, `3`, `4`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| matvec | MatView | f64 | `2`, `3`, `4`, `6`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| matvecRect | Mat | f32 | `3x2x3`, `4x8x3` |
| matvecRect | Mat | f64 | `3x2x3`, `4x8x3`, `6x12x8`, `12x6x3` |
| matvecRect | MatView | f32 | `2x3x4`, `4x8x3`, `6x12x8` |
| matvecRect | MatView | f64 | `3x2x3`, `4x8x3`, `6x12x8`, `12x6x3` |
| max | slice | f32 | `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| max | slice | f64 | `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| maxAbs | slice | f32 | `33`, `4096`, `65537` |
| maxAbs | slice | f64 | `33`, `4096`, `65537` |
| mean | slice | f32 | `33`, `4096`, `65537` |
| mean | slice | f64 | `3`, `33`, `4096`, `65537` |
| min | slice | f32 | `3`, `33`, `4096`, `65537` |
| min | slice | f64 | `3`, `33`, `4096`, `65537` |
| mul | slice | f32 | `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| mul | slice | f64 | `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| mulMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| mulMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| normL1 | slice | f32 | `33`, `4096`, `65537` |
| normL1 | slice | f64 | `33`, `4096`, `65537` |
| normL2 | Vec | f32 | `6`, `8`, `12`, `16` |
| normL2 | Vec | f64 | `6`, `8`, `12`, `16` |
| normL2 | slice | f32 | `33`, `4096`, `65537` |
| normL2 | slice | f64 | `33`, `4096`, `65537` |
| normL2Square | slice | f32 | `3`, `33`, `4096`, `65537` |
| normL2Square | slice | f64 | `33`, `4096`, `65537` |
| outer | Mat | f32 | `3x3`, `6x6`, `12x12` |
| outer | Mat | f64 | `3x3`, `6x6`, `12x12` |
| outer | MatView | f32 | `3x3`, `6x6`, `12x12`, `3`, `33`, `128`, `512` |
| outer | MatView | f64 | `3x3`, `6x6`, `12x12`, `3`, `33`, `128`, `512` |
| outerAdd | Mat | f32 | `2`, `3`, `4` |
| outerAdd | Mat | f64 | `2`, `3`, `12` |
| outerAdd | MatView | f32 | `3`, `4`, `6`, `8`, `12`, `33`, `128`, `512` |
| outerAdd | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `33`, `128`, `512` |
| permute | slice | f32 | `4096` |
| permute | slice | f64 | `4096` |
| rowops | Mat | f32 | `2`, `3`, `4`, `8` |
| rowops | Mat | f64 | `2`, `3`, `4`, `8`, `12` |
| rowops | MatView | f64 | `2`, `4`, `6`, `8`, `12` |
| rowopsRect | Mat | f32 | `3x2x3` |
| rowopsRect | Mat | f64 | `3x2x3`, `4x8x3`, `6x12x8` |
| rowopsRect | MatView | f32 | `3x2x3`, `4x8x3`, `6x12x8`, `12x6x3` |
| rowopsRect | MatView | f64 | `3x2x3`, `6x12x8` |
| scale | slice | f32 | `4096`, `65537` |
| scale | slice | f64 | `33`, `4096`, `65537` |
| scaleMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| scaleMatrix | MatView | f64 | `33`, `128`, `512` |
| scaleRow | MatView | f32 | `33`, `128` |
| scaleRow | MatView | f64 | `33`, `128` |
| stream | NDArray | f32 | `256`, `32x32`, `8x8x8`, `4x8x8x8`, `2x4x8x8x8`, `8x8x16`, `4x8x8x4` |
| stream | NDArray | f64 | `256`, `32x32`, `8x8x8`, `4x8x8x8`, `2x4x8x8x8`, `8x8x16`, `4x8x8x4` |
| sub | slice | f32 | `33`, `4096`, `65537` |
| sub | slice | f64 | `33`, `4096`, `65537` |
| subMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| subMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| sum | slice | f32 | `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| sum | slice | f64 | `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| trace | MatView | f32 | `128`, `512` |
| trace | MatView | f64 | `33`, `128`, `512` |
| transpose | Mat | f32 | `2`, `3`, `6` |
| transpose | Mat | f64 | `2`, `3`, `12` |
| transpose | MatView | f32 | `4`, `6`, `128`, `256`, `512`, `1024` |
| transpose | MatView | f64 | `4`, `6`, `12`, `64`, `127`, `128`, `256`, `512`, `1024` |
| transposeRect | Mat | f32 | `4x8x3` |
| transposeRect | Mat | f64 | `3x2x3` |
| transposeRect | MatView | f32 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8` |
| transposeRect | MatView | f64 | `2x3x4`, `3x2x3` |

#### Not significant

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| add | slice | f32 | `16` |
| addScaledRow | MatView | f32 | `512` |
| addScaledRow | MatView | f64 | `512` |
| axpy | Vec | f32 | `3`, `4`, `8`, `16` |
| axpy | Vec | f64 | `2`, `6`, `8`, `16` |
| axpy | slice | f64 | `3` |
| choleskyBatch16 | Mat | f32 | `3x3`, `4x4`, `6x6`, `8x8` |
| choleskyBatch16 | Mat | f64 | `2x2`, `3x3` |
| choleskyBatch16 | MatView | f64 | `3x3` |
| choleskyReuse | Mat | f32 | `2`, `3`, `4`, `6`, `8` |
| choleskyReuse | Mat | f64 | `2`, `4` |
| choleskyReuse | MatView | f32 | `2`, `3`, `6`, `512` |
| choleskyReuse | MatView | f64 | `3`, `128`, `256`, `512` |
| det | Mat | f32 | `2x2`, `4x4` |
| dot | Vec | f32 | `2`, `4` |
| dot | VecView | f32 | `1`, `3` |
| factorCholesky | MatView | f64 | `32` |
| factorLU | Mat | f32 | `6x6` |
| factorLU | MatView | f64 | `2x2`, `3x3` |
| fill | slice | f64 | `3` |
| fillMatrix | MatView | f32 | `3` |
| fillMatrix | MatView | f64 | `512` |
| gauss | Mat | f64 | `3x3.pivot_required` |
| gauss | MatView | f32 | `3` |
| inv | Mat | f64 | `2x2` |
| lu | Mat | f32 | `6`, `6x6.signed_alternating` |
| lu | MatView | f32 | `3` |
| lu | MatView | f64 | `3` |
| luBatch16 | Mat | f32 | `3x3`, `4x4`, `6x6` |
| luBatch16 | Mat | f64 | `2x2`, `3x3`, `4x4` |
| luBatch16 | MatView | f32 | `3x3` |
| luReuse | Mat | f32 | `3`, `4`, `6` |
| luReuse | Mat | f64 | `2`, `3`, `4` |
| luReuse | MatView | f32 | `6`, `8`, `64`, `128` |
| matmul | Mat | f32 | `2`, `3`, `8`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| matmul | Mat | f64 | `3x3.pivot_required`, `3x3.dense_random` |
| matmulRect | Mat | f32 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8` |
| matmulRect | Mat | f64 | `2x3x4` |
| matrixNorm | MatView | f64 | `3` |
| matvec | Mat | f32 | `3`, `4`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matvec | Mat | f64 | `3`, `4`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matvec | MatView | f64 | `8` |
| matvecRect | Mat | f32 | `2x3x4`, `12x6x3` |
| matvecRect | MatView | f32 | `3x2x3`, `12x6x3` |
| matvecRect | MatView | f64 | `2x3x4` |
| max | slice | f64 | `3`, `7`, `16` |
| mean | slice | f32 | `3` |
| mul | slice | f32 | `16`, `31` |
| normL1 | slice | f64 | `3` |
| normL2 | Vec | f64 | `3`, `4` |
| outerAdd | Mat | f32 | `6` |
| outerAdd | Mat | f64 | `6` |
| permute | slice | f32 | `65537` |
| permute | slice | f64 | `65537` |
| rowops | Mat | f32 | `12` |
| rowops | Mat | f64 | `6` |
| rowops | MatView | f64 | `3` |
| rowopsRect | Mat | f32 | `2x3x4`, `4x8x3` |
| rowopsRect | MatView | f32 | `2x3x4` |
| rowopsRect | MatView | f64 | `12x6x3` |
| scale | slice | f32 | `33` |
| scaleRow | MatView | f32 | `512` |
| scaleRow | MatView | f64 | `512` |
| sum | slice | f32 | `1`, `16` |
| sum | slice | f64 | `1`, `3`, `16` |
| trace | MatView | f32 | `3`, `33` |
| transpose | Mat | f32 | `4` |
| transpose | Mat | f64 | `8` |
| transpose | MatView | f32 | `3` |
| transpose | MatView | f64 | `3` |
| transposeRect | Mat | f32 | `3x2x3`, `12x6x3` |
| transposeRect | MatView | f32 | `12x6x3` |

#### Slower

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| add | slice | f32 | `1`, `3` |
| add | slice | f64 | `1`, `3`, `7`, `16`, `31` |
| addScaledRow | MatView | f32 | `3` |
| addScaledRow | MatView | f64 | `3` |
| allFinite | slice | f32 | `3` |
| allFinite | slice | f64 | `3` |
| axpy | Vec | f32 | `6`, `12` |
| axpy | Vec | f64 | `12` |
| axpy | slice | f32 | `3` |
| cholesky | Mat | f32 | `2`, `3`, `4`, `12`, `3x3.signed_alternating`, `12x12.signed_alternating` |
| cholesky | Mat | f64 | `2`, `6`, `8`, `12`, `6x6.signed_alternating`, `12x12.signed_alternating` |
| cholesky | MatView | f32 | `2`, `3`, `4`, `3x3.signed_alternating` |
| cholesky | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `16`, `32` |
| choleskyBatch16 | Mat | f32 | `2x2`, `12x12` |
| choleskyBatch16 | Mat | f64 | `6x6`, `8x8`, `12x12` |
| choleskyBatch16 | MatView | f32 | `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| choleskyBatch16 | MatView | f64 | `2x2`, `4x4`, `6x6`, `8x8`, `12x12` |
| choleskyReuse | Mat | f32 | `12` |
| choleskyReuse | Mat | f64 | `3`, `6`, `8`, `12` |
| choleskyReuse | MatView | f32 | `4`, `8`, `12`, `16`, `32`, `64`, `128` |
| choleskyReuse | MatView | f64 | `2`, `4`, `6`, `8`, `12`, `16`, `32`, `64` |
| det | Mat | f32 | `3x3` |
| det | Mat | f64 | `2x2`, `3x3` |
| div | slice | f32 | `3` |
| div | slice | f64 | `3` |
| dot | Vec | f32 | `3` |
| dot | Vec | f64 | `2`, `3` |
| dot | VecView | f32 | `7` |
| dotBatch3 | slice | f32 | `3`, `33`, `4096`, `65537` |
| dotBatch3 | slice | f64 | `33`, `4096`, `65537` |
| factorCholesky | Mat | f32 | `2x2`, `3x3`, `4x4` |
| factorCholesky | Mat | f64 | `2x2`, `3x3`, `6x6`, `8x8`, `12x12` |
| factorCholesky | MatView | f32 | `2x2`, `3x3`, `4x4`, `6x6` |
| factorCholesky | MatView | f64 | `2x2`, `3x3`, `4x4`, `6x6`, `12x12`, `16` |
| factorLU | Mat | f32 | `2x2` |
| factorLU | Mat | f64 | `2x2`, `3x3` |
| factorLU | MatView | f32 | `2x2`, `3x3` |
| fill | slice | f32 | `3`, `33` |
| fillMatrix | MatView | f32 | `512` |
| fillMatrix | MatView | f64 | `3`, `128` |
| gauss | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| gauss | Mat | f64 | `2`, `6`, `8`, `6x6.pivot_required`, `6x6.signed_alternating`, `6x6.dense_random` |
| gauss | MatView | f32 | `2`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| gauss | MatView | f64 | `3x3.pivot_required` |
| inv | Mat | f32 | `2x2`, `3x3` |
| inv | Mat | f64 | `4x4` |
| lu | Mat | f32 | `2`, `3`, `4`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| lu | Mat | f64 | `2`, `6`, `8`, `12`, `6x6.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| lu | MatView | f32 | `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| lu | MatView | f64 | `6`, `3x3.pivot_required` |
| luBatch16 | Mat | f32 | `2x2`, `8x8`, `12x12` |
| luBatch16 | Mat | f64 | `6x6`, `8x8`, `12x12` |
| luBatch16 | MatView | f32 | `12x12` |
| luBatch16 | MatView | f64 | `6x6`, `8x8`, `12x12` |
| luReuse | Mat | f32 | `2`, `8`, `12` |
| luReuse | Mat | f64 | `6`, `8`, `12` |
| luReuse | MatView | f32 | `12`, `16`, `32` |
| luReuse | MatView | f64 | `6`, `8`, `12`, `16`, `32` |
| matmul | Mat | f32 | `6`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| matmul | Mat | f64 | `2`, `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| matmul | MatView | f32 | `2`, `3`, `4`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matmul | MatView | f64 | `2`, `3`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| matmulRect | Mat | f64 | `3x2x3`, `4x8x3`, `6x12x8` |
| matmulRect | MatView | f32 | `2x3x4`, `3x2x3`, `4x8x3`, `12x6x3` |
| matmulRect | MatView | f64 | `3x2x3`, `4x8x3`, `12x6x3` |
| matrixMaxAbs | MatView | f32 | `3` |
| matrixMaxAbs | MatView | f64 | `3` |
| matvec | Mat | f32 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| matvec | Mat | f64 | `2` |
| matvec | MatView | f32 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| matvecRect | Mat | f32 | `6x12x8` |
| matvecRect | Mat | f64 | `2x3x4` |
| max | slice | f32 | `1`, `3`, `7`, `16` |
| max | slice | f64 | `1`, `31` |
| maxAbs | slice | f32 | `3` |
| maxAbs | slice | f64 | `3` |
| mul | slice | f32 | `1`, `3`, `7` |
| mul | slice | f64 | `1`, `3`, `7`, `16` |
| normL1 | slice | f32 | `3` |
| normL2 | Vec | f32 | `2`, `3`, `4` |
| normL2 | Vec | f64 | `2` |
| normL2 | slice | f32 | `3` |
| normL2 | slice | f64 | `3` |
| normL2Square | slice | f64 | `3` |
| outerAdd | Mat | f32 | `8`, `12` |
| outerAdd | Mat | f64 | `4`, `8` |
| outerAdd | MatView | f32 | `2` |
| permute | slice | f32 | `3`, `33` |
| permute | slice | f64 | `3`, `33` |
| rowops | Mat | f32 | `6` |
| rowops | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12` |
| rowopsRect | Mat | f32 | `6x12x8`, `12x6x3` |
| rowopsRect | Mat | f64 | `2x3x4`, `12x6x3` |
| rowopsRect | MatView | f64 | `2x3x4`, `4x8x3` |
| scale | slice | f32 | `3` |
| scale | slice | f64 | `3` |
| scaleMatrix | MatView | f64 | `3` |
| scaleRow | MatView | f32 | `3` |
| scaleRow | MatView | f64 | `3` |
| sub | slice | f32 | `3` |
| sub | slice | f64 | `3` |
| sum | slice | f32 | `3`, `7` |
| sum | slice | f64 | `7` |
| trace | MatView | f64 | `3` |
| transpose | Mat | f32 | `8`, `12` |
| transpose | Mat | f64 | `4`, `6` |
| transpose | MatView | f32 | `2`, `8`, `12`, `16`, `32`, `64`, `127` |
| transpose | MatView | f64 | `2`, `8`, `16`, `32` |
| transposeRect | Mat | f32 | `2x3x4`, `6x12x8` |
| transposeRect | Mat | f64 | `2x3x4`, `4x8x3`, `6x12x8`, `12x6x3` |
| transposeRect | MatView | f64 | `4x8x3`, `6x12x8`, `12x6x3` |

### Mojo

#### Faster

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| add | slice | f32 | `1`, `3`, `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| add | slice | f64 | `1`, `3`, `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| addMatrix | MatView | f32 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| addMatrix | MatView | f64 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| addScaledRow | MatView | f32 | `3` |
| addScaledRow | MatView | f64 | `3`, `33`, `128` |
| allFinite | slice | f32 | `3`, `33`, `4096`, `65537` |
| allFinite | slice | f64 | `3`, `33`, `4096`, `65537` |
| axpy | Vec | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `16` |
| axpy | Vec | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `16` |
| axpy | slice | f32 | `3`, `33`, `4096`, `65537` |
| axpy | slice | f64 | `3`, `33`, `4096`, `65537` |
| cholesky | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating` |
| cholesky | Mat | f64 | `2`, `3`, `4`, `3x3.signed_alternating` |
| cholesky | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `16`, `32`, `64`, `128`, `256`, `512` |
| cholesky | MatView | f64 | `2`, `3`, `4`, `6`, `12`, `3x3.signed_alternating`, `6x6.signed_alternating`, `16`, `32`, `64`, `128`, `256`, `512` |
| choleskyBatch16 | Mat | f32 | `8x8` |
| choleskyReuse | Mat | f32 | `8` |
| choleskyReuse | Mat | f64 | `3` |
| choleskyReuse | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `64`, `128`, `256`, `512` |
| choleskyReuse | MatView | f64 | `2`, `3`, `4`, `128`, `256`, `512` |
| det | Mat | f32 | `2x2`, `4x4` |
| det | Mat | f64 | `2x2`, `4x4` |
| div | slice | f32 | `3`, `33`, `4096`, `65537` |
| div | slice | f64 | `3`, `33`, `4096`, `65537` |
| divMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| divMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| dot | Vec | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `16` |
| dot | Vec | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `16` |
| dot | VecView | f32 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| dot | VecView | f64 | `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| dotBatch3 | slice | f32 | `3`, `33` |
| dotBatch3 | slice | f64 | `3`, `33`, `4096`, `65537` |
| factorCholesky | Mat | f32 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| factorCholesky | Mat | f64 | `2x2`, `4x4`, `6x6`, `8x8`, `12x12` |
| factorCholesky | MatView | f32 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorCholesky | MatView | f64 | `2x2`, `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorLU | Mat | f32 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| factorLU | Mat | f64 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| factorLU | MatView | f32 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorLU | MatView | f64 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| fill | slice | f32 | `3`, `33`, `4096`, `65537` |
| fill | slice | f64 | `3`, `33`, `4096`, `65537` |
| fillMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| fillMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| gauss | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| gauss | Mat | f64 | `3`, `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| gauss | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| gauss | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| inv | Mat | f32 | `2x2`, `4x4` |
| inv | Mat | f64 | `2x2`, `4x4` |
| lu | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| lu | Mat | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| lu | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `128`, `256`, `512` |
| lu | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `128`, `256`, `512` |
| luBatch16 | Mat | f32 | `8x8` |
| luBatch16 | MatView | f32 | `6x6` |
| luReuse | Mat | f64 | `3` |
| luReuse | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `128`, `256`, `512` |
| luReuse | MatView | f64 | `2`, `3`, `4`, `6`, `64`, `128`, `256`, `512` |
| matmul | Mat | f32 | `2`, `3`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| matmul | Mat | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| matmul | MatView | f32 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512` |
| matmul | MatView | f64 | `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512` |
| matmulRect | Mat | f32 | `2x3x4`, `4x8x3`, `6x12x8` |
| matmulRect | Mat | f64 | `3x2x3`, `4x8x3`, `6x12x8`, `12x6x3` |
| matmulRect | MatView | f32 | `6x12x8`, `32x128x16`, `128x32x64` |
| matmulRect | MatView | f64 | `2x3x4`, `6x12x8`, `32x128x16`, `128x32x64` |
| matrixAllFinite | MatView | f32 | `3`, `33`, `128`, `512` |
| matrixAllFinite | MatView | f64 | `3`, `33`, `128`, `512` |
| matrixMaxAbs | MatView | f32 | `3`, `33`, `128`, `512` |
| matrixMaxAbs | MatView | f64 | `3`, `33`, `128`, `512` |
| matrixNorm | MatView | f32 | `3`, `33`, `128`, `512` |
| matrixNorm | MatView | f64 | `3`, `33`, `128`, `512` |
| matvec | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| matvec | Mat | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| matvec | MatView | f32 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| matvec | MatView | f64 | `3`, `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| matvecRect | Mat | f32 | `4x8x3`, `6x12x8` |
| matvecRect | Mat | f64 | `2x3x4`, `4x8x3`, `6x12x8`, `12x6x3` |
| matvecRect | MatView | f32 | `4x8x3`, `6x12x8`, `12x6x3` |
| matvecRect | MatView | f64 | `4x8x3`, `6x12x8`, `12x6x3` |
| max | slice | f32 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| max | slice | f64 | `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| maxAbs | slice | f32 | `3`, `33`, `4096`, `65537` |
| maxAbs | slice | f64 | `3`, `33`, `4096`, `65537` |
| mean | slice | f32 | `33`, `4096`, `65537` |
| mean | slice | f64 | `3`, `33`, `4096`, `65537` |
| min | slice | f32 | `33`, `4096`, `65537` |
| min | slice | f64 | `33`, `4096`, `65537` |
| mul | slice | f32 | `1`, `3`, `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| mul | slice | f64 | `1`, `3`, `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| mulMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| mulMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| normL1 | slice | f32 | `3`, `33`, `4096`, `65537` |
| normL1 | slice | f64 | `3`, `33`, `4096`, `65537` |
| normL2 | Vec | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `16` |
| normL2 | Vec | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `16` |
| normL2 | slice | f32 | `33`, `4096`, `65537` |
| normL2 | slice | f64 | `33`, `4096`, `65537` |
| normL2Square | slice | f32 | `33`, `4096`, `65537` |
| normL2Square | slice | f64 | `3`, `33`, `4096`, `65537` |
| outer | Mat | f32 | `3x3`, `6x6`, `12x12` |
| outer | Mat | f64 | `12x12` |
| outer | MatView | f32 | `3x3`, `6x6`, `12x12`, `3`, `33`, `128`, `512` |
| outer | MatView | f64 | `3x3`, `6x6`, `12x12`, `3`, `33`, `128`, `512` |
| outerAdd | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `12` |
| outerAdd | Mat | f64 | `2`, `3`, `4`, `6`, `12` |
| outerAdd | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `33`, `128`, `512` |
| outerAdd | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `33`, `128`, `512` |
| permute | slice | f32 | `3`, `33`, `4096`, `65537` |
| permute | slice | f64 | `3`, `33`, `4096`, `65537` |
| rowops | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `12` |
| rowops | Mat | f64 | `2`, `3`, `4`, `6`, `12` |
| rowops | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12` |
| rowops | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12` |
| rowopsRect | Mat | f32 | `4x8x3`, `12x6x3` |
| rowopsRect | Mat | f64 | `4x8x3`, `6x12x8` |
| rowopsRect | MatView | f32 | `2x3x4`, `4x8x3`, `12x6x3` |
| rowopsRect | MatView | f64 | `2x3x4`, `4x8x3`, `6x12x8` |
| scale | slice | f32 | `3`, `33`, `4096`, `65537` |
| scale | slice | f64 | `3`, `33`, `4096`, `65537` |
| scaleMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| scaleMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| scaleRow | MatView | f32 | `3` |
| scaleRow | MatView | f64 | `3`, `33`, `128` |
| stream | NDArray | f32 | `256`, `32x32`, `8x8x8`, `4x8x8x8`, `2x4x8x8x8`, `8x8x16`, `4x8x8x4` |
| stream | NDArray | f64 | `256`, `32x32`, `8x8x8`, `4x8x8x8`, `2x4x8x8x8`, `8x8x16`, `4x8x8x4` |
| sub | slice | f32 | `3`, `33`, `4096`, `65537` |
| sub | slice | f64 | `3`, `33`, `4096`, `65537` |
| subMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| subMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| sum | slice | f32 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| sum | slice | f64 | `1`, `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| trace | MatView | f32 | `3`, `33`, `128`, `512` |
| trace | MatView | f64 | `3`, `33`, `128`, `512` |
| transpose | Mat | f32 | `3`, `4`, `6`, `8`, `12` |
| transpose | Mat | f64 | `2`, `3`, `4`, `6`, `8`, `12` |
| transpose | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| transpose | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| transposeRect | Mat | f32 | `2x3x4`, `3x2x3`, `4x8x3` |
| transposeRect | Mat | f64 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8`, `12x6x3` |
| transposeRect | MatView | f64 | `2x3x4`, `4x8x3`, `6x12x8`, `12x6x3` |

#### Not significant

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| addScaledRow | MatView | f32 | `512` |
| addScaledRow | MatView | f64 | `512` |
| cholesky | Mat | f64 | `6`, `8`, `12`, `6x6.signed_alternating`, `12x12.signed_alternating` |
| cholesky | MatView | f64 | `8`, `12x12.signed_alternating` |
| choleskyBatch16 | Mat | f32 | `6x6` |
| choleskyBatch16 | Mat | f64 | `3x3`, `4x4` |
| choleskyBatch16 | MatView | f32 | `2x2` |
| choleskyReuse | Mat | f32 | `6` |
| choleskyReuse | Mat | f64 | `4` |
| choleskyReuse | MatView | f64 | `6` |
| det | Mat | f64 | `3x3` |
| dotBatch3 | slice | f32 | `4096`, `65537` |
| factorCholesky | Mat | f64 | `3x3` |
| factorCholesky | MatView | f64 | `3x3` |
| gauss | Mat | f64 | `3x3.pivot_required` |
| luBatch16 | Mat | f32 | `6x6` |
| luBatch16 | Mat | f64 | `3x3`, `4x4` |
| luBatch16 | MatView | f32 | `8x8` |
| luReuse | Mat | f32 | `3`, `4`, `6`, `8` |
| luReuse | Mat | f64 | `4` |
| luReuse | MatView | f32 | `64` |
| matmulRect | Mat | f64 | `2x3x4` |
| matvec | MatView | f64 | `2`, `3x3.pivot_required`, `3x3.signed_alternating` |
| matvecRect | Mat | f32 | `2x3x4`, `3x2x3` |
| matvecRect | MatView | f32 | `2x3x4` |
| max | slice | f64 | `1`, `3` |
| normL2 | slice | f64 | `3` |
| normL2Square | slice | f32 | `3` |
| outer | Mat | f64 | `3x3`, `6x6` |
| rowopsRect | Mat | f32 | `2x3x4` |
| rowopsRect | Mat | f64 | `2x3x4` |
| rowopsRect | MatView | f32 | `3x2x3` |
| scaleRow | MatView | f32 | `512` |
| scaleRow | MatView | f64 | `512` |
| sum | slice | f32 | `1` |

#### Slower

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| addScaledRow | MatView | f32 | `33`, `128` |
| choleskyBatch16 | Mat | f32 | `2x2`, `3x3`, `4x4`, `12x12` |
| choleskyBatch16 | Mat | f64 | `2x2`, `6x6`, `8x8`, `12x12` |
| choleskyBatch16 | MatView | f32 | `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| choleskyBatch16 | MatView | f64 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| choleskyReuse | Mat | f32 | `2`, `3`, `4`, `12` |
| choleskyReuse | Mat | f64 | `2`, `6`, `8`, `12` |
| choleskyReuse | MatView | f32 | `12`, `16`, `32` |
| choleskyReuse | MatView | f64 | `8`, `12`, `16`, `32`, `64` |
| det | Mat | f32 | `3x3` |
| dot | VecView | f32 | `1`, `3`, `7` |
| dot | VecView | f64 | `1`, `3` |
| gauss | Mat | f32 | `3x3.pivot_required` |
| gauss | Mat | f64 | `2` |
| inv | Mat | f32 | `3x3` |
| inv | Mat | f64 | `3x3` |
| luBatch16 | Mat | f32 | `2x2`, `3x3`, `4x4`, `12x12` |
| luBatch16 | Mat | f64 | `2x2`, `6x6`, `8x8`, `12x12` |
| luBatch16 | MatView | f32 | `2x2`, `3x3`, `4x4`, `12x12` |
| luBatch16 | MatView | f64 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| luReuse | Mat | f32 | `2`, `12` |
| luReuse | Mat | f64 | `2`, `6`, `8`, `12` |
| luReuse | MatView | f32 | `12`, `16`, `32` |
| luReuse | MatView | f64 | `8`, `12`, `16`, `32` |
| matmul | Mat | f32 | `4` |
| matmul | MatView | f32 | `2`, `3`, `4`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matmul | MatView | f64 | `2`, `3`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| matmulRect | Mat | f32 | `3x2x3`, `12x6x3` |
| matmulRect | MatView | f32 | `2x3x4`, `3x2x3`, `4x8x3`, `12x6x3` |
| matmulRect | MatView | f64 | `3x2x3`, `4x8x3`, `12x6x3` |
| matvec | MatView | f32 | `2`, `3`, `4`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matvecRect | Mat | f32 | `12x6x3` |
| matvecRect | Mat | f64 | `3x2x3` |
| matvecRect | MatView | f32 | `3x2x3` |
| matvecRect | MatView | f64 | `2x3x4`, `3x2x3` |
| max | slice | f32 | `1`, `3`, `7` |
| mean | slice | f32 | `3` |
| min | slice | f32 | `3` |
| min | slice | f64 | `3` |
| normL2 | slice | f32 | `3` |
| outerAdd | Mat | f64 | `8` |
| rowops | Mat | f64 | `8` |
| rowopsRect | Mat | f32 | `3x2x3`, `6x12x8` |
| rowopsRect | Mat | f64 | `3x2x3`, `12x6x3` |
| rowopsRect | MatView | f32 | `6x12x8` |
| rowopsRect | MatView | f64 | `3x2x3`, `12x6x3` |
| scaleRow | MatView | f32 | `33`, `128` |
| sum | slice | f32 | `3`, `7` |
| sum | slice | f64 | `3` |
| transpose | Mat | f32 | `2` |
| transposeRect | Mat | f32 | `6x12x8`, `12x6x3` |
| transposeRect | MatView | f32 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8`, `12x6x3` |
| transposeRect | MatView | f64 | `3x2x3` |

## Data and reproduction

- [Per-case statistical CSV](../benchmarks/results/simd-rerun-open.ranksum.csv) with p, BH/BY q, rank probability, medians, bounds and classifications.
- [Full statistical JSON](../benchmarks/results/simd-rerun-open.ranksum.json) including controls and raw-file SHA-256 hashes.
- Analysis: `.venv/bin/python tools/analyze_simd_performance.py --prefix simd-rerun-open --bits 256`.
- Benchmark: `.venv/bin/python tools/run_simd_benchmarks.py --label-prefix simd-rerun-open --simd-bits 256 --samples 10 --target-ms 10 --include-slow`.
- Raw outputs remain ignored by Git; reports are explicitly requested machine-specific snapshots. Public scalar defaults and 256-bit SIMD implementations are unchanged.
