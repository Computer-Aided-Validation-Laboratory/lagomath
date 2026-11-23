# 512-bit AVX-512 manual SIMD: Wilcoxon rank-sum analysis

Dataset: `simd-512-ranksum`, AMD Ryzen 7 8845HS; 1,114 workloads in each of Zig and Mojo. Each comparison uses ten automatic and ten manual timing samples.

Measured window (UTC, including traversal controls): 2026-11-21T14:00:06.741595+00:00 to 2026-11-21T14:19:33.402198+00:00. SciPy 1.18.1.

## Statistical method

- Two-sided Wilcoxon rank-sum / Mann–Whitney U test on `elapsed_ns / repetitions`, treating the two implementations as independent samples. This is the rank-sum test, not the paired Wilcoxon signed-rank test. No normal distribution of timings is assumed.
- Exact U distribution when all 20 observations are distinct; with ties, enumerate all 184,756 allocations of the 20 observations into groups of ten using an exact permutation test of U. No normal approximation is used. The CSV records the method used for every case.
- Primary threshold: Benjamini–Hochberg adjusted p-value (`q_bh`) < 0.05 across all 2,228 language/workload comparisons for this width. The 116 matching-traversal controls form a separate test family. Raw p-value and more conservative Benjamini–Yekutieli results are also reported.
- Significant cases are labelled faster/slower only when median and rank directions agree. “Not significant” means insufficient evidence of a distribution difference, not equivalent speed. “Not faster” includes both this group and significant slowdowns.
- Speedup = automatic median / manual median. Rank effect size `P(manual faster)` counts all cross-sample pairs, with half weight for ties. Neither statistical significance nor this probability implies a useful absolute saving.
- These are sequential batches from one run per implementation, not ten independent process runs. Thermal/frequency drift and serial correlation can violate independence; the tests cannot remove run-order bias. BH assumes independent or suitable positively dependent tests; BY is included as sensitivity to dependence between cases. Neither adjustment repairs dependence within timing samples.
- Zig ReleaseFast and Mojo `-O3`, native CPU target, FP contraction disabled; compiler automatic vectorisation enabled. Manual width: 16 f32 / 8 f64 lanes. Allocation/JSON/setup excluded; dispatch, barriers and case-specific resets/copies included. No suspend detected.
- Sample bounds are batch-average timings. The previous min/max-overlap classification has been replaced by the statistical rule above.

References: [SciPy Mann–Whitney U](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mannwhitneyu.html), [SciPy multiple-test correction](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.false_discovery_control.html).

## Counts

| Language | Significant faster | Not significant | Significant slower | Not faster |
|---|---:|---:|---:|---:|
| Zig | 662 | 70 | 382 | 452 |
| Mojo | 667 | 122 | 325 | 447 |

Sensitivity to multiple-testing correction (columns retain the same directional classification):

| Language / correction | Faster | Not significant | Slower |
|---|---:|---:|---:|
| Zig / Unadjusted p < 0.05 | 662 | 70 | 382 |
| Zig / BH q < 0.05 (primary) | 662 | 70 | 382 |
| Zig / BY q < 0.05 | 652 | 104 | 358 |
| Mojo / Unadjusted p < 0.05 | 667 | 122 | 325 |
| Mojo / BH q < 0.05 (primary) | 667 | 122 | 325 |
| Mojo / BY q < 0.05 | 633 | 180 | 301 |

AVX-512 instruction check: full-width ZMM arithmetic was observed in both manual benchmark binaries. [Local instruction audit](../benchmarks/results/simd-512-ranksum.instruction-audit.json).


## Findings and practical interpretation

- **Zig size trend:** dimensions up to 16 have 350/760 significant wins and 346 slowdowns; dimensions above 16 have 312/354 wins and 36 slowdowns. Median speedups across these mixed-operation groups are 1.001× and 2.437× respectively. Larger cases are more consistent candidates; this does not establish one universal dispatch threshold.
- **Zig `dotBatch3`:** 1 faster / 0 inconclusive / 7 slower; median ratio 0.829×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Zig `lu`:** 46 faster / 3 inconclusive / 23 slower; median ratio 1.057×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Zig `cholesky`:** 13 faster / 0 inconclusive / 35 slower; median ratio 0.929×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Zig `luReuse`:** 14 faster / 3 inconclusive / 19 slower; median ratio 0.987×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Zig million-element dot:** f32: 10.48× (faster), f64: 3.47× (faster). These measured gains support explicit SIMD for long reductions; lane count alone does not predict every kernel's speedup.
- **Zig reduction scaling:** f64 dot speedup narrows from 5.76× at 4,096 elements to 3.47× at 1,048,576. This is consistent with larger working sets limiting the gain, but this experiment does not isolate memory bandwidth from other causes.
- **Mojo size trend:** dimensions up to 16 have 343/760 significant wins and 306 slowdowns; dimensions above 16 have 324/354 wins and 19 slowdowns. Median speedups across these mixed-operation groups are 1.002× and 3.622× respectively. Larger cases are more consistent candidates; this does not establish one universal dispatch threshold.
- **Mojo `dotBatch3`:** 2 faster / 0 inconclusive / 6 slower; median ratio 0.937×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Mojo `lu`:** 54 faster / 3 inconclusive / 15 slower; median ratio 1.230×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Mojo `cholesky`:** 32 faster / 4 inconclusive / 12 slower; median ratio 1.084×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Mojo `luReuse`:** 5 faster / 5 inconclusive / 26 slower; median ratio 0.959×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.
- **Mojo million-element dot:** f32: 9.08× (faster), f64: 2.85× (faster). These measured gains support explicit SIMD for long reductions; lane count alone does not predict every kernel's speedup.
- **Mojo reduction scaling:** f64 dot speedup narrows from 5.60× at 4,096 elements to 2.85× at 1,048,576. This is consistent with larger working sets limiting the gain, but this experiment does not isolate memory bandwidth from other causes.
- **Lane utilisation:** the block-based slice kernels require at least 16 f32 or 8 f64 elements to enter their SIMD loop; shorter inputs use scalar tails. Widening also leaves more unused lanes in some fixed-size cofactor kernels. This is a source-level reason to test small sizes separately, not evidence that every small-case difference is caused by lane occupancy.
- **Statistical versus practical value:** small repeatable differences can be significant even when min/max bounds overlap. The CSV includes absolute nanoseconds and median ratios so a statistically detectable few-percent change is not confused with a major performance improvement.
- **GEMM interpretation:** compare with the matching-traversal controls below before crediting explicit vector instructions. Widening the vectors also widens the column microtile, so traversal effects remain part of the existing-implementation comparison.
- **Recommendation:** retain selective opt-in kernels. Prioritise long reductions and the operation/size combinations with clear absolute savings; do not replace all small, reused-factor or batched-vector operations globally.

- **Width comparison limitation:** this 512-bit run has fresh automatic baselines. The 256-bit report uses the earlier run. Differences in significant-case counts between reports are descriptive; they are not a controlled 256-versus-512 experiment or proof that doubling width improves performance. A direct width claim would need interleaved runs of both widths under the same conditions.


## Trends by operation

Counts below are descriptive, using the primary classification; these subgroup summaries are not additional significance tests. Median speedup includes every case in the row, including inconclusive ones. Each workload has equal weight, so counts and medians do not estimate application-wide speedup.

### Zig

| Operation | Faster | Not significant | Slower | Median speedup |
|---|---:|---:|---:|---:|
| add | 18 | 3 | 1 | 1.412× |
| addMatrix | 16 | 0 | 0 | 2.806× |
| addScaledRow | 4 | 2 | 2 | 1.009× |
| allFinite | 7 | 0 | 1 | 3.571× |
| axpy | 10 | 8 | 4 | 1.041× |
| cholesky | 13 | 0 | 35 | 0.929× |
| choleskyBatch16 | 7 | 2 | 15 | 0.936× |
| choleskyReuse | 15 | 3 | 18 | 0.997× |
| det | 4 | 0 | 2 | 1.032× |
| div | 6 | 0 | 2 | 3.085× |
| divMatrix | 7 | 0 | 1 | 4.369× |
| dot | 28 | 4 | 4 | 1.070× |
| dotBatch3 | 1 | 0 | 7 | 0.829× |
| factorCholesky | 13 | 2 | 21 | 0.945× |
| factorLU | 27 | 1 | 8 | 1.221× |
| fill | 6 | 0 | 2 | 1.050× |
| fillMatrix | 4 | 1 | 3 | 1.002× |
| gauss | 37 | 2 | 21 | 1.047× |
| inv | 4 | 1 | 1 | 1.053× |
| lu | 46 | 3 | 23 | 1.057× |
| luBatch16 | 10 | 1 | 13 | 0.969× |
| luReuse | 14 | 3 | 19 | 0.987× |
| matmul | 29 | 2 | 43 | 0.925× |
| matmulRect | 10 | 2 | 12 | 0.993× |
| matrixAllFinite | 8 | 0 | 0 | 6.515× |
| matrixMaxAbs | 6 | 0 | 2 | 2.421× |
| matrixNorm | 6 | 0 | 2 | 7.628× |
| matvec | 44 | 1 | 31 | 1.027× |
| matvecRect | 12 | 3 | 5 | 1.040× |
| max | 20 | 1 | 1 | 1.824× |
| maxAbs | 5 | 0 | 3 | 1.690× |
| mean | 6 | 2 | 0 | 4.643× |
| min | 7 | 1 | 0 | 3.143× |
| mul | 17 | 1 | 4 | 1.368× |
| mulMatrix | 7 | 0 | 1 | 1.930× |
| normL1 | 7 | 0 | 1 | 4.471× |
| normL2 | 17 | 4 | 1 | 1.036× |
| normL2Square | 7 | 0 | 1 | 3.967× |
| outer | 16 | 0 | 4 | 1.083× |
| outerAdd | 18 | 3 | 9 | 1.079× |
| permute | 3 | 0 | 5 | 0.995× |
| rowops | 14 | 2 | 8 | 1.015× |
| rowopsRect | 13 | 2 | 5 | 1.012× |
| scale | 6 | 0 | 2 | 1.364× |
| scaleMatrix | 7 | 1 | 0 | 2.582× |
| scaleRow | 4 | 2 | 2 | 1.007× |
| stream | 14 | 0 | 0 | 11.713× |
| sub | 6 | 0 | 2 | 1.296× |
| subMatrix | 7 | 0 | 1 | 2.063× |
| sum | 18 | 1 | 3 | 2.681× |
| trace | 5 | 1 | 2 | 1.261× |
| transpose | 14 | 2 | 24 | 0.970× |
| transposeRect | 12 | 3 | 5 | 1.012× |

### Mojo

| Operation | Faster | Not significant | Slower | Median speedup |
|---|---:|---:|---:|---:|
| add | 15 | 0 | 7 | 1.254× |
| addMatrix | 16 | 0 | 0 | 4.524× |
| addScaledRow | 1 | 6 | 1 | 0.999× |
| allFinite | 6 | 1 | 1 | 3.458× |
| axpy | 15 | 3 | 4 | 1.147× |
| cholesky | 32 | 4 | 12 | 1.084× |
| choleskyBatch16 | 1 | 2 | 21 | 0.912× |
| choleskyReuse | 3 | 4 | 29 | 0.942× |
| det | 1 | 2 | 3 | 0.988× |
| div | 6 | 2 | 0 | 2.900× |
| divMatrix | 8 | 0 | 0 | 4.424× |
| dot | 24 | 4 | 8 | 1.271× |
| dotBatch3 | 2 | 0 | 6 | 0.937× |
| factorCholesky | 27 | 2 | 7 | 1.158× |
| factorLU | 29 | 1 | 6 | 1.607× |
| fill | 6 | 1 | 1 | 2.358× |
| fillMatrix | 8 | 0 | 0 | 3.819× |
| gauss | 46 | 4 | 10 | 1.198× |
| inv | 2 | 0 | 4 | 0.863× |
| lu | 54 | 3 | 15 | 1.230× |
| luBatch16 | 3 | 3 | 18 | 0.945× |
| luReuse | 5 | 5 | 26 | 0.959× |
| matmul | 33 | 8 | 33 | 1.001× |
| matmulRect | 11 | 1 | 12 | 0.957× |
| matrixAllFinite | 7 | 1 | 0 | 5.172× |
| matrixMaxAbs | 8 | 0 | 0 | 14.430× |
| matrixNorm | 7 | 0 | 1 | 7.535× |
| matvec | 44 | 20 | 12 | 1.102× |
| matvecRect | 8 | 8 | 4 | 1.018× |
| max | 16 | 0 | 6 | 1.759× |
| maxAbs | 6 | 0 | 2 | 8.129× |
| mean | 7 | 0 | 1 | 5.059× |
| min | 6 | 1 | 1 | 3.398× |
| mul | 15 | 3 | 4 | 1.232× |
| mulMatrix | 8 | 0 | 0 | 3.305× |
| normL1 | 6 | 0 | 2 | 4.664× |
| normL2 | 15 | 3 | 4 | 1.200× |
| normL2Square | 6 | 2 | 0 | 4.471× |
| outer | 14 | 3 | 3 | 1.137× |
| outerAdd | 14 | 6 | 10 | 1.019× |
| permute | 6 | 0 | 2 | 1.187× |
| rowops | 12 | 7 | 5 | 1.024× |
| rowopsRect | 10 | 2 | 8 | 1.020× |
| scale | 6 | 2 | 0 | 2.287× |
| scaleMatrix | 8 | 0 | 0 | 7.417× |
| scaleRow | 1 | 4 | 3 | 0.990× |
| stream | 14 | 0 | 0 | 7.001× |
| sub | 6 | 2 | 0 | 1.338× |
| subMatrix | 7 | 0 | 1 | 2.022× |
| sum | 16 | 1 | 5 | 3.363× |
| trace | 6 | 0 | 2 | 3.978× |
| transpose | 26 | 1 | 13 | 1.476× |
| transposeRect | 8 | 0 | 12 | 0.910× |

## Trends by size, scalar type and representation

Size is the largest logical shape dimension (matrix side for square cases, not total elements). A batched-dot size is the number of vectors. These broad buckets mix operations; consult operation tables before interpreting them.

### size_bucket

| Language | Group | Faster | Not significant | Slower | Median speedup |
|---|---|---:|---:|---:|---:|
| Zig | 1–4 | 140 | 43 | 175 | 0.997× |
| Zig | 5–16 | 210 | 21 | 171 | 1.015× |
| Zig | 17–64 | 94 | 0 | 22 | 1.454× |
| Zig | 65–256 | 71 | 1 | 8 | 2.714× |
| Zig | 257–4,096 | 102 | 5 | 3 | 3.756× |
| Zig | >4,096 | 45 | 0 | 3 | 4.776× |
| Mojo | 1–4 | 88 | 75 | 195 | 0.969× |
| Mojo | 5–16 | 255 | 36 | 111 | 1.161× |
| Mojo | 17–64 | 102 | 5 | 9 | 1.672× |
| Mojo | 65–256 | 71 | 4 | 5 | 4.234× |
| Mojo | 257–4,096 | 104 | 2 | 4 | 5.346× |
| Mojo | >4,096 | 47 | 0 | 1 | 5.009× |

### dtype

| Language | Group | Faster | Not significant | Slower | Median speedup |
|---|---|---:|---:|---:|---:|
| Zig | f32 | 279 | 34 | 244 | 1.011× |
| Zig | f64 | 383 | 36 | 138 | 1.058× |
| Mojo | f32 | 317 | 67 | 173 | 1.113× |
| Mojo | f64 | 350 | 55 | 152 | 1.127× |

### representation

| Language | Group | Faster | Not significant | Slower | Median speedup |
|---|---|---:|---:|---:|---:|
| Zig | Mat | 143 | 24 | 137 | 1.001× |
| Zig | MatView | 310 | 21 | 201 | 1.041× |
| Zig | NDArray | 14 | 0 | 0 | 11.713× |
| Zig | Vec | 21 | 15 | 6 | 1.029× |
| Zig | VecView | 20 | 1 | 1 | 3.933× |
| Zig | slice | 154 | 9 | 37 | 1.415× |
| Mojo | Mat | 144 | 52 | 108 | 1.015× |
| Mojo | MatView | 324 | 45 | 163 | 1.127× |
| Mojo | NDArray | 14 | 0 | 0 | 7.001× |
| Mojo | Vec | 27 | 7 | 8 | 1.101× |
| Mojo | VecView | 15 | 1 | 6 | 3.453× |
| Mojo | slice | 143 | 17 | 40 | 1.479× |

## Matrix multiplication: isolate traversal changes

The manual implementation also changes blocking and traversal. Large speedups against the existing implementation therefore measure a combined algorithm/layout improvement. Below, the comparator is scalar source using the same microtile traversal and allowing compiler vectorisation; this better isolates explicit SIMD. Control q-values are corrected across their own 116 comparisons.

| Language | Faster than control | Not significant | Slower than control |
|---|---:|---:|---:|
| Zig | 48 | 2 | 8 |
| Mojo | 49 | 7 | 2 |

| Language | f64 square side | Control median | Manual median | Speedup vs control | q (BH) | Outcome |
|---|---:|---:|---:|---:|---:|---|
| Zig | 16 | 152.034 ns | 139.360 ns | 1.091× | 1.57e-05 | Faster |
| Zig | 64 | 8.377 µs | 8.351 µs | 1.003× | 1.57e-05 | Faster |
| Zig | 128 | 65.799 µs | 66.887 µs | 0.984× | 0.000177 | Slower |
| Zig | 256 | 673.876 µs | 566.761 µs | 1.189× | 1.57e-05 | Faster |
| Zig | 512 | 14.873 ms | 12.435 ms | 1.196× | 1.57e-05 | Faster |
| Mojo | 16 | 173.265 ns | 133.578 ns | 1.297× | 1.57e-05 | Faster |
| Mojo | 64 | 9.169 µs | 8.378 µs | 1.094× | 1.57e-05 | Faster |
| Mojo | 128 | 71.121 µs | 67.441 µs | 1.055× | 0.0254 | Faster |
| Mojo | 256 | 617.225 µs | 576.747 µs | 1.070× | 1.57e-05 | Faster |
| Mojo | 512 | 11.400 ms | 10.887 ms | 1.047× | 0.332 | Not significant |

## Representative wins, losses and inconclusive cases

For each language and outcome, the three examples with greatest absolute median time difference are shown. This selection highlights absolute cost rather than cherry-picking the largest ratios. Full classifications are retained in the CSV.

| Language | Case | Automatic median | Manual median | Speedup | q (BH) | Outcome |
|---|---|---:|---:|---:|---:|---|
| Zig | `bench.matmul.MatView.512.f64` | 701.900 ms | 12.435 ms | 56.446× | 1.43e-05 | Faster |
| Zig | `bench.matmul.MatView.512.f32` | 311.982 ms | 3.099 ms | 100.663× | 1.43e-05 | Faster |
| Zig | `bench.matmul.MatView.256.f64` | 30.179 ms | 566.761 µs | 53.247× | 1.43e-05 | Faster |
| Zig | `bench.choleskyReuse.MatView.256.f32` | 38.391 µs | 38.127 µs | 1.007× | 0.366 | Not significant |
| Zig | `bench.addScaledRow.MatView.512.f64` | 32.372 µs | 32.252 µs | 1.004× | 0.175 | Not significant |
| Zig | `bench.scaleRow.MatView.512.f32` | 16.254 µs | 16.173 µs | 1.005× | 0.259 | Not significant |
| Zig | `bench.dotBatch3.slice.65537.f32` | 30.074 µs | 43.136 µs | 0.697× | 1.43e-05 | Slower |
| Zig | `bench.cholesky.MatView.128.f32` | 160.505 µs | 173.509 µs | 0.925× | 1.43e-05 | Slower |
| Zig | `bench.dotBatch3.slice.65537.f64` | 33.040 µs | 42.761 µs | 0.773× | 1.43e-05 | Slower |
| Mojo | `bench.matmul.MatView.512.f64` | 694.945 ms | 10.887 ms | 63.830× | 1.43e-05 | Faster |
| Mojo | `bench.matmul.MatView.512.f32` | 241.447 ms | 2.676 ms | 90.241× | 1.43e-05 | Faster |
| Mojo | `bench.matmul.MatView.256.f64` | 24.626 ms | 576.747 µs | 42.697× | 1.43e-05 | Faster |
| Mojo | `bench.addScaledRow.MatView.512.f32` | 116.998 µs | 117.399 µs | 0.997× | 0.644 | Not significant |
| Mojo | `bench.scaleRow.MatView.512.f32` | 117.947 µs | 118.327 µs | 0.997× | 0.75 | Not significant |
| Mojo | `bench.addScaledRow.MatView.128.f64` | 7.504 µs | 7.340 µs | 1.022× | 0.0572 | Not significant |
| Mojo | `bench.dotBatch3.slice.65537.f64` | 34.815 µs | 106.354 µs | 0.327× | 1.43e-05 | Slower |
| Mojo | `bench.luReuse.MatView.512.f32` | 261.145 µs | 268.180 µs | 0.974× | 1.43e-05 | Slower |
| Mojo | `bench.addScaledRow.MatView.512.f64` | 118.285 µs | 125.228 µs | 0.945× | 0.000612 | Slower |

## Every case grouped by result

Compact case IDs: `bench.<operation>.<container>.<variant>.<dtype>`. The variant column retains all shape and input-pattern suffixes. Each case occurs exactly once per language.

### Zig

#### Faster

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| add | slice | f32 | `1`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| add | slice | f64 | `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| addMatrix | MatView | f32 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| addMatrix | MatView | f64 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| addScaledRow | MatView | f32 | `33`, `128` |
| addScaledRow | MatView | f64 | `33`, `128` |
| allFinite | slice | f32 | `3`, `33`, `4096`, `65537` |
| allFinite | slice | f64 | `33`, `4096`, `65537` |
| axpy | Vec | f32 | `3`, `8` |
| axpy | Vec | f64 | `6`, `12` |
| axpy | slice | f32 | `33`, `4096`, `65537` |
| axpy | slice | f64 | `33`, `4096`, `65537` |
| cholesky | Mat | f64 | `8` |
| cholesky | MatView | f32 | `256`, `512` |
| cholesky | MatView | f64 | `6`, `8`, `12`, `6x6.signed_alternating`, `12x12.signed_alternating`, `32`, `64`, `128`, `256`, `512` |
| choleskyBatch16 | Mat | f32 | `2x2` |
| choleskyBatch16 | Mat | f64 | `2x2`, `6x6`, `8x8` |
| choleskyBatch16 | MatView | f64 | `2x2`, `3x3`, `4x4` |
| choleskyReuse | Mat | f32 | `2`, `3` |
| choleskyReuse | Mat | f64 | `2`, `3`, `4` |
| choleskyReuse | MatView | f32 | `3`, `6`, `512` |
| choleskyReuse | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `256`, `512` |
| det | Mat | f32 | `2x2`, `4x4` |
| det | Mat | f64 | `2x2`, `4x4` |
| div | slice | f32 | `33`, `4096`, `65537` |
| div | slice | f64 | `33`, `4096`, `65537` |
| divMatrix | MatView | f32 | `33`, `128`, `512` |
| divMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| dot | Vec | f32 | `4`, `8`, `16` |
| dot | Vec | f64 | `2`, `6`, `8`, `12`, `16` |
| dot | VecView | f32 | `1`, `3`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| dot | VecView | f64 | `3`, `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| dotBatch3 | slice | f32 | `3` |
| factorCholesky | Mat | f64 | `6x6`, `8x8`, `12x12` |
| factorCholesky | MatView | f32 | `256`, `512` |
| factorCholesky | MatView | f64 | `6x6`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorLU | Mat | f32 | `3x3`, `12x12` |
| factorLU | Mat | f64 | `4x4`, `6x6`, `8x8`, `12x12` |
| factorLU | MatView | f32 | `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorLU | MatView | f64 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| fill | slice | f32 | `3`, `33`, `4096`, `65537` |
| fill | slice | f64 | `4096`, `65537` |
| fillMatrix | MatView | f32 | `33`, `512` |
| fillMatrix | MatView | f64 | `33`, `128` |
| gauss | Mat | f32 | `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| gauss | Mat | f64 | `3`, `6`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| gauss | MatView | f32 | `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| gauss | MatView | f64 | `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| inv | Mat | f32 | `2x2`, `4x4` |
| inv | Mat | f64 | `3x3`, `4x4` |
| lu | Mat | f32 | `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| lu | Mat | f64 | `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| lu | MatView | f32 | `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `128`, `256`, `512` |
| lu | MatView | f64 | `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `128`, `256`, `512` |
| luBatch16 | Mat | f32 | `2x2` |
| luBatch16 | Mat | f64 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8` |
| luBatch16 | MatView | f32 | `6x6` |
| luBatch16 | MatView | f64 | `3x3`, `4x4`, `6x6` |
| luReuse | Mat | f32 | `2` |
| luReuse | Mat | f64 | `2`, `3`, `8` |
| luReuse | MatView | f32 | `256`, `512` |
| luReuse | MatView | f64 | `3`, `4`, `6`, `8`, `64`, `128`, `256`, `512` |
| matmul | Mat | f32 | `3`, `4`, `3x3.pivot_required`, `3x3.signed_alternating` |
| matmul | Mat | f64 | `2`, `3`, `8`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| matmul | MatView | f32 | `16`, `32`, `64`, `127`, `128`, `256`, `512` |
| matmul | MatView | f64 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512` |
| matmulRect | Mat | f32 | `3x2x3`, `4x8x3`, `12x6x3` |
| matmulRect | Mat | f64 | `2x3x4`, `12x6x3` |
| matmulRect | MatView | f32 | `32x128x16`, `128x32x64` |
| matmulRect | MatView | f64 | `6x12x8`, `32x128x16`, `128x32x64` |
| matrixAllFinite | MatView | f32 | `3`, `33`, `128`, `512` |
| matrixAllFinite | MatView | f64 | `3`, `33`, `128`, `512` |
| matrixMaxAbs | MatView | f32 | `33`, `128`, `512` |
| matrixMaxAbs | MatView | f64 | `33`, `128`, `512` |
| matrixNorm | MatView | f32 | `33`, `128`, `512` |
| matrixNorm | MatView | f64 | `33`, `128`, `512` |
| matvec | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matvec | Mat | f64 | `2`, `3`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matvec | MatView | f32 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| matvec | MatView | f64 | `2`, `3`, `4`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.dense_random`, `6x6.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| matvecRect | Mat | f32 | `2x3x4`, `4x8x3` |
| matvecRect | Mat | f64 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8` |
| matvecRect | MatView | f32 | `2x3x4`, `6x12x8`, `12x6x3` |
| matvecRect | MatView | f64 | `2x3x4`, `4x8x3`, `6x12x8` |
| max | slice | f32 | `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| max | slice | f64 | `1`, `3`, `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| maxAbs | slice | f32 | `4096`, `65537` |
| maxAbs | slice | f64 | `33`, `4096`, `65537` |
| mean | slice | f32 | `33`, `4096`, `65537` |
| mean | slice | f64 | `33`, `4096`, `65537` |
| min | slice | f32 | `33`, `4096`, `65537` |
| min | slice | f64 | `3`, `33`, `4096`, `65537` |
| mul | slice | f32 | `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| mul | slice | f64 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| mulMatrix | MatView | f32 | `33`, `128`, `512` |
| mulMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| normL1 | slice | f32 | `3`, `33`, `4096`, `65537` |
| normL1 | slice | f64 | `33`, `4096`, `65537` |
| normL2 | Vec | f32 | `2`, `3`, `6`, `16` |
| normL2 | Vec | f64 | `2`, `6`, `8`, `12`, `16` |
| normL2 | slice | f32 | `3`, `33`, `4096`, `65537` |
| normL2 | slice | f64 | `3`, `33`, `4096`, `65537` |
| normL2Square | slice | f32 | `3`, `33`, `4096`, `65537` |
| normL2Square | slice | f64 | `33`, `4096`, `65537` |
| outer | Mat | f32 | `3x3`, `12x12` |
| outer | Mat | f64 | `3x3`, `6x6`, `12x12` |
| outer | MatView | f32 | `12x12`, `33`, `128`, `512` |
| outer | MatView | f64 | `3x3`, `6x6`, `12x12`, `3`, `33`, `128`, `512` |
| outerAdd | Mat | f32 | `12` |
| outerAdd | Mat | f64 | `2`, `4`, `6`, `8` |
| outerAdd | MatView | f32 | `12`, `33`, `128`, `512` |
| outerAdd | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `33`, `128`, `512` |
| permute | slice | f32 | `33`, `65537` |
| permute | slice | f64 | `4096` |
| rowops | Mat | f32 | `2`, `3`, `4`, `12` |
| rowops | Mat | f64 | `2`, `3`, `6`, `8`, `12` |
| rowops | MatView | f64 | `3`, `4`, `6`, `8`, `12` |
| rowopsRect | Mat | f32 | `2x3x4`, `12x6x3` |
| rowopsRect | Mat | f64 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8` |
| rowopsRect | MatView | f32 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8` |
| rowopsRect | MatView | f64 | `2x3x4`, `3x2x3`, `12x6x3` |
| scale | slice | f32 | `3`, `33`, `4096`, `65537` |
| scale | slice | f64 | `4096`, `65537` |
| scaleMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| scaleMatrix | MatView | f64 | `33`, `128`, `512` |
| scaleRow | MatView | f32 | `33`, `128` |
| scaleRow | MatView | f64 | `33`, `128` |
| stream | NDArray | f32 | `256`, `32x32`, `8x8x8`, `4x8x8x8`, `2x4x8x8x8`, `8x8x16`, `4x8x8x4` |
| stream | NDArray | f64 | `256`, `32x32`, `8x8x8`, `4x8x8x8`, `2x4x8x8x8`, `8x8x16`, `4x8x8x4` |
| sub | slice | f32 | `33`, `4096`, `65537` |
| sub | slice | f64 | `33`, `4096`, `65537` |
| subMatrix | MatView | f32 | `33`, `128`, `512` |
| subMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| sum | slice | f32 | `1`, `3`, `7`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| sum | slice | f64 | `3`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| trace | MatView | f32 | `33`, `128`, `512` |
| trace | MatView | f64 | `128`, `512` |
| transpose | Mat | f32 | `3`, `8` |
| transpose | Mat | f64 | `2`, `3`, `6` |
| transpose | MatView | f32 | `128`, `256`, `512`, `1024` |
| transpose | MatView | f64 | `64`, `128`, `256`, `512`, `1024` |
| transposeRect | Mat | f32 | `4x8x3`, `12x6x3` |
| transposeRect | Mat | f64 | `2x3x4`, `4x8x3`, `6x12x8`, `12x6x3` |
| transposeRect | MatView | f32 | `2x3x4`, `3x2x3` |
| transposeRect | MatView | f64 | `2x3x4`, `4x8x3`, `6x12x8`, `12x6x3` |

#### Not significant

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| add | slice | f32 | `3`, `7` |
| add | slice | f64 | `3` |
| addScaledRow | MatView | f32 | `512` |
| addScaledRow | MatView | f64 | `512` |
| axpy | Vec | f32 | `2`, `4`, `6` |
| axpy | Vec | f64 | `2`, `3`, `4`, `8`, `16` |
| choleskyBatch16 | Mat | f64 | `3x3`, `4x4` |
| choleskyReuse | Mat | f64 | `6`, `8` |
| choleskyReuse | MatView | f32 | `256` |
| dot | Vec | f32 | `2`, `6`, `12` |
| dot | VecView | f64 | `1` |
| factorCholesky | Mat | f64 | `4x4` |
| factorCholesky | MatView | f64 | `8x8` |
| factorLU | MatView | f32 | `4x4` |
| fillMatrix | MatView | f64 | `512` |
| gauss | Mat | f64 | `8` |
| gauss | MatView | f64 | `3` |
| inv | Mat | f64 | `2x2` |
| lu | MatView | f32 | `4` |
| lu | MatView | f64 | `2`, `3x3.pivot_required` |
| luBatch16 | MatView | f64 | `2x2` |
| luReuse | Mat | f64 | `4` |
| luReuse | MatView | f32 | `6` |
| luReuse | MatView | f64 | `2` |
| matmul | Mat | f32 | `2`, `3x3.dense_random` |
| matmulRect | Mat | f64 | `3x2x3`, `4x8x3` |
| matvec | Mat | f64 | `4` |
| matvecRect | Mat | f32 | `6x12x8`, `12x6x3` |
| matvecRect | MatView | f64 | `3x2x3` |
| max | slice | f32 | `3` |
| mean | slice | f32 | `3` |
| mean | slice | f64 | `3` |
| min | slice | f32 | `3` |
| mul | slice | f32 | `3` |
| normL2 | Vec | f32 | `8`, `12` |
| normL2 | Vec | f64 | `3`, `4` |
| outerAdd | Mat | f32 | `2`, `3`, `4` |
| rowops | Mat | f32 | `8` |
| rowops | MatView | f32 | `8` |
| rowopsRect | Mat | f64 | `12x6x3` |
| rowopsRect | MatView | f32 | `12x6x3` |
| scaleMatrix | MatView | f64 | `3` |
| scaleRow | MatView | f32 | `512` |
| scaleRow | MatView | f64 | `512` |
| sum | slice | f64 | `1` |
| trace | MatView | f64 | `3` |
| transpose | Mat | f32 | `2`, `4` |
| transposeRect | Mat | f32 | `2x3x4` |
| transposeRect | Mat | f64 | `3x2x3` |
| transposeRect | MatView | f32 | `12x6x3` |

#### Slower

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| add | slice | f64 | `1` |
| addScaledRow | MatView | f32 | `3` |
| addScaledRow | MatView | f64 | `3` |
| allFinite | slice | f64 | `3` |
| axpy | Vec | f32 | `12`, `16` |
| axpy | slice | f32 | `3` |
| axpy | slice | f64 | `3` |
| cholesky | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating` |
| cholesky | Mat | f64 | `2`, `3`, `4`, `6`, `12`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating` |
| cholesky | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `16`, `32`, `64`, `128` |
| cholesky | MatView | f64 | `2`, `3`, `4`, `3x3.signed_alternating`, `16` |
| choleskyBatch16 | Mat | f32 | `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| choleskyBatch16 | Mat | f64 | `12x12` |
| choleskyBatch16 | MatView | f32 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| choleskyBatch16 | MatView | f64 | `6x6`, `8x8`, `12x12` |
| choleskyReuse | Mat | f32 | `4`, `6`, `8`, `12` |
| choleskyReuse | Mat | f64 | `12` |
| choleskyReuse | MatView | f32 | `2`, `4`, `8`, `12`, `16`, `32`, `64`, `128` |
| choleskyReuse | MatView | f64 | `12`, `16`, `32`, `64`, `128` |
| det | Mat | f32 | `3x3` |
| det | Mat | f64 | `3x3` |
| div | slice | f32 | `3` |
| div | slice | f64 | `3` |
| divMatrix | MatView | f32 | `3` |
| dot | Vec | f32 | `3` |
| dot | Vec | f64 | `3`, `4` |
| dot | VecView | f32 | `7` |
| dotBatch3 | slice | f32 | `33`, `4096`, `65537` |
| dotBatch3 | slice | f64 | `3`, `33`, `4096`, `65537` |
| factorCholesky | Mat | f32 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| factorCholesky | Mat | f64 | `2x2`, `3x3` |
| factorCholesky | MatView | f32 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128` |
| factorCholesky | MatView | f64 | `2x2`, `3x3`, `4x4` |
| factorLU | Mat | f32 | `2x2`, `4x4`, `6x6`, `8x8` |
| factorLU | Mat | f64 | `2x2`, `3x3` |
| factorLU | MatView | f32 | `2x2`, `3x3` |
| fill | slice | f64 | `3`, `33` |
| fillMatrix | MatView | f32 | `3`, `128` |
| fillMatrix | MatView | f64 | `3` |
| gauss | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| gauss | Mat | f64 | `2`, `4` |
| gauss | MatView | f32 | `2`, `3`, `4`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| gauss | MatView | f64 | `2`, `3x3.pivot_required` |
| inv | Mat | f32 | `3x3` |
| lu | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| lu | Mat | f64 | `2`, `3`, `4`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| lu | MatView | f32 | `2`, `3`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| lu | MatView | f64 | `3` |
| luBatch16 | Mat | f32 | `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| luBatch16 | Mat | f64 | `12x12` |
| luBatch16 | MatView | f32 | `2x2`, `3x3`, `4x4`, `8x8`, `12x12` |
| luBatch16 | MatView | f64 | `8x8`, `12x12` |
| luReuse | Mat | f32 | `3`, `4`, `6`, `8`, `12` |
| luReuse | Mat | f64 | `6`, `12` |
| luReuse | MatView | f32 | `2`, `3`, `4`, `8`, `12`, `16`, `32`, `64`, `128` |
| luReuse | MatView | f64 | `12`, `16`, `32` |
| matmul | Mat | f32 | `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| matmul | Mat | f64 | `4`, `6`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| matmul | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| matmul | MatView | f64 | `2`, `3`, `4`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matmulRect | Mat | f32 | `2x3x4`, `6x12x8` |
| matmulRect | Mat | f64 | `6x12x8` |
| matmulRect | MatView | f32 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8`, `12x6x3` |
| matmulRect | MatView | f64 | `2x3x4`, `3x2x3`, `4x8x3`, `12x6x3` |
| matrixMaxAbs | MatView | f32 | `3` |
| matrixMaxAbs | MatView | f64 | `3` |
| matrixNorm | MatView | f32 | `3` |
| matrixNorm | MatView | f64 | `3` |
| matvec | Mat | f32 | `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| matvec | Mat | f64 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| matvec | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| matvec | MatView | f64 | `8`, `12`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `12x12.dense_random` |
| matvecRect | Mat | f32 | `3x2x3` |
| matvecRect | Mat | f64 | `12x6x3` |
| matvecRect | MatView | f32 | `3x2x3`, `4x8x3` |
| matvecRect | MatView | f64 | `12x6x3` |
| max | slice | f32 | `1` |
| maxAbs | slice | f32 | `3`, `33` |
| maxAbs | slice | f64 | `3` |
| mul | slice | f32 | `1` |
| mul | slice | f64 | `1`, `3`, `7` |
| mulMatrix | MatView | f32 | `3` |
| normL1 | slice | f64 | `3` |
| normL2 | Vec | f32 | `4` |
| normL2Square | slice | f64 | `3` |
| outer | Mat | f32 | `6x6` |
| outer | MatView | f32 | `3x3`, `6x6`, `3` |
| outerAdd | Mat | f32 | `6`, `8` |
| outerAdd | Mat | f64 | `3`, `12` |
| outerAdd | MatView | f32 | `2`, `3`, `4`, `6`, `8` |
| permute | slice | f32 | `3`, `4096` |
| permute | slice | f64 | `3`, `33`, `65537` |
| rowops | Mat | f32 | `6` |
| rowops | Mat | f64 | `4` |
| rowops | MatView | f32 | `2`, `3`, `4`, `6`, `12` |
| rowops | MatView | f64 | `2` |
| rowopsRect | Mat | f32 | `3x2x3`, `4x8x3`, `6x12x8` |
| rowopsRect | MatView | f64 | `4x8x3`, `6x12x8` |
| scale | slice | f64 | `3`, `33` |
| scaleRow | MatView | f32 | `3` |
| scaleRow | MatView | f64 | `3` |
| sub | slice | f32 | `3` |
| sub | slice | f64 | `3` |
| subMatrix | MatView | f32 | `3` |
| sum | slice | f32 | `16`, `31` |
| sum | slice | f64 | `7` |
| trace | MatView | f32 | `3` |
| trace | MatView | f64 | `33` |
| transpose | Mat | f32 | `6`, `12` |
| transpose | Mat | f64 | `4`, `8`, `12` |
| transpose | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `16`, `32`, `64`, `127` |
| transpose | MatView | f64 | `2`, `3`, `4`, `6`, `8`, `12`, `16`, `32`, `127` |
| transposeRect | Mat | f32 | `3x2x3`, `6x12x8` |
| transposeRect | MatView | f32 | `4x8x3`, `6x12x8` |
| transposeRect | MatView | f64 | `3x2x3` |

### Mojo

#### Faster

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| add | slice | f32 | `16`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| add | slice | f64 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| addMatrix | MatView | f32 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| addMatrix | MatView | f64 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| addScaledRow | MatView | f64 | `33` |
| allFinite | slice | f32 | `33`, `4096`, `65537` |
| allFinite | slice | f64 | `33`, `4096`, `65537` |
| axpy | Vec | f32 | `2`, `3`, `4`, `6`, `8`, `16` |
| axpy | Vec | f64 | `8`, `12`, `16` |
| axpy | slice | f32 | `33`, `4096`, `65537` |
| axpy | slice | f64 | `33`, `4096`, `65537` |
| cholesky | Mat | f32 | `4`, `8`, `12`, `6x6.signed_alternating`, `12x12.signed_alternating` |
| cholesky | Mat | f64 | `8`, `6x6.signed_alternating`, `12x12.signed_alternating` |
| cholesky | MatView | f32 | `4`, `6`, `8`, `12`, `6x6.signed_alternating`, `12x12.signed_alternating`, `16`, `32`, `64`, `128`, `256`, `512` |
| cholesky | MatView | f64 | `4`, `6`, `8`, `12`, `6x6.signed_alternating`, `12x12.signed_alternating`, `16`, `32`, `64`, `128`, `256`, `512` |
| choleskyBatch16 | Mat | f32 | `6x6` |
| choleskyReuse | MatView | f32 | `512` |
| choleskyReuse | MatView | f64 | `256`, `512` |
| det | Mat | f32 | `4x4` |
| div | slice | f32 | `33`, `4096`, `65537` |
| div | slice | f64 | `33`, `4096`, `65537` |
| divMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| divMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| dot | Vec | f32 | `3`, `4`, `6`, `8`, `16` |
| dot | Vec | f64 | `2`, `8`, `12`, `16` |
| dot | VecView | f32 | `16`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| dot | VecView | f64 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| dotBatch3 | slice | f32 | `4096`, `65537` |
| factorCholesky | Mat | f32 | `4x4`, `6x6`, `8x8`, `12x12` |
| factorCholesky | Mat | f64 | `6x6`, `8x8`, `12x12` |
| factorCholesky | MatView | f32 | `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorCholesky | MatView | f64 | `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorLU | Mat | f32 | `4x4`, `6x6`, `8x8`, `12x12` |
| factorLU | Mat | f64 | `3x3`, `6x6`, `8x8`, `12x12` |
| factorLU | MatView | f32 | `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| factorLU | MatView | f64 | `3x3`, `4x4`, `6x6`, `8x8`, `12x12`, `16`, `32`, `64`, `128`, `256`, `512` |
| fill | slice | f32 | `33`, `4096`, `65537` |
| fill | slice | f64 | `33`, `4096`, `65537` |
| fillMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| fillMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| gauss | Mat | f32 | `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| gauss | Mat | f64 | `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| gauss | MatView | f32 | `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| gauss | MatView | f64 | `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| inv | Mat | f32 | `4x4` |
| inv | Mat | f64 | `4x4` |
| lu | Mat | f32 | `4`, `6`, `8`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| lu | Mat | f64 | `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| lu | MatView | f32 | `4`, `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `128`, `256`, `512` |
| lu | MatView | f64 | `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random`, `16`, `32`, `64`, `128`, `256`, `512` |
| luBatch16 | MatView | f32 | `6x6`, `8x8` |
| luBatch16 | MatView | f64 | `8x8` |
| luReuse | MatView | f32 | `4` |
| luReuse | MatView | f64 | `64`, `128`, `256`, `512` |
| matmul | Mat | f32 | `2`, `3`, `6`, `8`, `6x6.pivot_required` |
| matmul | Mat | f64 | `6`, `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `6x6.dense_random`, `12x12.dense_random` |
| matmul | MatView | f32 | `16`, `32`, `64`, `127`, `128`, `256`, `512` |
| matmul | MatView | f64 | `8`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512` |
| matmulRect | Mat | f32 | `2x3x4`, `3x2x3`, `4x8x3` |
| matmulRect | Mat | f64 | `2x3x4`, `4x8x3`, `6x12x8` |
| matmulRect | MatView | f32 | `32x128x16`, `128x32x64` |
| matmulRect | MatView | f64 | `6x12x8`, `32x128x16`, `128x32x64` |
| matrixAllFinite | MatView | f32 | `33`, `128`, `512` |
| matrixAllFinite | MatView | f64 | `3`, `33`, `128`, `512` |
| matrixMaxAbs | MatView | f32 | `3`, `33`, `128`, `512` |
| matrixMaxAbs | MatView | f64 | `3`, `33`, `128`, `512` |
| matrixNorm | MatView | f32 | `33`, `128`, `512` |
| matrixNorm | MatView | f64 | `3`, `33`, `128`, `512` |
| matvec | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matvec | Mat | f64 | `2`, `4`, `8`, `12`, `3x3.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `12x12.dense_random` |
| matvec | MatView | f32 | `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| matvec | MatView | f64 | `8`, `12`, `6x6.pivot_required`, `12x12.pivot_required`, `6x6.signed_alternating`, `12x12.signed_alternating`, `12x12.dense_random`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| matvecRect | Mat | f32 | `4x8x3`, `6x12x8` |
| matvecRect | Mat | f64 | `3x2x3`, `4x8x3`, `6x12x8` |
| matvecRect | MatView | f32 | `6x12x8` |
| matvecRect | MatView | f64 | `4x8x3`, `6x12x8` |
| max | slice | f32 | `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| max | slice | f64 | `7`, `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| maxAbs | slice | f32 | `33`, `4096`, `65537` |
| maxAbs | slice | f64 | `33`, `4096`, `65537` |
| mean | slice | f32 | `33`, `4096`, `65537` |
| mean | slice | f64 | `3`, `33`, `4096`, `65537` |
| min | slice | f32 | `33`, `4096`, `65537` |
| min | slice | f64 | `33`, `4096`, `65537` |
| mul | slice | f32 | `16`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| mul | slice | f64 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| mulMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| mulMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| normL1 | slice | f32 | `33`, `4096`, `65537` |
| normL1 | slice | f64 | `33`, `4096`, `65537` |
| normL2 | Vec | f32 | `2`, `4`, `6`, `8`, `16` |
| normL2 | Vec | f64 | `3`, `8`, `12`, `16` |
| normL2 | slice | f32 | `33`, `4096`, `65537` |
| normL2 | slice | f64 | `33`, `4096`, `65537` |
| normL2Square | slice | f32 | `33`, `4096`, `65537` |
| normL2Square | slice | f64 | `33`, `4096`, `65537` |
| outer | Mat | f32 | `3x3`, `6x6` |
| outer | Mat | f64 | `12x12` |
| outer | MatView | f32 | `6x6`, `12x12`, `3`, `33`, `128`, `512` |
| outer | MatView | f64 | `6x6`, `12x12`, `33`, `128`, `512` |
| outerAdd | Mat | f32 | `4`, `6` |
| outerAdd | Mat | f64 | `4`, `12` |
| outerAdd | MatView | f32 | `8`, `12`, `33`, `128`, `512` |
| outerAdd | MatView | f64 | `8`, `12`, `33`, `128`, `512` |
| permute | slice | f32 | `33`, `4096`, `65537` |
| permute | slice | f64 | `33`, `4096`, `65537` |
| rowops | Mat | f32 | `3`, `4`, `6`, `8` |
| rowops | Mat | f64 | `3`, `8` |
| rowops | MatView | f32 | `3`, `12` |
| rowops | MatView | f64 | `3`, `6`, `8`, `12` |
| rowopsRect | Mat | f32 | `4x8x3`, `12x6x3` |
| rowopsRect | Mat | f64 | `2x3x4`, `4x8x3`, `6x12x8`, `12x6x3` |
| rowopsRect | MatView | f32 | `2x3x4` |
| rowopsRect | MatView | f64 | `4x8x3`, `6x12x8`, `12x6x3` |
| scale | slice | f32 | `33`, `4096`, `65537` |
| scale | slice | f64 | `33`, `4096`, `65537` |
| scaleMatrix | MatView | f32 | `3`, `33`, `128`, `512` |
| scaleMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| scaleRow | MatView | f64 | `33` |
| stream | NDArray | f32 | `256`, `32x32`, `8x8x8`, `4x8x8x8`, `2x4x8x8x8`, `8x8x16`, `4x8x8x4` |
| stream | NDArray | f64 | `256`, `32x32`, `8x8x8`, `4x8x8x8`, `2x4x8x8x8`, `8x8x16`, `4x8x8x4` |
| sub | slice | f32 | `33`, `4096`, `65537` |
| sub | slice | f64 | `33`, `4096`, `65537` |
| subMatrix | MatView | f32 | `33`, `128`, `512` |
| subMatrix | MatView | f64 | `3`, `33`, `128`, `512` |
| sum | slice | f32 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| sum | slice | f64 | `16`, `31`, `64`, `257`, `1003`, `4096`, `65537`, `1048576` |
| trace | MatView | f32 | `33`, `128`, `512` |
| trace | MatView | f64 | `33`, `128`, `512` |
| transpose | Mat | f32 | `6`, `8`, `12` |
| transpose | Mat | f64 | `4`, `8` |
| transpose | MatView | f32 | `6`, `8`, `12`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| transpose | MatView | f64 | `8`, `12`, `16`, `32`, `64`, `127`, `128`, `256`, `512`, `1024` |
| transposeRect | Mat | f32 | `2x3x4`, `3x2x3`, `4x8x3` |
| transposeRect | Mat | f64 | `2x3x4`, `3x2x3`, `4x8x3`, `12x6x3` |
| transposeRect | MatView | f64 | `12x6x3` |

#### Not significant

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| addScaledRow | MatView | f32 | `3`, `33`, `128`, `512` |
| addScaledRow | MatView | f64 | `3`, `128` |
| allFinite | slice | f32 | `3` |
| axpy | Vec | f64 | `3`, `6` |
| axpy | slice | f64 | `3` |
| cholesky | Mat | f32 | `6` |
| cholesky | Mat | f64 | `2`, `4`, `12` |
| choleskyBatch16 | Mat | f32 | `8x8` |
| choleskyBatch16 | Mat | f64 | `3x3` |
| choleskyReuse | MatView | f32 | `2`, `4`, `64` |
| choleskyReuse | MatView | f64 | `8` |
| det | Mat | f64 | `2x2`, `4x4` |
| div | slice | f32 | `3` |
| div | slice | f64 | `3` |
| dot | Vec | f32 | `12` |
| dot | Vec | f64 | `4`, `6` |
| dot | VecView | f32 | `31` |
| factorCholesky | Mat | f64 | `4x4` |
| factorCholesky | MatView | f32 | `2x2` |
| factorLU | Mat | f64 | `4x4` |
| fill | slice | f32 | `3` |
| gauss | Mat | f64 | `3`, `3x3.pivot_required` |
| gauss | MatView | f32 | `2` |
| gauss | MatView | f64 | `2` |
| lu | Mat | f32 | `12`, `3x3.dense_random` |
| lu | Mat | f64 | `4` |
| luBatch16 | Mat | f32 | `6x6` |
| luBatch16 | Mat | f64 | `3x3`, `6x6` |
| luReuse | Mat | f32 | `4`, `6` |
| luReuse | Mat | f64 | `8` |
| luReuse | MatView | f32 | `2` |
| luReuse | MatView | f64 | `6` |
| matmul | Mat | f32 | `3x3.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matmul | Mat | f64 | `2`, `3x3.pivot_required`, `3x3.dense_random` |
| matmulRect | Mat | f64 | `3x2x3` |
| matrixAllFinite | MatView | f32 | `3` |
| matvec | Mat | f32 | `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| matvec | Mat | f64 | `3`, `6x6.pivot_required`, `6x6.signed_alternating` |
| matvec | MatView | f32 | `2`, `4`, `8`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `12x12.dense_random` |
| matvec | MatView | f64 | `2`, `3`, `4`, `3x3.signed_alternating`, `3x3.dense_random` |
| matvecRect | Mat | f32 | `2x3x4`, `3x2x3`, `12x6x3` |
| matvecRect | Mat | f64 | `2x3x4`, `12x6x3` |
| matvecRect | MatView | f32 | `2x3x4`, `3x2x3`, `12x6x3` |
| min | slice | f64 | `3` |
| mul | slice | f32 | `3`, `7`, `31` |
| normL2 | Vec | f32 | `3` |
| normL2 | Vec | f64 | `4` |
| normL2 | slice | f64 | `3` |
| normL2Square | slice | f32 | `3` |
| normL2Square | slice | f64 | `3` |
| outer | Mat | f64 | `3x3` |
| outer | MatView | f32 | `3x3` |
| outer | MatView | f64 | `3x3` |
| outerAdd | Mat | f32 | `2`, `8` |
| outerAdd | Mat | f64 | `2`, `3`, `8` |
| outerAdd | MatView | f32 | `6` |
| rowops | Mat | f32 | `2`, `12` |
| rowops | Mat | f64 | `4`, `6` |
| rowops | MatView | f32 | `2`, `8` |
| rowops | MatView | f64 | `4` |
| rowopsRect | MatView | f32 | `4x8x3`, `6x12x8` |
| scale | slice | f32 | `3` |
| scale | slice | f64 | `3` |
| scaleRow | MatView | f32 | `33`, `128`, `512` |
| scaleRow | MatView | f64 | `128` |
| sub | slice | f32 | `3` |
| sub | slice | f64 | `3` |
| sum | slice | f64 | `1` |
| transpose | Mat | f32 | `4` |

#### Slower

| Operation | Container | Dtype | Case variants |
|---|---|---|---|
| add | slice | f32 | `1`, `3`, `7`, `31` |
| add | slice | f64 | `1`, `3`, `7` |
| addScaledRow | MatView | f64 | `512` |
| allFinite | slice | f64 | `3` |
| axpy | Vec | f32 | `12` |
| axpy | Vec | f64 | `2`, `4` |
| axpy | slice | f32 | `3` |
| cholesky | Mat | f32 | `2`, `3`, `3x3.signed_alternating` |
| cholesky | Mat | f64 | `3`, `6`, `3x3.signed_alternating` |
| cholesky | MatView | f32 | `2`, `3`, `3x3.signed_alternating` |
| cholesky | MatView | f64 | `2`, `3`, `3x3.signed_alternating` |
| choleskyBatch16 | Mat | f32 | `2x2`, `3x3`, `4x4`, `12x12` |
| choleskyBatch16 | Mat | f64 | `2x2`, `4x4`, `6x6`, `8x8`, `12x12` |
| choleskyBatch16 | MatView | f32 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| choleskyBatch16 | MatView | f64 | `2x2`, `3x3`, `4x4`, `6x6`, `8x8`, `12x12` |
| choleskyReuse | Mat | f32 | `2`, `3`, `4`, `6`, `8`, `12` |
| choleskyReuse | Mat | f64 | `2`, `3`, `4`, `6`, `8`, `12` |
| choleskyReuse | MatView | f32 | `3`, `6`, `8`, `12`, `16`, `32`, `128`, `256` |
| choleskyReuse | MatView | f64 | `2`, `3`, `4`, `6`, `12`, `16`, `32`, `64`, `128` |
| det | Mat | f32 | `2x2`, `3x3` |
| det | Mat | f64 | `3x3` |
| dot | Vec | f32 | `2` |
| dot | Vec | f64 | `3` |
| dot | VecView | f32 | `1`, `3`, `7` |
| dot | VecView | f64 | `1`, `3`, `7` |
| dotBatch3 | slice | f32 | `3`, `33` |
| dotBatch3 | slice | f64 | `3`, `33`, `4096`, `65537` |
| factorCholesky | Mat | f32 | `2x2`, `3x3` |
| factorCholesky | Mat | f64 | `2x2`, `3x3` |
| factorCholesky | MatView | f32 | `3x3` |
| factorCholesky | MatView | f64 | `2x2`, `3x3` |
| factorLU | Mat | f32 | `2x2`, `3x3` |
| factorLU | Mat | f64 | `2x2` |
| factorLU | MatView | f32 | `2x2`, `3x3` |
| factorLU | MatView | f64 | `2x2` |
| fill | slice | f64 | `3` |
| gauss | Mat | f32 | `2`, `3`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| gauss | Mat | f64 | `2` |
| gauss | MatView | f32 | `3`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| inv | Mat | f32 | `2x2`, `3x3` |
| inv | Mat | f64 | `2x2`, `3x3` |
| lu | Mat | f32 | `2`, `3`, `3x3.pivot_required`, `3x3.signed_alternating` |
| lu | Mat | f64 | `2`, `3`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| lu | MatView | f32 | `2`, `3`, `3x3.pivot_required`, `3x3.signed_alternating`, `3x3.dense_random` |
| lu | MatView | f64 | `2` |
| luBatch16 | Mat | f32 | `2x2`, `3x3`, `4x4`, `8x8`, `12x12` |
| luBatch16 | Mat | f64 | `2x2`, `4x4`, `8x8`, `12x12` |
| luBatch16 | MatView | f32 | `2x2`, `3x3`, `4x4`, `12x12` |
| luBatch16 | MatView | f64 | `2x2`, `3x3`, `4x4`, `6x6`, `12x12` |
| luReuse | Mat | f32 | `2`, `3`, `8`, `12` |
| luReuse | Mat | f64 | `2`, `3`, `4`, `6`, `12` |
| luReuse | MatView | f32 | `3`, `6`, `8`, `12`, `16`, `32`, `64`, `128`, `256`, `512` |
| luReuse | MatView | f64 | `2`, `3`, `4`, `8`, `12`, `16`, `32` |
| matmul | Mat | f32 | `4`, `12`, `12x12.pivot_required`, `12x12.signed_alternating`, `12x12.dense_random` |
| matmul | Mat | f64 | `3`, `4`, `3x3.signed_alternating` |
| matmul | MatView | f32 | `2`, `3`, `4`, `6`, `8`, `12`, `3x3.pivot_required`, `6x6.pivot_required`, `12x12.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `12x12.signed_alternating`, `3x3.dense_random`, `6x6.dense_random`, `12x12.dense_random` |
| matmul | MatView | f64 | `2`, `3`, `4`, `6`, `3x3.pivot_required`, `6x6.pivot_required`, `3x3.signed_alternating`, `6x6.signed_alternating`, `3x3.dense_random`, `6x6.dense_random` |
| matmulRect | Mat | f32 | `6x12x8`, `12x6x3` |
| matmulRect | Mat | f64 | `12x6x3` |
| matmulRect | MatView | f32 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8`, `12x6x3` |
| matmulRect | MatView | f64 | `2x3x4`, `3x2x3`, `4x8x3`, `12x6x3` |
| matrixNorm | MatView | f32 | `3` |
| matvec | Mat | f32 | `12` |
| matvec | Mat | f64 | `6`, `6x6.dense_random` |
| matvec | MatView | f32 | `3`, `6`, `12`, `12x12.pivot_required`, `6x6.signed_alternating`, `6x6.dense_random` |
| matvec | MatView | f64 | `6`, `3x3.pivot_required`, `6x6.dense_random` |
| matvecRect | MatView | f32 | `4x8x3` |
| matvecRect | MatView | f64 | `2x3x4`, `3x2x3`, `12x6x3` |
| max | slice | f32 | `1`, `3`, `7`, `16` |
| max | slice | f64 | `1`, `3` |
| maxAbs | slice | f32 | `3` |
| maxAbs | slice | f64 | `3` |
| mean | slice | f32 | `3` |
| min | slice | f32 | `3` |
| mul | slice | f32 | `1` |
| mul | slice | f64 | `1`, `3`, `7` |
| normL1 | slice | f32 | `3` |
| normL1 | slice | f64 | `3` |
| normL2 | Vec | f32 | `12` |
| normL2 | Vec | f64 | `2`, `6` |
| normL2 | slice | f32 | `3` |
| outer | Mat | f32 | `12x12` |
| outer | Mat | f64 | `6x6` |
| outer | MatView | f64 | `3` |
| outerAdd | Mat | f32 | `3`, `12` |
| outerAdd | Mat | f64 | `6` |
| outerAdd | MatView | f32 | `2`, `3`, `4` |
| outerAdd | MatView | f64 | `2`, `3`, `4`, `6` |
| permute | slice | f32 | `3` |
| permute | slice | f64 | `3` |
| rowops | Mat | f64 | `2`, `12` |
| rowops | MatView | f32 | `4`, `6` |
| rowops | MatView | f64 | `2` |
| rowopsRect | Mat | f32 | `2x3x4`, `3x2x3`, `6x12x8` |
| rowopsRect | Mat | f64 | `3x2x3` |
| rowopsRect | MatView | f32 | `3x2x3`, `12x6x3` |
| rowopsRect | MatView | f64 | `2x3x4`, `3x2x3` |
| scaleRow | MatView | f32 | `3` |
| scaleRow | MatView | f64 | `3`, `512` |
| subMatrix | MatView | f32 | `3` |
| sum | slice | f32 | `1`, `3`, `7` |
| sum | slice | f64 | `3`, `7` |
| trace | MatView | f32 | `3` |
| trace | MatView | f64 | `3` |
| transpose | Mat | f32 | `2`, `3` |
| transpose | Mat | f64 | `2`, `3`, `6`, `12` |
| transpose | MatView | f32 | `2`, `3`, `4` |
| transpose | MatView | f64 | `2`, `3`, `4`, `6` |
| transposeRect | Mat | f32 | `6x12x8`, `12x6x3` |
| transposeRect | Mat | f64 | `6x12x8` |
| transposeRect | MatView | f32 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8`, `12x6x3` |
| transposeRect | MatView | f64 | `2x3x4`, `3x2x3`, `4x8x3`, `6x12x8` |

## Data and reproduction

- [Per-case statistical CSV](../benchmarks/results/simd-512-ranksum.ranksum.csv) with p, BH/BY q, rank probability, medians, bounds and classifications.
- [Full statistical JSON](../benchmarks/results/simd-512-ranksum.ranksum.json) including controls and raw-file SHA-256 hashes.
- Analysis: `.venv/bin/python tools/analyze_simd_performance.py --prefix simd-512-ranksum --bits 512`.
- Benchmark: `.venv/bin/python tools/run_simd_benchmarks.py --label-prefix simd-512-ranksum --simd-bits 512 --samples 10 --target-ms 10 --include-slow`.
- Raw outputs remain ignored by Git; reports are explicitly requested machine-specific snapshots. Public scalar defaults and 256-bit SIMD implementations are unchanged.
