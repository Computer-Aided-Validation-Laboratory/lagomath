# 256-bit Zig SIMD Performance Report

Dataset: `zig-simd-256`, AMD Ryzen 7 8845HS w/ Radeon 780M Graphics, Zig 0.17.1; 1,114 workloads comparing scalar/auto-vectorised Zig against explicit 256-bit manual SIMD in wall-clock time per call (10 samples each).

Measured window (UTC, including traversal controls): 2026-12-22T14:54:19.547263+00:00 to 2026-12-22T15:01:50.012656+00:00. SciPy 1.18.1.

## Methodology

- Wall-clock time per operation (`elapsed_ns / repetitions`) measured with a native monotonic clock in Zig `ReleaseFast` (native CPU target, FP contraction disabled, compiler auto-vectorisation enabled). Manual width: 8 f32 / 4 f64 lanes. Allocation/JSON/setup excluded; dispatch, barriers and case-specific resets/copies included. No suspend detected.
- Two-sided Wilcoxon rank-sum / Mann-Whitney U test (exact U distribution, or exact permutation test for ties) with Benjamini-Hochberg FDR adjustment (`q_bh < 0.05`) across all 1,114 primary comparisons (58 matching-traversal controls adjusted separately).
- Significant cases are labelled `Faster` or `Slower` only when median wall-clock time and rank directions agree. `Speedup = auto median / manual median` (> 1 favours manual SIMD).

## Summary counts

| Significant faster | Not significant | Significant slower | Not faster |
|---:|---:|---:|---:|
| 705 | 99 | 310 | 409 |

Sensitivity to multiple-testing correction:

| Correction | Faster | Not significant | Slower |
|---|---:|---:|---:|
| Unadjusted p < 0.05 | 705 | 99 | 310 |
| BH q < 0.05 (primary) | 705 | 99 | 310 |
| BY q < 0.05 | 681 | 151 | 282 |

## Key findings

- **Size trend:** dimensions <= 16 have 380/760 significant wins and 292 slowdowns (median speedup 1.013x); dimensions > 16 have 325/354 wins and 18 slowdowns (median speedup 2.713x).
- **`dotBatch3`:** 1 faster / 1 not significant / 6 slower; median speedup 0.800x.
- **`lu`:** 54 faster / 0 not significant / 18 slower; median speedup 1.075x.
- **`cholesky`:** 21 faster / 4 not significant / 23 slower; median speedup 0.993x.
- **`luReuse`:** 10 faster / 9 not significant / 17 slower; median speedup 0.991x.
- **Million-element dot:** f32: 628.794 µs auto vs 81.253 µs manual (7.74x), f64: 676.027 µs auto vs 219.157 µs manual (3.08x).

## Wall-clock performance by operation

Each row summarises all shapes and dtypes for that operation (median of per-case median wall-clock times, plus fastest/slowest manual case).

| Operation | Cases | Faster / NS / Slower | Median auto | Median manual | Manual range | Median speedup |
|---|---:|---:|---:|---:|---:|---:|
| `add` | 22 | 16 / 3 / 3 | 22.119 ns | 14.380 ns | 11.682 ns - 447.964 µs | 1.379x |
| `addMatrix` | 16 | 16 / 0 / 0 | 3.907 µs | 1.904 µs | 9.437 ns - 430.390 µs | 2.765x |
| `addScaledRow` | 8 | 4 / 2 / 2 | 498.857 ns | 486.255 ns | 17.585 ns - 34.946 µs | 1.022x |
| `allFinite` | 8 | 7 / 0 / 1 | 587.457 ns | 118.252 ns | 10.095 ns - 6.876 µs | 2.650x |
| `axpy` | 22 | 12 / 7 / 3 | 5.995 ns | 5.831 ns | 5.213 ns - 16.539 µs | 1.030x |
| `cholesky` | 48 | 21 / 4 / 23 | 188.806 ns | 182.791 ns | 21.915 ns - 11.822 ms | 0.993x |
| `choleskyBatch16` | 24 | 4 / 1 / 19 | 401.120 ns | 471.646 ns | 42.908 ns - 3.399 µs | 0.946x |
| `choleskyReuse` | 36 | 6 / 6 / 24 | 92.065 ns | 104.731 ns | 2.964 ns - 701.280 µs | 0.974x |
| `det` | 6 | 3 / 1 / 2 | 20.705 ns | 21.133 ns | 19.635 ns - 22.401 ns | 1.021x |
| `div` | 8 | 6 / 1 / 1 | 1.257 µs | 175.024 ns | 16.459 ns - 16.927 µs | 3.067x |
| `divMatrix` | 8 | 8 / 0 / 0 | 5.790 µs | 777.475 ns | 8.335 ns - 68.575 µs | 3.952x |
| `dot` | 36 | 28 / 0 / 8 | 4.560 ns | 3.958 ns | 1.547 ns - 219.157 µs | 1.347x |
| `dotBatch3` | 8 | 1 / 1 / 6 | 976.389 ns | 1.328 µs | 22.661 ns - 43.544 µs | 0.800x |
| `factorCholesky` | 36 | 19 / 1 / 16 | 157.718 ns | 158.375 ns | 21.612 ns - 11.591 ms | 1.031x |
| `factorLU` | 36 | 29 / 0 / 7 | 163.737 ns | 140.975 ns | 20.522 ns - 5.535 ms | 1.281x |
| `fill` | 8 | 5 / 0 / 3 | 121.730 ns | 63.226 ns | 18.481 ns - 3.573 µs | 1.046x |
| `fillMatrix` | 8 | 5 / 0 / 3 | 262.668 ns | 243.717 ns | 7.670 ns - 16.787 µs | 1.030x |
| `gauss` | 60 | 38 / 6 / 16 | 100.353 ns | 110.998 ns | 16.872 ns - 442.041 ns | 1.082x |
| `inv` | 6 | 4 / 1 / 1 | 25.173 ns | 23.888 ns | 21.222 ns - 33.321 ns | 1.056x |
| `lu` | 72 | 54 / 0 / 18 | 197.515 ns | 177.218 ns | 22.587 ns - 6.046 ms | 1.075x |
| `luBatch16` | 24 | 5 / 3 / 16 | 693.480 ns | 680.565 ns | 73.372 ns - 3.966 µs | 0.974x |
| `luReuse` | 36 | 10 / 9 / 17 | 110.914 ns | 118.327 ns | 4.479 ns - 270.197 µs | 0.991x |
| `matmul` | 74 | 36 / 9 / 29 | 75.667 ns | 57.167 ns | 8.342 ns - 19.773 ms | 1.010x |
| `matmulRect` | 24 | 11 / 1 / 12 | 18.104 ns | 21.890 ns | 2.855 ns - 12.341 µs | 0.993x |
| `matrixAllFinite` | 8 | 8 / 0 / 0 | 2.127 µs | 479.728 ns | 11.489 ns - 25.802 µs | 4.417x |
| `matrixMaxAbs` | 8 | 6 / 1 / 1 | 3.501 µs | 1.199 µs | 11.452 ns - 70.349 µs | 1.596x |
| `matrixNorm` | 8 | 7 / 1 / 0 | 5.229 µs | 715.297 ns | 9.122 ns - 42.565 µs | 4.092x |
| `matvec` | 76 | 46 / 14 / 16 | 14.625 ns | 12.371 ns | 2.298 ns - 137.002 µs | 1.504x |
| `matvecRect` | 20 | 11 / 3 / 6 | 5.771 ns | 4.630 ns | 2.084 ns - 12.165 ns | 1.028x |
| `max` | 22 | 18 / 1 / 3 | 16.145 ns | 9.478 ns | 4.947 ns - 102.807 µs | 1.707x |
| `maxAbs` | 8 | 5 / 1 / 2 | 819.590 ns | 259.397 ns | 10.076 ns - 16.537 µs | 1.347x |
| `mean` | 8 | 6 / 0 / 2 | 1.210 µs | 143.234 ns | 1.909 ns - 9.784 µs | 3.209x |
| `min` | 8 | 8 / 0 / 0 | 809.446 ns | 110.097 ns | 3.125 ns - 6.218 µs | 2.814x |
| `mul` | 22 | 15 / 3 / 4 | 25.504 ns | 16.857 ns | 14.518 ns - 452.167 µs | 1.317x |
| `mulMatrix` | 8 | 8 / 0 / 0 | 2.048 µs | 689.254 ns | 6.586 ns - 50.998 µs | 2.051x |
| `normL1` | 8 | 8 / 0 / 0 | 1.221 µs | 145.548 ns | 5.256 ns - 9.796 µs | 2.976x |
| `normL2` | 22 | 15 / 2 / 5 | 6.268 ns | 5.082 ns | 4.578 ns - 9.812 µs | 1.084x |
| `normL2Square` | 8 | 7 / 1 / 0 | 1.224 µs | 156.365 ns | 7.797 ns - 10.383 µs | 2.733x |
| `outer` | 20 | 17 / 0 / 3 | 27.232 ns | 21.244 ns | 9.330 ns - 18.611 µs | 1.156x |
| `outerAdd` | 30 | 23 / 1 / 6 | 25.799 ns | 22.171 ns | 10.104 ns - 55.002 µs | 1.199x |
| `permute` | 8 | 4 / 2 / 2 | 542.253 ns | 534.218 ns | 20.229 ns - 36.635 µs | 1.013x |
| `rowops` | 24 | 15 / 4 / 5 | 22.761 ns | 22.470 ns | 13.707 ns - 25.974 ns | 1.026x |
| `rowopsRect` | 20 | 13 / 1 / 6 | 6.016 ns | 6.417 ns | 2.698 ns - 12.403 ns | 1.051x |
| `scale` | 8 | 5 / 1 / 2 | 433.369 ns | 72.594 ns | 17.714 ns - 8.041 µs | 1.391x |
| `scaleMatrix` | 8 | 8 / 0 / 0 | 1.803 µs | 471.976 ns | 6.644 ns - 34.695 µs | 2.658x |
| `scaleRow` | 8 | 5 / 2 / 1 | 493.193 ns | 483.037 ns | 15.647 ns - 34.860 µs | 1.035x |
| `stream` | 14 | 14 / 0 / 0 | 583.387 ns | 88.640 ns | 16.854 ns - 617.676 ns | 6.494x |
| `sub` | 8 | 6 / 0 / 2 | 482.077 ns | 163.766 ns | 14.094 ns - 12.056 µs | 1.348x |
| `subMatrix` | 8 | 8 / 0 / 0 | 2.027 µs | 688.556 ns | 4.606 ns - 50.791 µs | 2.204x |
| `sum` | 22 | 18 / 1 / 3 | 14.687 ns | 4.072 ns | 1.721 ns - 159.595 µs | 3.996x |
| `trace` | 8 | 7 / 1 / 0 | 38.989 ns | 23.119 ns | 12.652 ns - 194.370 ns | 1.367x |
| `transpose` | 40 | 30 / 2 / 8 | 34.956 ns | 33.531 ns | 11.346 ns - 1.571 ms | 1.275x |
| `transposeRect` | 20 | 16 / 1 / 3 | 4.926 ns | 4.004 ns | 2.074 ns - 10.501 ns | 1.125x |

## Wall-clock performance by size, dtype and representation

### size_bucket

| Group | Cases | Faster / NS / Slower | Median auto | Median manual | Median speedup |
|---|---:|---:|---:|---:|---:|
| 1–4 | 358 | 156 / 61 / 141 | 15.448 ns | 16.619 ns | 1.002x |
| 5–16 | 402 | 224 / 27 / 151 | 78.182 ns | 64.623 ns | 1.041x |
| 17–64 | 116 | 101 / 6 / 9 | 222.176 ns | 55.581 ns | 1.639x |
| 65–256 | 80 | 76 / 2 / 2 | 15.342 µs | 3.554 µs | 2.855x |
| 257–4,096 | 110 | 102 / 3 / 5 | 2.534 µs | 989.714 ns | 3.534x |
| >4,096 | 48 | 46 / 0 / 2 | 38.497 µs | 9.804 µs | 3.824x |

### dtype

| Group | Cases | Faster / NS / Slower | Median auto | Median manual | Median speedup |
|---|---:|---:|---:|---:|---:|
| f32 | 557 | 333 / 53 / 171 | 64.169 ns | 48.591 ns | 1.047x |
| f64 | 557 | 372 / 46 / 139 | 71.122 ns | 59.063 ns | 1.088x |

### representation

| Group | Cases | Faster / NS / Slower | Median auto | Median manual | Median speedup |
|---|---:|---:|---:|---:|---:|
| Mat | 304 | 126 / 42 / 136 | 27.586 ns | 31.194 ns | 1.000x |
| MatView | 532 | 375 / 33 / 124 | 208.886 ns | 131.027 ns | 1.149x |
| NDArray | 14 | 14 / 0 / 0 | 583.387 ns | 88.640 ns | 6.494x |
| Vec | 42 | 24 / 7 / 11 | 5.306 ns | 4.798 ns | 1.030x |
| VecView | 22 | 19 / 0 / 3 | 23.612 ns | 4.635 ns | 3.586x |
| slice | 200 | 147 / 17 / 36 | 27.497 ns | 22.513 ns | 1.494x |

## Matrix multiplication: traversal control

Comparator is scalar Zig using the same microtile traversal with compiler auto-vectorisation enabled.

| Faster than control | Not significant | Slower than control |
|---:|---:|---:|
| 52 | 2 | 4 |

| f64 square side | Control median | Manual median | Speedup vs control | q (BH) | Outcome |
|---:|---:|---:|---:|---:|---|
| 16 | 235.531 ns | 221.542 ns | 1.063x | 1.23e-05 | Faster |
| 64 | 15.002 µs | 14.412 µs | 1.041x | 1.23e-05 | Faster |
| 128 | 115.433 µs | 117.141 µs | 0.985x | 1.23e-05 | Slower |
| 256 | 1.065 ms | 1.117 ms | 0.953x | 0.00159 | Slower |
| 512 | 29.196 ms | 19.773 ms | 1.477x | 1.23e-05 | Faster |

## Representative wins, losses and inconclusive cases

| Case | Auto median | Manual median | Speedup | q (BH) | Outcome |
|---|---:|---:|---:|---:|---|
| `bench.matmul.MatView.512.f64` | 733.582 ms | 19.773 ms | 37.101x | 1.5e-05 | Faster |
| `bench.matmul.MatView.512.f32` | 329.695 ms | 5.235 ms | 62.979x | 1.5e-05 | Faster |
| `bench.matmul.MatView.256.f64` | 30.388 ms | 1.117 ms | 27.208x | 1.5e-05 | Faster |
| `bench.choleskyReuse.MatView.512.f32` | 321.490 µs | 325.022 µs | 0.989x | 0.23 | Not significant |
| `bench.choleskyReuse.MatView.256.f64` | 68.021 µs | 68.455 µs | 0.994x | 0.294 | Not significant |
| `bench.addScaledRow.MatView.512.f32` | 17.453 µs | 17.127 µs | 1.019x | 0.0818 | Not significant |
| `bench.dotBatch3.slice.65537.f64` | 33.153 µs | 43.544 µs | 0.761x | 1.5e-05 | Slower |
| `bench.dotBatch3.slice.65537.f32` | 31.415 µs | 41.221 µs | 0.762x | 1.5e-05 | Slower |
| `bench.addScaledRow.MatView.512.f64` | 32.748 µs | 34.946 µs | 0.937x | 0.0319 | Slower |

## All Zig benchmark wall-clock timings

| Case | Auto median | Manual median | Speedup | Outcome |
|---|---:|---:|---:|---|
| `bench.add.slice.1.f32` | 11.752 ns | 11.682 ns | 1.006x | Not significant |
| `bench.add.slice.1.f64` | 11.250 ns | 12.201 ns | 0.922x | Slower |
| `bench.add.slice.1003.f32` | 225.425 ns | 36.346 ns | 6.202x | Faster |
| `bench.add.slice.1003.f64` | 219.395 ns | 66.802 ns | 3.284x | Faster |
| `bench.add.slice.1048576.f32` | 272.336 µs | 117.993 µs | 2.308x | Faster |
| `bench.add.slice.1048576.f64` | 636.944 µs | 447.964 µs | 1.422x | Faster |
| `bench.add.slice.16.f32` | 13.267 ns | 12.449 ns | 1.066x | Faster |
| `bench.add.slice.16.f64` | 13.118 ns | 12.009 ns | 1.092x | Faster |
| `bench.add.slice.257.f32` | 62.175 ns | 17.019 ns | 3.653x | Faster |
| `bench.add.slice.257.f64` | 63.520 ns | 23.490 ns | 2.704x | Faster |
| `bench.add.slice.3.f32` | 12.372 ns | 13.243 ns | 0.934x | Slower |
| `bench.add.slice.3.f64` | 12.223 ns | 11.883 ns | 1.029x | Not significant |
| `bench.add.slice.31.f32` | 15.550 ns | 14.568 ns | 1.067x | Faster |
| `bench.add.slice.31.f64` | 14.969 ns | 14.192 ns | 1.055x | Faster |
| `bench.add.slice.4096.f32` | 948.383 ns | 328.291 ns | 2.889x | Faster |
| `bench.add.slice.4096.f64` | 1.026 µs | 663.343 ns | 1.547x | Faster |
| `bench.add.slice.64.f32` | 21.991 ns | 13.139 ns | 1.674x | Faster |
| `bench.add.slice.64.f64` | 22.248 ns | 13.586 ns | 1.638x | Faster |
| `bench.add.slice.65537.f32` | 15.173 µs | 5.509 µs | 2.754x | Faster |
| `bench.add.slice.65537.f64` | 17.662 µs | 13.217 µs | 1.336x | Faster |
| `bench.add.slice.7.f32` | 13.671 ns | 13.945 ns | 0.980x | Slower |
| `bench.add.slice.7.f64` | 12.644 ns | 12.363 ns | 1.023x | Not significant |
| `bench.addMatrix.MatView.1024.f32` | 316.324 µs | 116.150 µs | 2.723x | Faster |
| `bench.addMatrix.MatView.1024.f64` | 627.711 µs | 430.390 µs | 1.458x | Faster |
| `bench.addMatrix.MatView.127.f32` | 3.761 µs | 1.271 µs | 2.958x | Faster |
| `bench.addMatrix.MatView.127.f64` | 4.000 µs | 2.543 µs | 1.573x | Faster |
| `bench.addMatrix.MatView.128.f32` | 3.814 µs | 1.314 µs | 2.902x | Faster |
| `bench.addMatrix.MatView.128.f64` | 4.057 µs | 2.493 µs | 1.627x | Faster |
| `bench.addMatrix.MatView.16.f32` | 57.204 ns | 9.437 ns | 6.062x | Faster |
| `bench.addMatrix.MatView.16.f64` | 54.585 ns | 15.858 ns | 3.442x | Faster |
| `bench.addMatrix.MatView.256.f32` | 15.908 µs | 5.668 µs | 2.807x | Faster |
| `bench.addMatrix.MatView.256.f64` | 17.415 µs | 12.258 µs | 1.421x | Faster |
| `bench.addMatrix.MatView.32.f32` | 220.925 ns | 30.834 ns | 7.165x | Faster |
| `bench.addMatrix.MatView.32.f64` | 211.379 ns | 59.081 ns | 3.578x | Faster |
| `bench.addMatrix.MatView.512.f32` | 63.429 µs | 23.795 µs | 2.666x | Faster |
| `bench.addMatrix.MatView.512.f64` | 66.546 µs | 47.108 µs | 1.413x | Faster |
| `bench.addMatrix.MatView.64.f32` | 961.109 ns | 325.602 ns | 2.952x | Faster |
| `bench.addMatrix.MatView.64.f64` | 1.012 µs | 660.044 ns | 1.532x | Faster |
| `bench.addScaledRow.MatView.128.f32` | 926.592 ns | 903.287 ns | 1.026x | Faster |
| `bench.addScaledRow.MatView.128.f64` | 1.721 µs | 1.791 µs | 0.961x | Slower |
| `bench.addScaledRow.MatView.3.f32` | 18.189 ns | 18.460 ns | 0.985x | Not significant |
| `bench.addScaledRow.MatView.3.f64` | 18.263 ns | 17.585 ns | 1.039x | Faster |
| `bench.addScaledRow.MatView.33.f32` | 45.975 ns | 41.725 ns | 1.102x | Faster |
| `bench.addScaledRow.MatView.33.f64` | 71.122 ns | 69.222 ns | 1.027x | Faster |
| `bench.addScaledRow.MatView.512.f32` | 17.453 µs | 17.127 µs | 1.019x | Not significant |
| `bench.addScaledRow.MatView.512.f64` | 32.748 µs | 34.946 µs | 0.937x | Slower |
| `bench.allFinite.slice.3.f32` | 10.111 ns | 10.237 ns | 0.988x | Slower |
| `bench.allFinite.slice.3.f64` | 10.629 ns | 10.095 ns | 1.053x | Faster |
| `bench.allFinite.slice.33.f32` | 16.962 ns | 11.374 ns | 1.491x | Faster |
| `bench.allFinite.slice.33.f64` | 17.810 ns | 11.703 ns | 1.522x | Faster |
| `bench.allFinite.slice.4096.f32` | 1.157 µs | 224.802 ns | 5.147x | Faster |
| `bench.allFinite.slice.4096.f64` | 1.700 µs | 449.978 ns | 3.778x | Faster |
| `bench.allFinite.slice.65537.f32` | 18.133 µs | 3.415 µs | 5.310x | Faster |
| `bench.allFinite.slice.65537.f64` | 26.662 µs | 6.876 µs | 3.877x | Faster |
| `bench.axpy.Vec.12.f32` | 5.613 ns | 5.626 ns | 0.998x | Not significant |
| `bench.axpy.Vec.12.f64` | 5.623 ns | 5.632 ns | 0.998x | Not significant |
| `bench.axpy.Vec.16.f32` | 5.804 ns | 5.743 ns | 1.011x | Not significant |
| `bench.axpy.Vec.16.f64` | 6.072 ns | 5.840 ns | 1.040x | Not significant |
| `bench.axpy.Vec.2.f32` | 5.941 ns | 5.420 ns | 1.096x | Faster |
| `bench.axpy.Vec.2.f64` | 6.050 ns | 5.213 ns | 1.161x | Faster |
| `bench.axpy.Vec.3.f32` | 5.666 ns | 5.830 ns | 0.972x | Not significant |
| `bench.axpy.Vec.3.f64` | 5.401 ns | 5.834 ns | 0.926x | Slower |
| `bench.axpy.Vec.4.f32` | 5.607 ns | 5.443 ns | 1.030x | Faster |
| `bench.axpy.Vec.4.f64` | 5.597 ns | 5.450 ns | 1.027x | Faster |
| `bench.axpy.Vec.6.f32` | 6.069 ns | 5.831 ns | 1.041x | Faster |
| `bench.axpy.Vec.6.f64` | 5.597 ns | 5.418 ns | 1.033x | Faster |
| `bench.axpy.Vec.8.f32` | 5.622 ns | 5.831 ns | 0.964x | Slower |
| `bench.axpy.Vec.8.f64` | 5.836 ns | 5.664 ns | 1.030x | Not significant |
| `bench.axpy.slice.3.f32` | 24.114 ns | 24.458 ns | 0.986x | Slower |
| `bench.axpy.slice.3.f64` | 24.729 ns | 24.833 ns | 0.996x | Not significant |
| `bench.axpy.slice.33.f32` | 26.747 ns | 24.928 ns | 1.073x | Faster |
| `bench.axpy.slice.33.f64` | 26.649 ns | 26.236 ns | 1.016x | Faster |
| `bench.axpy.slice.4096.f32` | 1.165 µs | 331.903 ns | 3.509x | Faster |
| `bench.axpy.slice.4096.f64` | 1.414 µs | 902.409 ns | 1.567x | Faster |
| `bench.axpy.slice.65537.f32` | 19.889 µs | 7.297 µs | 2.726x | Faster |
| `bench.axpy.slice.65537.f64` | 24.943 µs | 16.539 µs | 1.508x | Faster |
| `bench.cholesky.Mat.12.f32` | 455.640 ns | 494.298 ns | 0.922x | Slower |
| `bench.cholesky.Mat.12.f64` | 516.182 ns | 629.292 ns | 0.820x | Slower |
| `bench.cholesky.Mat.12x12.signed_alternating.f32` | 447.477 ns | 496.453 ns | 0.901x | Slower |
| `bench.cholesky.Mat.12x12.signed_alternating.f64` | 504.529 ns | 629.530 ns | 0.801x | Slower |
| `bench.cholesky.Mat.2.f32` | 20.927 ns | 21.915 ns | 0.955x | Slower |
| `bench.cholesky.Mat.2.f64` | 25.143 ns | 26.359 ns | 0.954x | Slower |
| `bench.cholesky.Mat.3.f32` | 39.519 ns | 44.076 ns | 0.897x | Slower |
| `bench.cholesky.Mat.3.f64` | 48.692 ns | 48.577 ns | 1.002x | Not significant |
| `bench.cholesky.Mat.3x3.signed_alternating.f32` | 39.561 ns | 42.812 ns | 0.924x | Slower |
| `bench.cholesky.Mat.3x3.signed_alternating.f64` | 48.930 ns | 46.168 ns | 1.060x | Faster |
| `bench.cholesky.Mat.4.f32` | 56.862 ns | 56.785 ns | 1.001x | Faster |
| `bench.cholesky.Mat.4.f64` | 73.755 ns | 65.340 ns | 1.129x | Faster |
| `bench.cholesky.Mat.6.f32` | 101.927 ns | 120.244 ns | 0.848x | Slower |
| `bench.cholesky.Mat.6.f64` | 129.982 ns | 172.898 ns | 0.752x | Slower |
| `bench.cholesky.Mat.6x6.signed_alternating.f32` | 107.071 ns | 119.944 ns | 0.893x | Slower |
| `bench.cholesky.Mat.6x6.signed_alternating.f64` | 127.833 ns | 172.915 ns | 0.739x | Slower |
| `bench.cholesky.Mat.8.f32` | 198.218 ns | 183.666 ns | 1.079x | Faster |
| `bench.cholesky.Mat.8.f64` | 229.997 ns | 294.413 ns | 0.781x | Slower |
| `bench.cholesky.MatView.12.f32` | 488.282 ns | 472.110 ns | 1.034x | Faster |
| `bench.cholesky.MatView.12.f64` | 563.399 ns | 628.465 ns | 0.896x | Slower |
| `bench.cholesky.MatView.128.f32` | 163.140 µs | 140.822 µs | 1.158x | Faster |
| `bench.cholesky.MatView.128.f64` | 170.176 µs | 144.146 µs | 1.181x | Faster |
| `bench.cholesky.MatView.12x12.signed_alternating.f32` | 513.358 ns | 473.552 ns | 1.084x | Faster |
| `bench.cholesky.MatView.12x12.signed_alternating.f64` | 537.527 ns | 600.823 ns | 0.895x | Slower |
| `bench.cholesky.MatView.16.f32` | 896.870 ns | 870.134 ns | 1.031x | Faster |
| `bench.cholesky.MatView.16.f64` | 937.731 ns | 1.050 µs | 0.893x | Slower |
| `bench.cholesky.MatView.2.f32` | 53.379 ns | 52.942 ns | 1.008x | Faster |
| `bench.cholesky.MatView.2.f64` | 60.911 ns | 66.751 ns | 0.913x | Slower |
| `bench.cholesky.MatView.256.f32` | 1.349 ms | 1.197 ms | 1.127x | Faster |
| `bench.cholesky.MatView.256.f64` | 1.434 ms | 1.206 ms | 1.189x | Faster |
| `bench.cholesky.MatView.3.f32` | 70.573 ns | 78.854 ns | 0.895x | Slower |
| `bench.cholesky.MatView.3.f64` | 81.353 ns | 81.780 ns | 0.995x | Not significant |
| `bench.cholesky.MatView.32.f32` | 3.991 µs | 3.749 µs | 1.064x | Faster |
| `bench.cholesky.MatView.32.f64` | 4.168 µs | 4.209 µs | 0.990x | Not significant |
| `bench.cholesky.MatView.3x3.signed_alternating.f32` | 74.234 ns | 83.416 ns | 0.890x | Slower |
| `bench.cholesky.MatView.3x3.signed_alternating.f64` | 82.167 ns | 80.435 ns | 1.022x | Faster |
| `bench.cholesky.MatView.4.f32` | 89.731 ns | 98.049 ns | 0.915x | Slower |
| `bench.cholesky.MatView.4.f64` | 106.597 ns | 103.088 ns | 1.034x | Faster |
| `bench.cholesky.MatView.512.f32` | 12.305 ms | 10.724 ms | 1.147x | Faster |
| `bench.cholesky.MatView.512.f64` | 12.724 ms | 11.822 ms | 1.076x | Faster |
| `bench.cholesky.MatView.6.f32` | 150.519 ns | 151.190 ns | 0.996x | Not significant |
| `bench.cholesky.MatView.6.f64` | 179.393 ns | 181.262 ns | 0.990x | Slower |
| `bench.cholesky.MatView.64.f32` | 22.460 µs | 18.499 µs | 1.214x | Faster |
| `bench.cholesky.MatView.64.f64` | 22.495 µs | 20.664 µs | 1.089x | Faster |
| `bench.cholesky.MatView.6x6.signed_alternating.f32` | 160.130 ns | 157.648 ns | 1.016x | Faster |
| `bench.cholesky.MatView.6x6.signed_alternating.f64` | 177.604 ns | 181.916 ns | 0.976x | Slower |
| `bench.cholesky.MatView.8.f32` | 249.172 ns | 216.728 ns | 1.150x | Faster |
| `bench.cholesky.MatView.8.f64` | 269.979 ns | 282.245 ns | 0.957x | Slower |
| `bench.choleskyBatch16.Mat.12x12.f32` | 1.556 µs | 2.562 µs | 0.607x | Slower |
| `bench.choleskyBatch16.Mat.12x12.f64` | 1.705 µs | 3.399 µs | 0.502x | Slower |
| `bench.choleskyBatch16.Mat.2x2.f32` | 42.026 ns | 42.908 ns | 0.979x | Slower |
| `bench.choleskyBatch16.Mat.2x2.f64` | 62.869 ns | 59.968 ns | 1.048x | Faster |
| `bench.choleskyBatch16.Mat.3x3.f32` | 72.460 ns | 73.225 ns | 0.990x | Slower |
| `bench.choleskyBatch16.Mat.3x3.f64` | 89.316 ns | 88.499 ns | 1.009x | Faster |
| `bench.choleskyBatch16.Mat.4x4.f32` | 136.800 ns | 130.295 ns | 1.050x | Faster |
| `bench.choleskyBatch16.Mat.4x4.f64` | 157.291 ns | 151.245 ns | 1.040x | Faster |
| `bench.choleskyBatch16.Mat.6x6.f32` | 311.486 ns | 319.902 ns | 0.974x | Slower |
| `bench.choleskyBatch16.Mat.6x6.f64` | 372.054 ns | 480.993 ns | 0.774x | Slower |
| `bench.choleskyBatch16.Mat.8x8.f32` | 658.807 ns | 689.282 ns | 0.956x | Slower |
| `bench.choleskyBatch16.Mat.8x8.f64` | 744.499 ns | 1.598 µs | 0.466x | Slower |
| `bench.choleskyBatch16.MatView.12x12.f32` | 2.239 µs | 2.428 µs | 0.922x | Slower |
| `bench.choleskyBatch16.MatView.12x12.f64` | 2.346 µs | 3.067 µs | 0.765x | Slower |
| `bench.choleskyBatch16.MatView.2x2.f32` | 184.000 ns | 187.467 ns | 0.982x | Slower |
| `bench.choleskyBatch16.MatView.2x2.f64` | 199.867 ns | 211.126 ns | 0.947x | Slower |
| `bench.choleskyBatch16.MatView.3x3.f32` | 313.669 ns | 318.820 ns | 0.984x | Slower |
| `bench.choleskyBatch16.MatView.3x3.f64` | 344.491 ns | 344.985 ns | 0.999x | Not significant |
| `bench.choleskyBatch16.MatView.4x4.f32` | 430.186 ns | 462.298 ns | 0.931x | Slower |
| `bench.choleskyBatch16.MatView.4x4.f64` | 467.680 ns | 501.972 ns | 0.932x | Slower |
| `bench.choleskyBatch16.MatView.6x6.f32` | 713.222 ns | 759.473 ns | 0.939x | Slower |
| `bench.choleskyBatch16.MatView.6x6.f64` | 793.659 ns | 1.080 µs | 0.735x | Slower |
| `bench.choleskyBatch16.MatView.8x8.f32` | 1.210 µs | 1.281 µs | 0.945x | Slower |
| `bench.choleskyBatch16.MatView.8x8.f64` | 1.353 µs | 1.643 µs | 0.823x | Slower |
| `bench.choleskyReuse.Mat.12.f32` | 97.261 ns | 160.002 ns | 0.608x | Slower |
| `bench.choleskyReuse.Mat.12.f64` | 107.219 ns | 214.996 ns | 0.499x | Slower |
| `bench.choleskyReuse.Mat.2.f32` | 2.945 ns | 2.964 ns | 0.994x | Slower |
| `bench.choleskyReuse.Mat.2.f64` | 3.886 ns | 3.703 ns | 1.049x | Faster |
| `bench.choleskyReuse.Mat.3.f32` | 4.941 ns | 4.957 ns | 0.997x | Slower |
| `bench.choleskyReuse.Mat.3.f64` | 5.877 ns | 5.890 ns | 0.998x | Slower |
| `bench.choleskyReuse.Mat.4.f32` | 8.626 ns | 8.514 ns | 1.013x | Faster |
| `bench.choleskyReuse.Mat.4.f64` | 9.857 ns | 9.860 ns | 1.000x | Not significant |
| `bench.choleskyReuse.Mat.6.f32` | 19.480 ns | 20.510 ns | 0.950x | Slower |
| `bench.choleskyReuse.Mat.6.f64` | 22.568 ns | 31.811 ns | 0.709x | Slower |
| `bench.choleskyReuse.Mat.8.f32` | 40.161 ns | 42.362 ns | 0.948x | Slower |
| `bench.choleskyReuse.Mat.8.f64` | 45.328 ns | 100.699 ns | 0.450x | Slower |
| `bench.choleskyReuse.MatView.12.f32` | 169.428 ns | 191.406 ns | 0.885x | Slower |
| `bench.choleskyReuse.MatView.12.f64` | 185.351 ns | 228.814 ns | 0.810x | Slower |
| `bench.choleskyReuse.MatView.128.f32` | 9.188 µs | 9.224 µs | 0.996x | Not significant |
| `bench.choleskyReuse.MatView.128.f64` | 9.585 µs | 9.474 µs | 1.012x | Faster |
| `bench.choleskyReuse.MatView.16.f32` | 252.443 ns | 269.294 ns | 0.937x | Slower |
| `bench.choleskyReuse.MatView.16.f64` | 268.876 ns | 307.367 ns | 0.875x | Slower |
| `bench.choleskyReuse.MatView.2.f32` | 35.469 ns | 35.170 ns | 1.008x | Not significant |
| `bench.choleskyReuse.MatView.2.f64` | 34.631 ns | 35.592 ns | 0.973x | Slower |
| `bench.choleskyReuse.MatView.256.f32` | 39.116 µs | 38.403 µs | 1.019x | Faster |
| `bench.choleskyReuse.MatView.256.f64` | 68.021 µs | 68.455 µs | 0.994x | Not significant |
| `bench.choleskyReuse.MatView.3.f32` | 41.989 ns | 44.048 ns | 0.953x | Not significant |
| `bench.choleskyReuse.MatView.3.f64` | 45.925 ns | 46.665 ns | 0.984x | Slower |
| `bench.choleskyReuse.MatView.32.f32` | 687.333 ns | 725.571 ns | 0.947x | Slower |
| `bench.choleskyReuse.MatView.32.f64` | 717.593 ns | 777.088 ns | 0.923x | Slower |
| `bench.choleskyReuse.MatView.4.f32` | 53.439 ns | 54.021 ns | 0.989x | Slower |
| `bench.choleskyReuse.MatView.4.f64` | 58.296 ns | 59.785 ns | 0.975x | Slower |
| `bench.choleskyReuse.MatView.512.f32` | 321.490 µs | 325.022 µs | 0.989x | Not significant |
| `bench.choleskyReuse.MatView.512.f64` | 723.686 µs | 701.280 µs | 1.032x | Faster |
| `bench.choleskyReuse.MatView.6.f32` | 77.740 ns | 79.057 ns | 0.983x | Slower |
| `bench.choleskyReuse.MatView.6.f64` | 86.868 ns | 100.774 ns | 0.862x | Slower |
| `bench.choleskyReuse.MatView.64.f32` | 2.373 µs | 2.325 µs | 1.021x | Faster |
| `bench.choleskyReuse.MatView.64.f64` | 2.343 µs | 2.439 µs | 0.961x | Slower |
| `bench.choleskyReuse.MatView.8.f32` | 105.210 ns | 108.688 ns | 0.968x | Slower |
| `bench.choleskyReuse.MatView.8.f64` | 116.468 ns | 131.538 ns | 0.885x | Slower |
| `bench.det.Mat.2x2.f32` | 21.011 ns | 19.736 ns | 1.065x | Faster |
| `bench.det.Mat.2x2.f64` | 20.399 ns | 19.635 ns | 1.039x | Faster |
| `bench.det.Mat.3x3.f32` | 20.377 ns | 22.215 ns | 0.917x | Slower |
| `bench.det.Mat.3x3.f64` | 20.364 ns | 21.031 ns | 0.968x | Slower |
| `bench.det.Mat.4x4.f32` | 22.469 ns | 22.401 ns | 1.003x | Not significant |
| `bench.det.Mat.4x4.f64` | 22.809 ns | 21.235 ns | 1.074x | Faster |
| `bench.div.slice.3.f32` | 16.635 ns | 16.583 ns | 1.003x | Not significant |
| `bench.div.slice.3.f64` | 16.127 ns | 16.459 ns | 0.980x | Slower |
| `bench.div.slice.33.f32` | 29.443 ns | 16.584 ns | 1.775x | Faster |
| `bench.div.slice.33.f64` | 39.228 ns | 16.592 ns | 2.364x | Faster |
| `bench.div.slice.4096.f32` | 2.475 µs | 333.456 ns | 7.422x | Faster |
| `bench.div.slice.4096.f64` | 3.927 µs | 968.114 ns | 4.056x | Faster |
| `bench.div.slice.65537.f32` | 39.526 µs | 5.666 µs | 6.976x | Faster |
| `bench.div.slice.65537.f64` | 63.825 µs | 16.927 µs | 3.771x | Faster |
| `bench.divMatrix.MatView.128.f32` | 10.521 µs | 1.292 µs | 8.143x | Faster |
| `bench.divMatrix.MatView.128.f64` | 15.442 µs | 3.980 µs | 3.880x | Faster |
| `bench.divMatrix.MatView.3.f32` | 9.357 ns | 8.335 ns | 1.123x | Faster |
| `bench.divMatrix.MatView.3.f64` | 10.020 ns | 8.536 ns | 1.174x | Faster |
| `bench.divMatrix.MatView.33.f32` | 684.848 ns | 82.252 ns | 8.326x | Faster |
| `bench.divMatrix.MatView.33.f64` | 1.058 µs | 262.902 ns | 4.025x | Faster |
| `bench.divMatrix.MatView.512.f32` | 170.119 µs | 25.434 µs | 6.689x | Faster |
| `bench.divMatrix.MatView.512.f64` | 244.031 µs | 68.575 µs | 3.559x | Faster |
| `bench.dot.Vec.12.f32` | 4.767 ns | 4.450 ns | 1.071x | Faster |
| `bench.dot.Vec.12.f64` | 5.035 ns | 4.050 ns | 1.243x | Faster |
| `bench.dot.Vec.16.f32` | 5.600 ns | 3.958 ns | 1.415x | Faster |
| `bench.dot.Vec.16.f64` | 5.568 ns | 3.959 ns | 1.406x | Faster |
| `bench.dot.Vec.2.f32` | 3.640 ns | 3.747 ns | 0.971x | Slower |
| `bench.dot.Vec.2.f64` | 3.524 ns | 3.549 ns | 0.993x | Slower |
| `bench.dot.Vec.3.f32` | 3.542 ns | 3.850 ns | 0.920x | Slower |
| `bench.dot.Vec.3.f64` | 3.656 ns | 3.837 ns | 0.953x | Slower |
| `bench.dot.Vec.4.f32` | 3.831 ns | 3.751 ns | 1.021x | Faster |
| `bench.dot.Vec.4.f64` | 3.743 ns | 3.542 ns | 1.057x | Faster |
| `bench.dot.Vec.6.f32` | 3.955 ns | 4.050 ns | 0.977x | Slower |
| `bench.dot.Vec.6.f64` | 4.303 ns | 3.833 ns | 1.123x | Faster |
| `bench.dot.Vec.8.f32` | 4.225 ns | 3.959 ns | 1.067x | Faster |
| `bench.dot.Vec.8.f64` | 4.353 ns | 3.751 ns | 1.160x | Faster |
| `bench.dot.VecView.1.f32` | 1.710 ns | 1.686 ns | 1.014x | Faster |
| `bench.dot.VecView.1.f64` | 1.459 ns | 1.547 ns | 0.943x | Slower |
| `bench.dot.VecView.1003.f32` | 573.034 ns | 56.812 ns | 10.087x | Faster |
| `bench.dot.VecView.1003.f64` | 583.353 ns | 129.956 ns | 4.489x | Faster |
| `bench.dot.VecView.1048576.f32` | 628.794 µs | 81.253 µs | 7.739x | Faster |
| `bench.dot.VecView.1048576.f64` | 676.027 µs | 219.157 µs | 3.085x | Faster |
| `bench.dot.VecView.16.f32` | 3.938 ns | 2.153 ns | 1.829x | Faster |
| `bench.dot.VecView.16.f64` | 3.940 ns | 2.292 ns | 1.719x | Faster |
| `bench.dot.VecView.257.f32` | 126.911 ns | 12.606 ns | 10.067x | Faster |
| `bench.dot.VecView.257.f64` | 131.334 ns | 26.424 ns | 4.970x | Faster |
| `bench.dot.VecView.3.f32` | 2.148 ns | 2.081 ns | 1.032x | Faster |
| `bench.dot.VecView.3.f64` | 1.771 ns | 2.283 ns | 0.776x | Slower |
| `bench.dot.VecView.31.f32` | 9.136 ns | 4.102 ns | 2.227x | Faster |
| `bench.dot.VecView.31.f64` | 9.436 ns | 4.146 ns | 2.276x | Faster |
| `bench.dot.VecView.4096.f32` | 2.428 µs | 287.144 ns | 8.456x | Faster |
| `bench.dot.VecView.4096.f64` | 2.428 µs | 594.246 ns | 4.087x | Faster |
| `bench.dot.VecView.64.f32` | 23.677 ns | 3.335 ns | 7.099x | Faster |
| `bench.dot.VecView.64.f64` | 23.547 ns | 5.125 ns | 4.595x | Faster |
| `bench.dot.VecView.65537.f32` | 39.163 µs | 4.903 µs | 7.987x | Faster |
| `bench.dot.VecView.65537.f64` | 40.932 µs | 9.995 µs | 4.095x | Faster |
| `bench.dot.VecView.7.f32` | 3.734 ns | 2.902 ns | 1.287x | Faster |
| `bench.dot.VecView.7.f64` | 2.499 ns | 2.710 ns | 0.922x | Slower |
| `bench.dotBatch3.slice.3.f32` | 22.677 ns | 22.661 ns | 1.001x | Not significant |
| `bench.dotBatch3.slice.3.f64` | 22.996 ns | 22.796 ns | 1.009x | Faster |
| `bench.dotBatch3.slice.33.f32` | 29.916 ns | 33.261 ns | 0.899x | Slower |
| `bench.dotBatch3.slice.33.f64` | 28.246 ns | 33.704 ns | 0.838x | Slower |
| `bench.dotBatch3.slice.4096.f32` | 1.938 µs | 2.637 µs | 0.735x | Slower |
| `bench.dotBatch3.slice.4096.f64` | 1.923 µs | 2.622 µs | 0.733x | Slower |
| `bench.dotBatch3.slice.65537.f32` | 31.415 µs | 41.221 µs | 0.762x | Slower |
| `bench.dotBatch3.slice.65537.f64` | 33.153 µs | 43.544 µs | 0.761x | Slower |
| `bench.factorCholesky.Mat.12x12.f32` | 348.479 ns | 320.073 ns | 1.089x | Faster |
| `bench.factorCholesky.Mat.12x12.f64` | 389.202 ns | 442.666 ns | 0.879x | Slower |
| `bench.factorCholesky.Mat.2x2.f32` | 21.394 ns | 21.612 ns | 0.990x | Slower |
| `bench.factorCholesky.Mat.2x2.f64` | 23.516 ns | 23.796 ns | 0.988x | Slower |
| `bench.factorCholesky.Mat.3x3.f32` | 28.188 ns | 30.764 ns | 0.916x | Slower |
| `bench.factorCholesky.Mat.3x3.f64` | 35.418 ns | 33.315 ns | 1.063x | Faster |
| `bench.factorCholesky.Mat.4x4.f32` | 41.067 ns | 40.031 ns | 1.026x | Faster |
| `bench.factorCholesky.Mat.4x4.f64` | 51.954 ns | 44.793 ns | 1.160x | Faster |
| `bench.factorCholesky.Mat.6x6.f32` | 77.269 ns | 69.597 ns | 1.110x | Faster |
| `bench.factorCholesky.Mat.6x6.f64` | 95.591 ns | 109.977 ns | 0.869x | Slower |
| `bench.factorCholesky.Mat.8x8.f32` | 143.714 ns | 133.133 ns | 1.079x | Faster |
| `bench.factorCholesky.Mat.8x8.f64` | 167.242 ns | 186.173 ns | 0.898x | Slower |
| `bench.factorCholesky.MatView.128.f32` | 152.916 µs | 130.205 µs | 1.174x | Faster |
| `bench.factorCholesky.MatView.128.f64` | 151.915 µs | 137.309 µs | 1.106x | Faster |
| `bench.factorCholesky.MatView.12x12.f32` | 345.865 ns | 309.004 ns | 1.119x | Faster |
| `bench.factorCholesky.MatView.12x12.f64` | 363.628 ns | 424.033 ns | 0.858x | Slower |
| `bench.factorCholesky.MatView.16.f32` | 651.161 ns | 573.253 ns | 1.136x | Faster |
| `bench.factorCholesky.MatView.16.f64` | 688.187 ns | 783.803 ns | 0.878x | Slower |
| `bench.factorCholesky.MatView.256.f32` | 1.311 ms | 1.153 ms | 1.136x | Faster |
| `bench.factorCholesky.MatView.256.f64` | 1.335 ms | 1.204 ms | 1.109x | Faster |
| `bench.factorCholesky.MatView.2x2.f32` | 32.012 ns | 34.628 ns | 0.924x | Slower |
| `bench.factorCholesky.MatView.2x2.f64` | 37.253 ns | 40.946 ns | 0.910x | Slower |
| `bench.factorCholesky.MatView.32.f32` | 3.307 µs | 2.990 µs | 1.106x | Faster |
| `bench.factorCholesky.MatView.32.f64` | 3.421 µs | 3.769 µs | 0.908x | Slower |
| `bench.factorCholesky.MatView.3x3.f32` | 44.133 ns | 48.591 ns | 0.908x | Slower |
| `bench.factorCholesky.MatView.3x3.f64` | 47.703 ns | 49.682 ns | 0.960x | Slower |
| `bench.factorCholesky.MatView.4x4.f32` | 57.532 ns | 62.613 ns | 0.919x | Slower |
| `bench.factorCholesky.MatView.4x4.f64` | 68.183 ns | 65.699 ns | 1.038x | Faster |
| `bench.factorCholesky.MatView.512.f32` | 11.944 ms | 10.405 ms | 1.148x | Faster |
| `bench.factorCholesky.MatView.512.f64` | 12.046 ms | 11.591 ms | 1.039x | Faster |
| `bench.factorCholesky.MatView.64.f32` | 20.110 µs | 16.004 µs | 1.257x | Faster |
| `bench.factorCholesky.MatView.64.f64` | 20.244 µs | 18.170 µs | 1.114x | Faster |
| `bench.factorCholesky.MatView.6x6.f32` | 87.107 ns | 95.465 ns | 0.912x | Slower |
| `bench.factorCholesky.MatView.6x6.f64` | 101.528 ns | 109.743 ns | 0.925x | Slower |
| `bench.factorCholesky.MatView.8x8.f32` | 148.195 ns | 142.997 ns | 1.036x | Faster |
| `bench.factorCholesky.MatView.8x8.f64` | 173.697 ns | 173.754 ns | 1.000x | Not significant |
| `bench.factorLU.Mat.12x12.f32` | 303.241 ns | 236.491 ns | 1.282x | Faster |
| `bench.factorLU.Mat.12x12.f64` | 360.237 ns | 299.719 ns | 1.202x | Faster |
| `bench.factorLU.Mat.2x2.f32` | 20.208 ns | 20.896 ns | 0.967x | Slower |
| `bench.factorLU.Mat.2x2.f64` | 26.860 ns | 20.522 ns | 1.309x | Faster |
| `bench.factorLU.Mat.3x3.f32` | 45.556 ns | 44.527 ns | 1.023x | Faster |
| `bench.factorLU.Mat.3x3.f64` | 46.928 ns | 40.384 ns | 1.162x | Faster |
| `bench.factorLU.Mat.4x4.f32` | 52.812 ns | 55.313 ns | 0.955x | Slower |
| `bench.factorLU.Mat.4x4.f64` | 60.292 ns | 52.165 ns | 1.156x | Faster |
| `bench.factorLU.Mat.6x6.f32` | 78.074 ns | 85.443 ns | 0.914x | Slower |
| `bench.factorLU.Mat.6x6.f64` | 84.895 ns | 81.101 ns | 1.047x | Faster |
| `bench.factorLU.Mat.8x8.f32` | 120.006 ns | 131.377 ns | 0.913x | Slower |
| `bench.factorLU.Mat.8x8.f64` | 146.592 ns | 115.279 ns | 1.272x | Faster |
| `bench.factorLU.MatView.128.f32` | 182.740 µs | 62.237 µs | 2.936x | Faster |
| `bench.factorLU.MatView.128.f64` | 191.401 µs | 95.646 µs | 2.001x | Faster |
| `bench.factorLU.MatView.12x12.f32` | 392.119 ns | 262.566 ns | 1.493x | Faster |
| `bench.factorLU.MatView.12x12.f64` | 460.195 ns | 322.696 ns | 1.426x | Faster |
| `bench.factorLU.MatView.16.f32` | 744.474 ns | 477.816 ns | 1.558x | Faster |
| `bench.factorLU.MatView.16.f64` | 829.446 ns | 567.559 ns | 1.461x | Faster |
| `bench.factorLU.MatView.256.f32` | 1.356 ms | 391.834 µs | 3.461x | Faster |
| `bench.factorLU.MatView.256.f64` | 1.414 ms | 631.245 µs | 2.240x | Faster |
| `bench.factorLU.MatView.2x2.f32` | 35.401 ns | 36.991 ns | 0.957x | Slower |
| `bench.factorLU.MatView.2x2.f64` | 33.461 ns | 35.097 ns | 0.953x | Slower |
| `bench.factorLU.MatView.32.f32` | 4.012 µs | 1.968 µs | 2.039x | Faster |
| `bench.factorLU.MatView.32.f64` | 4.349 µs | 2.650 µs | 1.641x | Faster |
| `bench.factorLU.MatView.3x3.f32` | 42.168 ns | 46.761 ns | 0.902x | Slower |
| `bench.factorLU.MatView.3x3.f64` | 46.218 ns | 43.793 ns | 1.055x | Faster |
| `bench.factorLU.MatView.4x4.f32` | 64.804 ns | 58.626 ns | 1.105x | Faster |
| `bench.factorLU.MatView.4x4.f64` | 71.411 ns | 55.820 ns | 1.279x | Faster |
| `bench.factorLU.MatView.512.f32` | 10.610 ms | 2.815 ms | 3.770x | Faster |
| `bench.factorLU.MatView.512.f64` | 11.629 ms | 5.535 ms | 2.101x | Faster |
| `bench.factorLU.MatView.64.f32` | 25.577 µs | 8.964 µs | 2.853x | Faster |
| `bench.factorLU.MatView.64.f64` | 27.256 µs | 13.273 µs | 2.053x | Faster |
| `bench.factorLU.MatView.6x6.f32` | 110.630 ns | 101.925 ns | 1.085x | Faster |
| `bench.factorLU.MatView.6x6.f64` | 128.772 ns | 94.844 ns | 1.358x | Faster |
| `bench.factorLU.MatView.8x8.f32` | 180.882 ns | 156.518 ns | 1.156x | Faster |
| `bench.factorLU.MatView.8x8.f64` | 223.534 ns | 150.573 ns | 1.485x | Faster |
| `bench.fill.slice.3.f32` | 18.381 ns | 19.441 ns | 0.945x | Slower |
| `bench.fill.slice.3.f64` | 18.959 ns | 19.118 ns | 0.992x | Slower |
| `bench.fill.slice.33.f32` | 18.913 ns | 19.348 ns | 0.978x | Slower |
| `bench.fill.slice.33.f64` | 19.281 ns | 18.481 ns | 1.043x | Faster |
| `bench.fill.slice.4096.f32` | 232.782 ns | 107.011 ns | 2.175x | Faster |
| `bench.fill.slice.4096.f64` | 224.178 ns | 213.783 ns | 1.049x | Faster |
| `bench.fill.slice.65537.f32` | 3.443 µs | 1.792 µs | 1.922x | Faster |
| `bench.fill.slice.65537.f64` | 4.726 µs | 3.573 µs | 1.323x | Faster |
| `bench.fillMatrix.MatView.128.f32` | 453.620 ns | 430.946 ns | 1.053x | Faster |
| `bench.fillMatrix.MatView.128.f64` | 856.941 ns | 903.300 ns | 0.949x | Slower |
| `bench.fillMatrix.MatView.3.f32` | 7.960 ns | 7.670 ns | 1.038x | Faster |
| `bench.fillMatrix.MatView.3.f64` | 7.889 ns | 8.750 ns | 0.902x | Slower |
| `bench.fillMatrix.MatView.33.f32` | 41.452 ns | 29.496 ns | 1.405x | Faster |
| `bench.fillMatrix.MatView.33.f64` | 71.716 ns | 56.489 ns | 1.270x | Faster |
| `bench.fillMatrix.MatView.512.f32` | 8.888 µs | 8.700 µs | 1.022x | Faster |
| `bench.fillMatrix.MatView.512.f64` | 16.337 µs | 16.787 µs | 0.973x | Slower |
| `bench.gauss.Mat.12.f32` | 371.499 ns | 312.114 ns | 1.190x | Faster |
| `bench.gauss.Mat.12.f64` | 432.821 ns | 394.010 ns | 1.099x | Faster |
| `bench.gauss.Mat.12x12.dense_random.f32` | 389.042 ns | 312.358 ns | 1.246x | Faster |
| `bench.gauss.Mat.12x12.dense_random.f64` | 455.965 ns | 396.116 ns | 1.151x | Faster |
| `bench.gauss.Mat.12x12.pivot_required.f32` | 413.657 ns | 326.251 ns | 1.268x | Faster |
| `bench.gauss.Mat.12x12.pivot_required.f64` | 490.287 ns | 420.658 ns | 1.166x | Faster |
| `bench.gauss.Mat.12x12.signed_alternating.f32` | 389.480 ns | 328.340 ns | 1.186x | Faster |
| `bench.gauss.Mat.12x12.signed_alternating.f64` | 455.411 ns | 395.340 ns | 1.152x | Faster |
| `bench.gauss.Mat.2.f32` | 17.095 ns | 16.872 ns | 1.013x | Not significant |
| `bench.gauss.Mat.2.f64` | 19.459 ns | 18.319 ns | 1.062x | Faster |
| `bench.gauss.Mat.3.f32` | 29.799 ns | 31.416 ns | 0.949x | Slower |
| `bench.gauss.Mat.3.f64` | 49.131 ns | 46.509 ns | 1.056x | Faster |
| `bench.gauss.Mat.3x3.dense_random.f32` | 31.281 ns | 31.558 ns | 0.991x | Slower |
| `bench.gauss.Mat.3x3.dense_random.f64` | 49.366 ns | 46.516 ns | 1.061x | Faster |
| `bench.gauss.Mat.3x3.pivot_required.f32` | 32.448 ns | 35.652 ns | 0.910x | Slower |
| `bench.gauss.Mat.3x3.pivot_required.f64` | 46.903 ns | 49.678 ns | 0.944x | Slower |
| `bench.gauss.Mat.3x3.signed_alternating.f32` | 31.401 ns | 31.441 ns | 0.999x | Not significant |
| `bench.gauss.Mat.3x3.signed_alternating.f64` | 48.876 ns | 46.475 ns | 1.052x | Faster |
| `bench.gauss.Mat.4.f32` | 60.691 ns | 52.120 ns | 1.164x | Faster |
| `bench.gauss.Mat.4.f64` | 61.159 ns | 57.394 ns | 1.066x | Faster |
| `bench.gauss.Mat.6.f32` | 85.945 ns | 98.901 ns | 0.869x | Slower |
| `bench.gauss.Mat.6.f64` | 99.794 ns | 101.913 ns | 0.979x | Slower |
| `bench.gauss.Mat.6x6.dense_random.f32` | 87.169 ns | 94.560 ns | 0.922x | Slower |
| `bench.gauss.Mat.6x6.dense_random.f64` | 100.913 ns | 100.590 ns | 1.003x | Not significant |
| `bench.gauss.Mat.6x6.pivot_required.f32` | 88.619 ns | 120.084 ns | 0.738x | Slower |
| `bench.gauss.Mat.6x6.pivot_required.f64` | 125.642 ns | 130.189 ns | 0.965x | Slower |
| `bench.gauss.Mat.6x6.signed_alternating.f32` | 87.470 ns | 99.340 ns | 0.881x | Slower |
| `bench.gauss.Mat.6x6.signed_alternating.f64` | 99.423 ns | 99.887 ns | 0.995x | Not significant |
| `bench.gauss.Mat.8.f32` | 133.516 ns | 132.847 ns | 1.005x | Not significant |
| `bench.gauss.Mat.8.f64` | 160.828 ns | 162.857 ns | 0.988x | Slower |
| `bench.gauss.MatView.12.f32` | 474.784 ns | 369.715 ns | 1.284x | Faster |
| `bench.gauss.MatView.12.f64` | 575.851 ns | 442.041 ns | 1.303x | Faster |
| `bench.gauss.MatView.12x12.dense_random.f32` | 478.874 ns | 372.325 ns | 1.286x | Faster |
| `bench.gauss.MatView.12x12.dense_random.f64` | 568.473 ns | 418.009 ns | 1.360x | Faster |
| `bench.gauss.MatView.12x12.pivot_required.f32` | 479.242 ns | 390.840 ns | 1.226x | Faster |
| `bench.gauss.MatView.12x12.pivot_required.f64` | 555.333 ns | 420.358 ns | 1.321x | Faster |
| `bench.gauss.MatView.12x12.signed_alternating.f32` | 500.257 ns | 371.294 ns | 1.347x | Faster |
| `bench.gauss.MatView.12x12.signed_alternating.f64` | 579.375 ns | 419.971 ns | 1.380x | Faster |
| `bench.gauss.MatView.2.f32` | 44.946 ns | 45.803 ns | 0.981x | Slower |
| `bench.gauss.MatView.2.f64` | 45.910 ns | 45.451 ns | 1.010x | Faster |
| `bench.gauss.MatView.3.f32` | 55.176 ns | 55.871 ns | 0.988x | Slower |
| `bench.gauss.MatView.3.f64` | 67.599 ns | 59.092 ns | 1.144x | Faster |
| `bench.gauss.MatView.3x3.dense_random.f32` | 56.904 ns | 58.192 ns | 0.978x | Slower |
| `bench.gauss.MatView.3x3.dense_random.f64` | 65.927 ns | 59.063 ns | 1.116x | Faster |
| `bench.gauss.MatView.3x3.pivot_required.f32` | 64.169 ns | 76.709 ns | 0.837x | Slower |
| `bench.gauss.MatView.3x3.pivot_required.f64` | 74.961 ns | 78.744 ns | 0.952x | Slower |
| `bench.gauss.MatView.3x3.signed_alternating.f32` | 57.824 ns | 58.099 ns | 0.995x | Not significant |
| `bench.gauss.MatView.3x3.signed_alternating.f64` | 65.854 ns | 59.429 ns | 1.108x | Faster |
| `bench.gauss.MatView.4.f32` | 79.904 ns | 77.883 ns | 1.026x | Faster |
| `bench.gauss.MatView.4.f64` | 96.415 ns | 75.802 ns | 1.272x | Faster |
| `bench.gauss.MatView.6.f32` | 141.671 ns | 126.960 ns | 1.116x | Faster |
| `bench.gauss.MatView.6.f64` | 170.757 ns | 135.299 ns | 1.262x | Faster |
| `bench.gauss.MatView.6x6.dense_random.f32` | 144.346 ns | 127.078 ns | 1.136x | Faster |
| `bench.gauss.MatView.6x6.dense_random.f64` | 170.166 ns | 134.217 ns | 1.268x | Faster |
| `bench.gauss.MatView.6x6.pivot_required.f32` | 152.386 ns | 129.916 ns | 1.173x | Faster |
| `bench.gauss.MatView.6x6.pivot_required.f64` | 179.896 ns | 148.258 ns | 1.213x | Faster |
| `bench.gauss.MatView.6x6.signed_alternating.f32` | 140.500 ns | 133.835 ns | 1.050x | Faster |
| `bench.gauss.MatView.6x6.signed_alternating.f64` | 171.631 ns | 134.830 ns | 1.273x | Faster |
| `bench.gauss.MatView.8.f32` | 226.189 ns | 196.159 ns | 1.153x | Faster |
| `bench.gauss.MatView.8.f64` | 275.057 ns | 221.442 ns | 1.242x | Faster |
| `bench.inv.Mat.2x2.f32` | 22.556 ns | 21.283 ns | 1.060x | Faster |
| `bench.inv.Mat.2x2.f64` | 22.309 ns | 21.222 ns | 1.051x | Faster |
| `bench.inv.Mat.3x3.f32` | 23.847 ns | 24.053 ns | 0.991x | Not significant |
| `bench.inv.Mat.3x3.f64` | 26.499 ns | 23.723 ns | 1.117x | Faster |
| `bench.inv.Mat.4x4.f32` | 37.120 ns | 30.972 ns | 1.198x | Faster |
| `bench.inv.Mat.4x4.f64` | 31.822 ns | 33.321 ns | 0.955x | Slower |
| `bench.lu.Mat.12.f32` | 479.949 ns | 441.454 ns | 1.087x | Faster |
| `bench.lu.Mat.12.f64` | 575.858 ns | 535.312 ns | 1.076x | Faster |
| `bench.lu.Mat.12x12.dense_random.f32` | 497.978 ns | 461.038 ns | 1.080x | Faster |
| `bench.lu.Mat.12x12.dense_random.f64` | 576.467 ns | 535.853 ns | 1.076x | Faster |
| `bench.lu.Mat.12x12.pivot_required.f32` | 516.671 ns | 447.002 ns | 1.156x | Faster |
| `bench.lu.Mat.12x12.pivot_required.f64` | 618.513 ns | 560.000 ns | 1.104x | Faster |
| `bench.lu.Mat.12x12.signed_alternating.f32` | 502.922 ns | 450.187 ns | 1.117x | Faster |
| `bench.lu.Mat.12x12.signed_alternating.f64` | 572.716 ns | 536.884 ns | 1.067x | Faster |
| `bench.lu.Mat.2.f32` | 22.228 ns | 22.587 ns | 0.984x | Slower |
| `bench.lu.Mat.2.f64` | 33.116 ns | 24.429 ns | 1.356x | Faster |
| `bench.lu.Mat.3.f32` | 63.492 ns | 65.036 ns | 0.976x | Slower |
| `bench.lu.Mat.3.f64` | 57.225 ns | 64.815 ns | 0.883x | Slower |
| `bench.lu.Mat.3x3.dense_random.f32` | 67.127 ns | 68.876 ns | 0.975x | Slower |
| `bench.lu.Mat.3x3.dense_random.f64` | 57.294 ns | 64.636 ns | 0.886x | Slower |
| `bench.lu.Mat.3x3.pivot_required.f32` | 72.510 ns | 70.825 ns | 1.024x | Faster |
| `bench.lu.Mat.3x3.pivot_required.f64` | 61.382 ns | 73.896 ns | 0.831x | Slower |
| `bench.lu.Mat.3x3.signed_alternating.f32` | 67.208 ns | 64.925 ns | 1.035x | Faster |
| `bench.lu.Mat.3x3.signed_alternating.f64` | 57.366 ns | 64.638 ns | 0.887x | Slower |
| `bench.lu.Mat.4.f32` | 86.141 ns | 88.257 ns | 0.976x | Slower |
| `bench.lu.Mat.4.f64` | 95.227 ns | 82.038 ns | 1.161x | Faster |
| `bench.lu.Mat.6.f32` | 135.841 ns | 144.569 ns | 0.940x | Slower |
| `bench.lu.Mat.6.f64` | 159.268 ns | 156.524 ns | 1.018x | Faster |
| `bench.lu.Mat.6x6.dense_random.f32` | 140.844 ns | 137.459 ns | 1.025x | Faster |
| `bench.lu.Mat.6x6.dense_random.f64` | 163.122 ns | 156.114 ns | 1.045x | Faster |
| `bench.lu.Mat.6x6.pivot_required.f32` | 148.516 ns | 169.396 ns | 0.877x | Slower |
| `bench.lu.Mat.6x6.pivot_required.f64` | 186.075 ns | 187.026 ns | 0.995x | Slower |
| `bench.lu.Mat.6x6.signed_alternating.f32` | 142.630 ns | 144.248 ns | 0.989x | Slower |
| `bench.lu.Mat.6x6.signed_alternating.f64` | 158.437 ns | 155.992 ns | 1.016x | Faster |
| `bench.lu.Mat.8.f32` | 210.396 ns | 198.709 ns | 1.059x | Faster |
| `bench.lu.Mat.8.f64` | 232.641 ns | 244.022 ns | 0.953x | Slower |
| `bench.lu.MatView.12.f32` | 592.709 ns | 476.788 ns | 1.243x | Faster |
| `bench.lu.MatView.12.f64` | 659.508 ns | 571.483 ns | 1.154x | Faster |
| `bench.lu.MatView.128.f32` | 196.179 µs | 77.497 µs | 2.531x | Faster |
| `bench.lu.MatView.128.f64` | 215.297 µs | 110.063 µs | 1.956x | Faster |
| `bench.lu.MatView.12x12.dense_random.f32` | 600.175 ns | 499.278 ns | 1.202x | Faster |
| `bench.lu.MatView.12x12.dense_random.f64` | 684.475 ns | 553.772 ns | 1.236x | Faster |
| `bench.lu.MatView.12x12.pivot_required.f32` | 587.827 ns | 486.064 ns | 1.209x | Faster |
| `bench.lu.MatView.12x12.pivot_required.f64` | 688.862 ns | 546.133 ns | 1.261x | Faster |
| `bench.lu.MatView.12x12.signed_alternating.f32` | 592.164 ns | 477.312 ns | 1.241x | Faster |
| `bench.lu.MatView.12x12.signed_alternating.f64` | 657.680 ns | 557.266 ns | 1.180x | Faster |
| `bench.lu.MatView.16.f32` | 1.080 µs | 844.365 ns | 1.279x | Faster |
| `bench.lu.MatView.16.f64` | 1.185 µs | 911.761 ns | 1.300x | Faster |
| `bench.lu.MatView.2.f32` | 53.489 ns | 55.838 ns | 0.958x | Slower |
| `bench.lu.MatView.2.f64` | 55.446 ns | 53.827 ns | 1.030x | Faster |
| `bench.lu.MatView.256.f32` | 1.420 ms | 453.493 µs | 3.132x | Faster |
| `bench.lu.MatView.256.f64` | 1.496 ms | 690.984 µs | 2.165x | Faster |
| `bench.lu.MatView.3.f32` | 72.653 ns | 74.116 ns | 0.980x | Slower |
| `bench.lu.MatView.3.f64` | 84.813 ns | 79.605 ns | 1.065x | Faster |
| `bench.lu.MatView.32.f32` | 5.122 µs | 3.114 µs | 1.645x | Faster |
| `bench.lu.MatView.32.f64` | 5.639 µs | 3.791 µs | 1.487x | Faster |
| `bench.lu.MatView.3x3.dense_random.f32` | 75.582 ns | 74.988 ns | 1.008x | Faster |
| `bench.lu.MatView.3x3.dense_random.f64` | 82.828 ns | 77.071 ns | 1.075x | Faster |
| `bench.lu.MatView.3x3.pivot_required.f32` | 84.187 ns | 95.221 ns | 0.884x | Slower |
| `bench.lu.MatView.3x3.pivot_required.f64` | 91.513 ns | 98.017 ns | 0.934x | Slower |
| `bench.lu.MatView.3x3.signed_alternating.f32` | 75.189 ns | 76.930 ns | 0.977x | Slower |
| `bench.lu.MatView.3x3.signed_alternating.f64` | 83.254 ns | 76.825 ns | 1.084x | Faster |
| `bench.lu.MatView.4.f32` | 101.105 ns | 96.866 ns | 1.044x | Faster |
| `bench.lu.MatView.4.f64` | 115.134 ns | 100.593 ns | 1.145x | Faster |
| `bench.lu.MatView.512.f32` | 11.097 ms | 3.018 ms | 3.677x | Faster |
| `bench.lu.MatView.512.f64` | 11.818 ms | 6.046 ms | 1.955x | Faster |
| `bench.lu.MatView.6.f32` | 176.662 ns | 173.662 ns | 1.017x | Faster |
| `bench.lu.MatView.6.f64` | 210.532 ns | 177.248 ns | 1.188x | Faster |
| `bench.lu.MatView.64.f32` | 29.789 µs | 13.331 µs | 2.235x | Faster |
| `bench.lu.MatView.64.f64` | 31.071 µs | 17.252 µs | 1.801x | Faster |
| `bench.lu.MatView.6x6.dense_random.f32` | 178.598 ns | 166.743 ns | 1.071x | Faster |
| `bench.lu.MatView.6x6.dense_random.f64` | 208.760 ns | 177.559 ns | 1.176x | Faster |
| `bench.lu.MatView.6x6.pivot_required.f32` | 179.892 ns | 171.612 ns | 1.048x | Faster |
| `bench.lu.MatView.6x6.pivot_required.f64` | 209.977 ns | 195.787 ns | 1.072x | Faster |
| `bench.lu.MatView.6x6.signed_alternating.f32` | 186.271 ns | 175.848 ns | 1.059x | Faster |
| `bench.lu.MatView.6x6.signed_alternating.f64` | 209.013 ns | 177.188 ns | 1.180x | Faster |
| `bench.lu.MatView.8.f32` | 294.840 ns | 255.170 ns | 1.155x | Faster |
| `bench.lu.MatView.8.f64` | 328.626 ns | 280.040 ns | 1.173x | Faster |
| `bench.luBatch16.Mat.12x12.f32` | 2.826 µs | 3.413 µs | 0.828x | Slower |
| `bench.luBatch16.Mat.12x12.f64` | 3.000 µs | 3.966 µs | 0.756x | Slower |
| `bench.luBatch16.Mat.2x2.f32` | 71.430 ns | 73.372 ns | 0.974x | Slower |
| `bench.luBatch16.Mat.2x2.f64` | 117.100 ns | 110.062 ns | 1.064x | Faster |
| `bench.luBatch16.Mat.3x3.f32` | 127.708 ns | 128.703 ns | 0.992x | Slower |
| `bench.luBatch16.Mat.3x3.f64` | 189.195 ns | 180.288 ns | 1.049x | Faster |
| `bench.luBatch16.Mat.4x4.f32` | 240.153 ns | 230.158 ns | 1.043x | Not significant |
| `bench.luBatch16.Mat.4x4.f64` | 302.946 ns | 289.962 ns | 1.045x | Faster |
| `bench.luBatch16.Mat.6x6.f32` | 693.609 ns | 703.456 ns | 0.986x | Slower |
| `bench.luBatch16.Mat.6x6.f64` | 817.284 ns | 760.255 ns | 1.075x | Faster |
| `bench.luBatch16.Mat.8x8.f32` | 1.215 µs | 1.276 µs | 0.952x | Slower |
| `bench.luBatch16.Mat.8x8.f64` | 1.368 µs | 1.603 µs | 0.854x | Slower |
| `bench.luBatch16.MatView.12x12.f32` | 3.183 µs | 3.265 µs | 0.975x | Slower |
| `bench.luBatch16.MatView.12x12.f64` | 3.198 µs | 3.770 µs | 0.848x | Slower |
| `bench.luBatch16.MatView.2x2.f32` | 267.773 ns | 276.858 ns | 0.967x | Slower |
| `bench.luBatch16.MatView.2x2.f64` | 286.420 ns | 280.638 ns | 1.021x | Faster |
| `bench.luBatch16.MatView.3x3.f32` | 393.161 ns | 409.864 ns | 0.959x | Slower |
| `bench.luBatch16.MatView.3x3.f64` | 439.161 ns | 456.713 ns | 0.962x | Not significant |
| `bench.luBatch16.MatView.4x4.f32` | 637.030 ns | 643.371 ns | 0.990x | Slower |
| `bench.luBatch16.MatView.4x4.f64` | 693.351 ns | 657.674 ns | 1.054x | Not significant |
| `bench.luBatch16.MatView.6x6.f32` | 1.117 µs | 1.132 µs | 0.987x | Slower |
| `bench.luBatch16.MatView.6x6.f64` | 1.208 µs | 1.266 µs | 0.954x | Slower |
| `bench.luBatch16.MatView.8x8.f32` | 1.601 µs | 1.706 µs | 0.939x | Slower |
| `bench.luBatch16.MatView.8x8.f64` | 1.801 µs | 1.909 µs | 0.944x | Slower |
| `bench.luReuse.Mat.12.f32` | 173.417 ns | 220.870 ns | 0.785x | Slower |
| `bench.luReuse.Mat.12.f64` | 203.590 ns | 262.114 ns | 0.777x | Slower |
| `bench.luReuse.Mat.2.f32` | 4.453 ns | 4.479 ns | 0.994x | Slower |
| `bench.luReuse.Mat.2.f64` | 7.177 ns | 6.998 ns | 1.026x | Not significant |
| `bench.luReuse.Mat.3.f32` | 7.856 ns | 7.922 ns | 0.992x | Not significant |
| `bench.luReuse.Mat.3.f64` | 11.560 ns | 11.620 ns | 0.995x | Not significant |
| `bench.luReuse.Mat.4.f32` | 14.545 ns | 15.517 ns | 0.937x | Not significant |
| `bench.luReuse.Mat.4.f64` | 19.343 ns | 19.156 ns | 1.010x | Not significant |
| `bench.luReuse.Mat.6.f32` | 41.850 ns | 43.285 ns | 0.967x | Slower |
| `bench.luReuse.Mat.6.f64` | 52.473 ns | 48.111 ns | 1.091x | Faster |
| `bench.luReuse.Mat.8.f32` | 88.149 ns | 87.707 ns | 1.005x | Not significant |
| `bench.luReuse.Mat.8.f64` | 98.847 ns | 106.139 ns | 0.931x | Slower |
| `bench.luReuse.MatView.12.f32` | 212.678 ns | 227.600 ns | 0.934x | Slower |
| `bench.luReuse.MatView.12.f64` | 229.255 ns | 263.870 ns | 0.869x | Slower |
| `bench.luReuse.MatView.128.f32` | 16.095 µs | 15.895 µs | 1.013x | Faster |
| `bench.luReuse.MatView.128.f64` | 18.372 µs | 15.376 µs | 1.195x | Faster |
| `bench.luReuse.MatView.16.f32` | 345.632 ns | 350.395 ns | 0.986x | Slower |
| `bench.luReuse.MatView.16.f64` | 359.251 ns | 382.453 ns | 0.939x | Slower |
| `bench.luReuse.MatView.2.f32` | 36.946 ns | 38.253 ns | 0.966x | Slower |
| `bench.luReuse.MatView.2.f64` | 36.658 ns | 36.049 ns | 1.017x | Faster |
| `bench.luReuse.MatView.256.f32` | 65.726 µs | 64.291 µs | 1.022x | Faster |
| `bench.luReuse.MatView.256.f64` | 75.546 µs | 64.042 µs | 1.180x | Faster |
| `bench.luReuse.MatView.3.f32` | 44.517 ns | 44.912 ns | 0.991x | Slower |
| `bench.luReuse.MatView.3.f64` | 47.734 ns | 47.616 ns | 1.002x | Not significant |
| `bench.luReuse.MatView.32.f32` | 1.111 µs | 1.131 µs | 0.982x | Slower |
| `bench.luReuse.MatView.32.f64` | 1.126 µs | 1.169 µs | 0.964x | Not significant |
| `bench.luReuse.MatView.4.f32` | 57.573 ns | 57.618 ns | 0.999x | Not significant |
| `bench.luReuse.MatView.4.f64` | 60.964 ns | 62.811 ns | 0.971x | Slower |
| `bench.luReuse.MatView.512.f32` | 273.825 µs | 252.237 µs | 1.086x | Faster |
| `bench.luReuse.MatView.512.f64` | 298.871 µs | 270.197 µs | 1.106x | Faster |
| `bench.luReuse.MatView.6.f32` | 87.328 ns | 88.214 ns | 0.990x | Slower |
| `bench.luReuse.MatView.6.f64` | 93.871 ns | 100.620 ns | 0.933x | Slower |
| `bench.luReuse.MatView.64.f32` | 4.126 µs | 3.940 µs | 1.047x | Faster |
| `bench.luReuse.MatView.64.f64` | 4.374 µs | 4.247 µs | 1.030x | Faster |
| `bench.luReuse.MatView.8.f32` | 122.980 ns | 130.515 ns | 0.942x | Slower |
| `bench.luReuse.MatView.8.f64` | 130.559 ns | 143.177 ns | 0.912x | Slower |
| `bench.matmul.Mat.12.f32` | 74.561 ns | 203.360 ns | 0.367x | Slower |
| `bench.matmul.Mat.12.f64` | 118.015 ns | 112.344 ns | 1.050x | Faster |
| `bench.matmul.Mat.12x12.dense_random.f32` | 75.554 ns | 203.954 ns | 0.370x | Slower |
| `bench.matmul.Mat.12x12.dense_random.f64` | 123.922 ns | 112.349 ns | 1.103x | Faster |
| `bench.matmul.Mat.12x12.pivot_required.f32` | 77.456 ns | 210.853 ns | 0.367x | Slower |
| `bench.matmul.Mat.12x12.pivot_required.f64` | 118.454 ns | 112.359 ns | 1.054x | Faster |
| `bench.matmul.Mat.12x12.signed_alternating.f32` | 78.291 ns | 204.490 ns | 0.383x | Slower |
| `bench.matmul.Mat.12x12.signed_alternating.f64` | 121.659 ns | 112.472 ns | 1.082x | Faster |
| `bench.matmul.Mat.2.f32` | 9.406 ns | 9.425 ns | 0.998x | Not significant |
| `bench.matmul.Mat.2.f64` | 9.419 ns | 9.444 ns | 0.997x | Not significant |
| `bench.matmul.Mat.3.f32` | 11.177 ns | 11.221 ns | 0.996x | Not significant |
| `bench.matmul.Mat.3.f64` | 13.111 ns | 13.281 ns | 0.987x | Not significant |
| `bench.matmul.Mat.3x3.dense_random.f32` | 11.188 ns | 10.932 ns | 1.023x | Faster |
| `bench.matmul.Mat.3x3.dense_random.f64` | 13.578 ns | 13.263 ns | 1.024x | Faster |
| `bench.matmul.Mat.3x3.pivot_required.f32` | 11.185 ns | 11.222 ns | 0.997x | Slower |
| `bench.matmul.Mat.3x3.pivot_required.f64` | 13.680 ns | 13.863 ns | 0.987x | Slower |
| `bench.matmul.Mat.3x3.signed_alternating.f32` | 11.158 ns | 10.838 ns | 1.029x | Faster |
| `bench.matmul.Mat.3x3.signed_alternating.f64` | 13.884 ns | 13.677 ns | 1.015x | Not significant |
| `bench.matmul.Mat.4.f32` | 12.944 ns | 12.873 ns | 1.005x | Not significant |
| `bench.matmul.Mat.4.f64` | 13.708 ns | 20.824 ns | 0.658x | Slower |
| `bench.matmul.Mat.6.f32` | 24.100 ns | 46.669 ns | 0.516x | Slower |
| `bench.matmul.Mat.6.f64` | 37.493 ns | 57.100 ns | 0.657x | Slower |
| `bench.matmul.Mat.6x6.dense_random.f32` | 24.551 ns | 46.646 ns | 0.526x | Slower |
| `bench.matmul.Mat.6x6.dense_random.f64` | 38.058 ns | 57.234 ns | 0.665x | Slower |
| `bench.matmul.Mat.6x6.pivot_required.f32` | 25.252 ns | 46.659 ns | 0.541x | Slower |
| `bench.matmul.Mat.6x6.pivot_required.f64` | 37.516 ns | 59.650 ns | 0.629x | Slower |
| `bench.matmul.Mat.6x6.signed_alternating.f32` | 24.596 ns | 49.722 ns | 0.495x | Slower |
| `bench.matmul.Mat.6x6.signed_alternating.f64` | 36.181 ns | 57.095 ns | 0.634x | Slower |
| `bench.matmul.Mat.8.f32` | 29.729 ns | 34.945 ns | 0.851x | Slower |
| `bench.matmul.Mat.8.f64` | 33.139 ns | 57.760 ns | 0.574x | Slower |
| `bench.matmul.MatView.12.f32` | 401.921 ns | 174.575 ns | 2.302x | Faster |
| `bench.matmul.MatView.12.f64` | 400.749 ns | 103.100 ns | 3.887x | Faster |
| `bench.matmul.MatView.127.f32` | 889.736 µs | 95.646 µs | 9.302x | Faster |
| `bench.matmul.MatView.127.f64` | 845.024 µs | 133.631 µs | 6.324x | Faster |
| `bench.matmul.MatView.128.f32` | 983.497 µs | 47.394 µs | 20.752x | Faster |
| `bench.matmul.MatView.128.f64` | 1.450 ms | 117.141 µs | 12.377x | Faster |
| `bench.matmul.MatView.12x12.dense_random.f32` | 412.687 ns | 175.506 ns | 2.351x | Faster |
| `bench.matmul.MatView.12x12.dense_random.f64` | 414.420 ns | 103.973 ns | 3.986x | Faster |
| `bench.matmul.MatView.12x12.pivot_required.f32` | 397.695 ns | 174.583 ns | 2.278x | Faster |
| `bench.matmul.MatView.12x12.pivot_required.f64` | 416.780 ns | 100.981 ns | 4.127x | Faster |
| `bench.matmul.MatView.12x12.signed_alternating.f32` | 412.073 ns | 174.900 ns | 2.356x | Faster |
| `bench.matmul.MatView.12x12.signed_alternating.f64` | 409.588 ns | 100.351 ns | 4.082x | Faster |
| `bench.matmul.MatView.16.f32` | 990.512 ns | 107.513 ns | 9.213x | Faster |
| `bench.matmul.MatView.16.f64` | 987.583 ns | 221.542 ns | 4.458x | Faster |
| `bench.matmul.MatView.2.f32` | 6.970 ns | 8.361 ns | 0.834x | Slower |
| `bench.matmul.MatView.2.f64` | 6.497 ns | 8.440 ns | 0.770x | Slower |
| `bench.matmul.MatView.256.f32` | 11.599 ms | 443.620 µs | 26.147x | Faster |
| `bench.matmul.MatView.256.f64` | 30.388 ms | 1.117 ms | 27.208x | Faster |
| `bench.matmul.MatView.3.f32` | 15.384 ns | 16.048 ns | 0.959x | Slower |
| `bench.matmul.MatView.3.f64` | 13.894 ns | 16.952 ns | 0.820x | Slower |
| `bench.matmul.MatView.32.f32` | 9.837 µs | 763.878 ns | 12.877x | Faster |
| `bench.matmul.MatView.32.f64` | 9.291 µs | 1.648 µs | 5.638x | Faster |
| `bench.matmul.MatView.3x3.dense_random.f32` | 16.046 ns | 16.252 ns | 0.987x | Not significant |
| `bench.matmul.MatView.3x3.dense_random.f64` | 14.119 ns | 16.547 ns | 0.853x | Slower |
| `bench.matmul.MatView.3x3.pivot_required.f32` | 14.322 ns | 16.164 ns | 0.886x | Slower |
| `bench.matmul.MatView.3x3.pivot_required.f64` | 14.268 ns | 17.285 ns | 0.825x | Slower |
| `bench.matmul.MatView.3x3.signed_alternating.f32` | 14.851 ns | 16.654 ns | 0.892x | Slower |
| `bench.matmul.MatView.3x3.signed_alternating.f64` | 14.698 ns | 16.661 ns | 0.882x | Slower |
| `bench.matmul.MatView.4.f32` | 28.762 ns | 29.409 ns | 0.978x | Not significant |
| `bench.matmul.MatView.4.f64` | 29.290 ns | 8.342 ns | 3.511x | Faster |
| `bench.matmul.MatView.512.f32` | 329.695 ms | 5.235 ms | 62.979x | Faster |
| `bench.matmul.MatView.512.f64` | 733.582 ms | 19.773 ms | 37.101x | Faster |
| `bench.matmul.MatView.6.f32` | 78.350 ns | 81.112 ns | 0.966x | Slower |
| `bench.matmul.MatView.6.f64` | 76.834 ns | 41.669 ns | 1.844x | Faster |
| `bench.matmul.MatView.64.f32` | 101.535 µs | 5.890 µs | 17.239x | Faster |
| `bench.matmul.MatView.64.f64` | 98.475 µs | 14.412 µs | 6.833x | Faster |
| `bench.matmul.MatView.6x6.dense_random.f32` | 82.524 ns | 82.959 ns | 0.995x | Not significant |
| `bench.matmul.MatView.6x6.dense_random.f64` | 77.743 ns | 42.532 ns | 1.828x | Faster |
| `bench.matmul.MatView.6x6.pivot_required.f32` | 78.548 ns | 83.726 ns | 0.938x | Slower |
| `bench.matmul.MatView.6x6.pivot_required.f64` | 75.779 ns | 43.900 ns | 1.726x | Faster |
| `bench.matmul.MatView.6x6.signed_alternating.f32` | 76.221 ns | 87.127 ns | 0.875x | Slower |
| `bench.matmul.MatView.6x6.signed_alternating.f64` | 73.254 ns | 42.010 ns | 1.744x | Faster |
| `bench.matmul.MatView.8.f32` | 114.952 ns | 19.505 ns | 5.893x | Faster |
| `bench.matmul.MatView.8.f64` | 118.602 ns | 34.856 ns | 3.403x | Faster |
| `bench.matmulRect.Mat.12x6x3.f32` | 18.586 ns | 19.302 ns | 0.963x | Slower |
| `bench.matmulRect.Mat.12x6x3.f64` | 28.923 ns | 22.611 ns | 1.279x | Faster |
| `bench.matmulRect.Mat.2x3x4.f32` | 3.383 ns | 3.336 ns | 1.014x | Faster |
| `bench.matmulRect.Mat.2x3x4.f64` | 3.411 ns | 2.855 ns | 1.195x | Faster |
| `bench.matmulRect.Mat.3x2x3.f32` | 2.794 ns | 3.205 ns | 0.872x | Slower |
| `bench.matmulRect.Mat.3x2x3.f64` | 3.083 ns | 3.046 ns | 1.012x | Not significant |
| `bench.matmulRect.Mat.4x8x3.f32` | 7.483 ns | 7.683 ns | 0.974x | Slower |
| `bench.matmulRect.Mat.4x8x3.f64` | 10.897 ns | 11.411 ns | 0.955x | Slower |
| `bench.matmulRect.Mat.6x12x8.f32` | 17.621 ns | 21.168 ns | 0.832x | Slower |
| `bench.matmulRect.Mat.6x12x8.f64` | 17.351 ns | 45.335 ns | 0.383x | Slower |
| `bench.matmulRect.MatView.128x32x64.f32` | 74.597 µs | 6.631 µs | 11.249x | Faster |
| `bench.matmulRect.MatView.128x32x64.f64` | 74.649 µs | 12.341 µs | 6.049x | Faster |
| `bench.matmulRect.MatView.12x6x3.f32` | 115.782 ns | 91.232 ns | 1.269x | Faster |
| `bench.matmulRect.MatView.12x6x3.f64` | 114.933 ns | 119.634 ns | 0.961x | Slower |
| `bench.matmulRect.MatView.2x3x4.f32` | 15.211 ns | 17.061 ns | 0.892x | Slower |
| `bench.matmulRect.MatView.2x3x4.f64` | 15.511 ns | 9.465 ns | 1.639x | Faster |
| `bench.matmulRect.MatView.32x128x16.f32` | 27.399 µs | 1.617 µs | 16.945x | Faster |
| `bench.matmulRect.MatView.32x128x16.f64` | 27.124 µs | 3.128 µs | 8.672x | Faster |
| `bench.matmulRect.MatView.3x2x3.f32` | 14.461 ns | 16.470 ns | 0.878x | Slower |
| `bench.matmulRect.MatView.3x2x3.f64` | 13.817 ns | 18.232 ns | 0.758x | Slower |
| `bench.matmulRect.MatView.4x8x3.f32` | 23.240 ns | 30.173 ns | 0.770x | Slower |
| `bench.matmulRect.MatView.4x8x3.f64` | 21.977 ns | 33.543 ns | 0.655x | Slower |
| `bench.matmulRect.MatView.6x12x8.f32` | 139.521 ns | 26.889 ns | 5.189x | Faster |
| `bench.matmulRect.MatView.6x12x8.f64` | 136.958 ns | 43.566 ns | 3.144x | Faster |
| `bench.matrixAllFinite.MatView.128.f32` | 3.783 µs | 859.974 ns | 4.399x | Faster |
| `bench.matrixAllFinite.MatView.128.f64` | 6.874 µs | 1.509 µs | 4.556x | Faster |
| `bench.matrixAllFinite.MatView.3.f32` | 13.662 ns | 11.571 ns | 1.181x | Faster |
| `bench.matrixAllFinite.MatView.3.f64` | 15.177 ns | 11.489 ns | 1.321x | Faster |
| `bench.matrixAllFinite.MatView.33.f32` | 243.197 ns | 67.156 ns | 3.621x | Faster |
| `bench.matrixAllFinite.MatView.33.f64` | 471.655 ns | 99.481 ns | 4.741x | Faster |
| `bench.matrixAllFinite.MatView.512.f32` | 61.849 µs | 13.944 µs | 4.436x | Faster |
| `bench.matrixAllFinite.MatView.512.f64` | 116.690 µs | 25.802 µs | 4.522x | Faster |
| `bench.matrixMaxAbs.MatView.128.f32` | 6.894 µs | 2.129 µs | 3.238x | Faster |
| `bench.matrixMaxAbs.MatView.128.f64` | 6.557 µs | 4.084 µs | 1.605x | Faster |
| `bench.matrixMaxAbs.MatView.3.f32` | 10.618 ns | 11.513 ns | 0.922x | Slower |
| `bench.matrixMaxAbs.MatView.3.f64` | 11.356 ns | 11.452 ns | 0.992x | Not significant |
| `bench.matrixMaxAbs.MatView.33.f32` | 445.357 ns | 132.668 ns | 3.357x | Faster |
| `bench.matrixMaxAbs.MatView.33.f64` | 425.451 ns | 267.997 ns | 1.588x | Faster |
| `bench.matrixMaxAbs.MatView.512.f32` | 110.837 µs | 33.117 µs | 3.347x | Faster |
| `bench.matrixMaxAbs.MatView.512.f64` | 110.077 µs | 70.349 µs | 1.565x | Faster |
| `bench.matrixNorm.MatView.128.f32` | 10.459 µs | 1.280 µs | 8.173x | Faster |
| `bench.matrixNorm.MatView.128.f64` | 9.797 µs | 2.458 µs | 3.986x | Faster |
| `bench.matrixNorm.MatView.3.f32` | 9.898 ns | 9.122 ns | 1.085x | Faster |
| `bench.matrixNorm.MatView.3.f64` | 9.960 ns | 10.001 ns | 0.996x | Not significant |
| `bench.matrixNorm.MatView.33.f32` | 661.655 ns | 71.316 ns | 9.278x | Faster |
| `bench.matrixNorm.MatView.33.f64` | 633.368 ns | 150.871 ns | 4.198x | Faster |
| `bench.matrixNorm.MatView.512.f32` | 167.788 µs | 20.101 µs | 8.347x | Faster |
| `bench.matrixNorm.MatView.512.f64` | 157.199 µs | 42.565 µs | 3.693x | Faster |
| `bench.matvec.Mat.12.f32` | 23.374 ns | 42.254 ns | 0.553x | Slower |
| `bench.matvec.Mat.12.f64` | 32.498 ns | 13.804 ns | 2.354x | Faster |
| `bench.matvec.Mat.12x12.dense_random.f32` | 23.496 ns | 42.698 ns | 0.550x | Slower |
| `bench.matvec.Mat.12x12.dense_random.f64` | 34.445 ns | 13.815 ns | 2.493x | Faster |
| `bench.matvec.Mat.12x12.pivot_required.f32` | 24.077 ns | 44.936 ns | 0.536x | Slower |
| `bench.matvec.Mat.12x12.pivot_required.f64` | 32.886 ns | 13.841 ns | 2.376x | Faster |
| `bench.matvec.Mat.12x12.signed_alternating.f32` | 24.256 ns | 43.863 ns | 0.553x | Slower |
| `bench.matvec.Mat.12x12.signed_alternating.f64` | 34.101 ns | 13.851 ns | 2.462x | Faster |
| `bench.matvec.Mat.2.f32` | 7.746 ns | 7.778 ns | 0.996x | Not significant |
| `bench.matvec.Mat.2.f64` | 7.497 ns | 7.752 ns | 0.967x | Slower |
| `bench.matvec.Mat.3.f32` | 7.894 ns | 7.917 ns | 0.997x | Slower |
| `bench.matvec.Mat.3.f64` | 7.917 ns | 7.917 ns | 1.000x | Not significant |
| `bench.matvec.Mat.3x3.dense_random.f32` | 8.175 ns | 8.179 ns | 0.999x | Not significant |
| `bench.matvec.Mat.3x3.dense_random.f64` | 7.916 ns | 7.908 ns | 1.001x | Not significant |
| `bench.matvec.Mat.3x3.pivot_required.f32` | 8.044 ns | 7.916 ns | 1.016x | Not significant |
| `bench.matvec.Mat.3x3.pivot_required.f64` | 7.877 ns | 8.177 ns | 0.963x | Slower |
| `bench.matvec.Mat.3x3.signed_alternating.f32` | 8.149 ns | 7.964 ns | 1.023x | Faster |
| `bench.matvec.Mat.3x3.signed_alternating.f64` | 8.143 ns | 7.923 ns | 1.028x | Not significant |
| `bench.matvec.Mat.4.f32` | 7.722 ns | 7.711 ns | 1.001x | Not significant |
| `bench.matvec.Mat.4.f64` | 7.876 ns | 8.292 ns | 0.950x | Slower |
| `bench.matvec.Mat.6.f32` | 9.354 ns | 9.339 ns | 1.002x | Not significant |
| `bench.matvec.Mat.6.f64` | 10.525 ns | 10.158 ns | 1.036x | Faster |
| `bench.matvec.Mat.6x6.dense_random.f32` | 9.367 ns | 9.363 ns | 1.000x | Not significant |
| `bench.matvec.Mat.6x6.dense_random.f64` | 10.545 ns | 10.532 ns | 1.001x | Not significant |
| `bench.matvec.Mat.6x6.pivot_required.f32` | 9.329 ns | 9.333 ns | 1.000x | Not significant |
| `bench.matvec.Mat.6x6.pivot_required.f64` | 10.449 ns | 10.542 ns | 0.991x | Slower |
| `bench.matvec.Mat.6x6.signed_alternating.f32` | 9.430 ns | 10.097 ns | 0.934x | Slower |
| `bench.matvec.Mat.6x6.signed_alternating.f64` | 10.168 ns | 10.159 ns | 1.001x | Not significant |
| `bench.matvec.Mat.8.f32` | 10.575 ns | 12.479 ns | 0.847x | Slower |
| `bench.matvec.Mat.8.f64` | 14.141 ns | 10.363 ns | 1.365x | Faster |
| `bench.matvec.MatView.1024.f32` | 644.035 µs | 63.835 µs | 10.089x | Faster |
| `bench.matvec.MatView.1024.f64` | 605.713 µs | 137.002 µs | 4.421x | Faster |
| `bench.matvec.MatView.12.f32` | 33.575 ns | 40.445 ns | 0.830x | Slower |
| `bench.matvec.MatView.12.f64` | 34.013 ns | 19.733 ns | 1.724x | Faster |
| `bench.matvec.MatView.127.f32` | 6.808 µs | 1.145 µs | 5.946x | Faster |
| `bench.matvec.MatView.127.f64` | 6.520 µs | 1.519 µs | 4.292x | Faster |
| `bench.matvec.MatView.128.f32` | 7.027 µs | 751.408 ns | 9.352x | Faster |
| `bench.matvec.MatView.128.f64` | 6.613 µs | 1.419 µs | 4.661x | Faster |
| `bench.matvec.MatView.12x12.dense_random.f32` | 34.859 ns | 36.963 ns | 0.943x | Slower |
| `bench.matvec.MatView.12x12.dense_random.f64` | 34.459 ns | 20.504 ns | 1.681x | Faster |
| `bench.matvec.MatView.12x12.pivot_required.f32` | 36.668 ns | 40.516 ns | 0.905x | Slower |
| `bench.matvec.MatView.12x12.pivot_required.f64` | 34.138 ns | 19.974 ns | 1.709x | Faster |
| `bench.matvec.MatView.12x12.signed_alternating.f32` | 34.719 ns | 36.559 ns | 0.950x | Slower |
| `bench.matvec.MatView.12x12.signed_alternating.f64` | 34.279 ns | 19.762 ns | 1.735x | Faster |
| `bench.matvec.MatView.16.f32` | 62.910 ns | 28.771 ns | 2.187x | Faster |
| `bench.matvec.MatView.16.f64` | 60.468 ns | 29.362 ns | 2.059x | Faster |
| `bench.matvec.MatView.2.f32` | 3.756 ns | 2.298 ns | 1.635x | Faster |
| `bench.matvec.MatView.2.f64` | 3.741 ns | 2.572 ns | 1.454x | Faster |
| `bench.matvec.MatView.256.f32` | 34.920 µs | 3.021 µs | 11.560x | Faster |
| `bench.matvec.MatView.256.f64` | 34.810 µs | 6.728 µs | 5.174x | Faster |
| `bench.matvec.MatView.3.f32` | 6.218 ns | 3.337 ns | 1.863x | Faster |
| `bench.matvec.MatView.3.f64` | 5.612 ns | 3.528 ns | 1.590x | Faster |
| `bench.matvec.MatView.32.f32` | 307.079 ns | 70.050 ns | 4.384x | Faster |
| `bench.matvec.MatView.32.f64` | 291.263 ns | 79.416 ns | 3.668x | Faster |
| `bench.matvec.MatView.3x3.dense_random.f32` | 6.435 ns | 3.448 ns | 1.866x | Faster |
| `bench.matvec.MatView.3x3.dense_random.f64` | 5.692 ns | 3.540 ns | 1.608x | Faster |
| `bench.matvec.MatView.3x3.pivot_required.f32` | 6.279 ns | 3.443 ns | 1.824x | Faster |
| `bench.matvec.MatView.3x3.pivot_required.f64` | 5.678 ns | 3.656 ns | 1.553x | Faster |
| `bench.matvec.MatView.3x3.signed_alternating.f32` | 6.850 ns | 3.473 ns | 1.973x | Faster |
| `bench.matvec.MatView.3x3.signed_alternating.f64` | 6.007 ns | 3.536 ns | 1.699x | Faster |
| `bench.matvec.MatView.4.f32` | 9.558 ns | 4.959 ns | 1.927x | Faster |
| `bench.matvec.MatView.4.f64` | 7.673 ns | 7.090 ns | 1.082x | Faster |
| `bench.matvec.MatView.512.f32` | 153.741 µs | 14.375 µs | 10.695x | Faster |
| `bench.matvec.MatView.512.f64` | 150.948 µs | 30.452 µs | 4.957x | Faster |
| `bench.matvec.MatView.6.f32` | 18.844 ns | 9.177 ns | 2.053x | Faster |
| `bench.matvec.MatView.6.f64` | 13.061 ns | 12.713 ns | 1.027x | Faster |
| `bench.matvec.MatView.64.f32` | 1.587 µs | 211.625 ns | 7.497x | Faster |
| `bench.matvec.MatView.64.f64` | 1.488 µs | 345.078 ns | 4.312x | Faster |
| `bench.matvec.MatView.6x6.dense_random.f32` | 18.749 ns | 9.064 ns | 2.069x | Faster |
| `bench.matvec.MatView.6x6.dense_random.f64` | 13.326 ns | 13.184 ns | 1.011x | Not significant |
| `bench.matvec.MatView.6x6.pivot_required.f32` | 18.528 ns | 9.429 ns | 1.965x | Faster |
| `bench.matvec.MatView.6x6.pivot_required.f64` | 13.301 ns | 13.230 ns | 1.005x | Not significant |
| `bench.matvec.MatView.6x6.signed_alternating.f32` | 19.596 ns | 9.412 ns | 2.082x | Faster |
| `bench.matvec.MatView.6x6.signed_alternating.f64` | 12.853 ns | 15.182 ns | 0.847x | Slower |
| `bench.matvec.MatView.8.f32` | 15.177 ns | 12.569 ns | 1.207x | Faster |
| `bench.matvec.MatView.8.f64` | 15.108 ns | 12.263 ns | 1.232x | Faster |
| `bench.matvecRect.Mat.12x6x3.f32` | 7.771 ns | 7.862 ns | 0.988x | Slower |
| `bench.matvecRect.Mat.12x6x3.f64` | 12.049 ns | 12.165 ns | 0.990x | Slower |
| `bench.matvecRect.Mat.2x3x4.f32` | 2.709 ns | 3.017 ns | 0.898x | Slower |
| `bench.matvecRect.Mat.2x3x4.f64` | 2.813 ns | 2.812 ns | 1.000x | Not significant |
| `bench.matvecRect.Mat.3x2x3.f32` | 3.015 ns | 3.172 ns | 0.950x | Slower |
| `bench.matvecRect.Mat.3x2x3.f64` | 2.958 ns | 2.740 ns | 1.080x | Faster |
| `bench.matvecRect.Mat.4x8x3.f32` | 6.295 ns | 5.385 ns | 1.169x | Faster |
| `bench.matvecRect.Mat.4x8x3.f64` | 5.967 ns | 4.015 ns | 1.486x | Faster |
| `bench.matvecRect.Mat.6x12x8.f32` | 12.548 ns | 11.918 ns | 1.053x | Faster |
| `bench.matvecRect.Mat.6x12x8.f64` | 15.233 ns | 5.841 ns | 2.608x | Faster |
| `bench.matvecRect.MatView.12x6x3.f32` | 7.399 ns | 7.484 ns | 0.989x | Slower |
| `bench.matvecRect.MatView.12x6x3.f64` | 11.852 ns | 12.127 ns | 0.977x | Not significant |
| `bench.matvecRect.MatView.2x3x4.f32` | 2.284 ns | 2.370 ns | 0.964x | Not significant |
| `bench.matvecRect.MatView.2x3x4.f64` | 2.287 ns | 2.200 ns | 1.039x | Faster |
| `bench.matvecRect.MatView.3x2x3.f32` | 2.150 ns | 2.084 ns | 1.032x | Faster |
| `bench.matvecRect.MatView.3x2x3.f64` | 2.272 ns | 2.163 ns | 1.050x | Faster |
| `bench.matvecRect.MatView.4x8x3.f32` | 5.367 ns | 5.246 ns | 1.023x | Faster |
| `bench.matvecRect.MatView.4x8x3.f64` | 5.574 ns | 3.341 ns | 1.668x | Faster |
| `bench.matvecRect.MatView.6x12x8.f32` | 11.369 ns | 11.539 ns | 0.985x | Slower |
| `bench.matvecRect.MatView.6x12x8.f64` | 13.518 ns | 5.479 ns | 2.467x | Faster |
| `bench.max.slice.1.f32` | 5.032 ns | 4.947 ns | 1.017x | Not significant |
| `bench.max.slice.1.f64` | 4.518 ns | 4.949 ns | 0.913x | Slower |
| `bench.max.slice.1003.f32` | 398.967 ns | 55.255 ns | 7.221x | Faster |
| `bench.max.slice.1003.f64` | 391.016 ns | 86.066 ns | 4.543x | Faster |
| `bench.max.slice.1048576.f32` | 437.020 µs | 55.935 µs | 7.813x | Faster |
| `bench.max.slice.1048576.f64` | 445.396 µs | 102.807 µs | 4.332x | Faster |
| `bench.max.slice.16.f32` | 7.048 ns | 6.676 ns | 1.056x | Faster |
| `bench.max.slice.16.f64` | 7.049 ns | 6.884 ns | 1.024x | Faster |
| `bench.max.slice.257.f32` | 86.447 ns | 17.904 ns | 4.828x | Faster |
| `bench.max.slice.257.f64` | 83.910 ns | 26.283 ns | 3.193x | Faster |
| `bench.max.slice.3.f32` | 5.597 ns | 5.400 ns | 1.037x | Faster |
| `bench.max.slice.3.f64` | 5.242 ns | 6.098 ns | 0.860x | Slower |
| `bench.max.slice.31.f32` | 8.366 ns | 7.112 ns | 1.176x | Faster |
| `bench.max.slice.31.f64` | 8.050 ns | 7.534 ns | 1.069x | Faster |
| `bench.max.slice.4096.f32` | 1.650 µs | 217.637 ns | 7.580x | Faster |
| `bench.max.slice.4096.f64` | 1.693 µs | 404.717 ns | 4.182x | Faster |
| `bench.max.slice.64.f32` | 15.955 ns | 8.975 ns | 1.778x | Faster |
| `bench.max.slice.64.f64` | 16.335 ns | 9.981 ns | 1.637x | Faster |
| `bench.max.slice.65537.f32` | 26.931 µs | 3.377 µs | 7.975x | Faster |
| `bench.max.slice.65537.f64` | 27.437 µs | 6.633 µs | 4.136x | Faster |
| `bench.max.slice.7.f32` | 6.011 ns | 5.882 ns | 1.022x | Faster |
| `bench.max.slice.7.f64` | 6.011 ns | 6.453 ns | 0.932x | Slower |
| `bench.maxAbs.slice.3.f32` | 9.430 ns | 10.110 ns | 0.933x | Slower |
| `bench.maxAbs.slice.3.f64` | 9.674 ns | 10.076 ns | 0.960x | Slower |
| `bench.maxAbs.slice.33.f32` | 12.672 ns | 12.703 ns | 0.998x | Not significant |
| `bench.maxAbs.slice.33.f64` | 12.903 ns | 11.580 ns | 1.114x | Faster |
| `bench.maxAbs.slice.4096.f32` | 1.626 µs | 506.091 ns | 3.213x | Faster |
| `bench.maxAbs.slice.4096.f64` | 1.629 µs | 1.011 µs | 1.610x | Faster |
| `bench.maxAbs.slice.65537.f32` | 26.153 µs | 8.310 µs | 3.147x | Faster |
| `bench.maxAbs.slice.65537.f64` | 26.134 µs | 16.537 µs | 1.580x | Faster |
| `bench.mean.slice.3.f32` | 1.624 ns | 1.909 ns | 0.851x | Slower |
| `bench.mean.slice.3.f64` | 1.537 ns | 2.105 ns | 0.730x | Slower |
| `bench.mean.slice.33.f32` | 5.552 ns | 2.695 ns | 2.060x | Faster |
| `bench.mean.slice.33.f64` | 5.799 ns | 2.399 ns | 2.417x | Faster |
| `bench.mean.slice.4096.f32` | 2.542 µs | 283.773 ns | 8.958x | Faster |
| `bench.mean.slice.4096.f64` | 2.414 µs | 592.576 ns | 4.073x | Faster |
| `bench.mean.slice.65537.f32` | 39.190 µs | 5.120 µs | 7.654x | Faster |
| `bench.mean.slice.65537.f64` | 39.133 µs | 9.784 µs | 4.000x | Faster |
| `bench.min.slice.3.f32` | 3.768 ns | 3.125 ns | 1.206x | Faster |
| `bench.min.slice.3.f64` | 3.442 ns | 3.352 ns | 1.027x | Faster |
| `bench.min.slice.33.f32` | 6.765 ns | 4.768 ns | 1.419x | Faster |
| `bench.min.slice.33.f64` | 6.621 ns | 5.328 ns | 1.243x | Faster |
| `bench.min.slice.4096.f32` | 1.687 µs | 214.866 ns | 7.850x | Faster |
| `bench.min.slice.4096.f64` | 1.612 µs | 370.513 ns | 4.351x | Faster |
| `bench.min.slice.65537.f32` | 26.738 µs | 3.366 µs | 7.942x | Faster |
| `bench.min.slice.65537.f64` | 26.174 µs | 6.218 µs | 4.209x | Faster |
| `bench.mul.slice.1.f32` | 14.093 ns | 14.522 ns | 0.970x | Slower |
| `bench.mul.slice.1.f64` | 13.681 ns | 15.215 ns | 0.899x | Slower |
| `bench.mul.slice.1003.f32` | 226.507 ns | 39.549 ns | 5.727x | Faster |
| `bench.mul.slice.1003.f64` | 216.661 ns | 69.017 ns | 3.139x | Faster |
| `bench.mul.slice.1048576.f32` | 280.299 µs | 155.950 µs | 1.797x | Faster |
| `bench.mul.slice.1048576.f64` | 635.223 µs | 452.167 µs | 1.405x | Faster |
| `bench.mul.slice.16.f32` | 15.547 ns | 15.498 ns | 1.003x | Faster |
| `bench.mul.slice.16.f64` | 15.536 ns | 15.522 ns | 1.001x | Not significant |
| `bench.mul.slice.257.f32` | 67.262 ns | 19.940 ns | 3.373x | Faster |
| `bench.mul.slice.257.f64` | 64.636 ns | 27.306 ns | 2.367x | Faster |
| `bench.mul.slice.3.f32` | 14.718 ns | 14.518 ns | 1.014x | Not significant |
| `bench.mul.slice.3.f64` | 14.975 ns | 16.300 ns | 0.919x | Slower |
| `bench.mul.slice.31.f32` | 18.667 ns | 16.996 ns | 1.098x | Faster |
| `bench.mul.slice.31.f64` | 18.955 ns | 16.383 ns | 1.157x | Faster |
| `bench.mul.slice.4096.f32` | 938.649 ns | 328.854 ns | 2.854x | Faster |
| `bench.mul.slice.4096.f64` | 1.027 µs | 685.986 ns | 1.497x | Faster |
| `bench.mul.slice.64.f32` | 25.275 ns | 15.505 ns | 1.630x | Faster |
| `bench.mul.slice.64.f64` | 25.732 ns | 16.718 ns | 1.539x | Faster |
| `bench.mul.slice.65537.f32` | 14.976 µs | 5.502 µs | 2.722x | Faster |
| `bench.mul.slice.65537.f64` | 17.752 µs | 14.434 µs | 1.230x | Faster |
| `bench.mul.slice.7.f32` | 15.625 ns | 16.101 ns | 0.970x | Not significant |
| `bench.mul.slice.7.f64` | 15.340 ns | 15.591 ns | 0.984x | Slower |
| `bench.mulMatrix.MatView.128.f32` | 3.853 µs | 1.311 µs | 2.939x | Faster |
| `bench.mulMatrix.MatView.128.f64` | 3.961 µs | 2.491 µs | 1.590x | Faster |
| `bench.mulMatrix.MatView.3.f32` | 7.353 ns | 6.586 ns | 1.116x | Faster |
| `bench.mulMatrix.MatView.3.f64` | 7.154 ns | 6.669 ns | 1.073x | Faster |
| `bench.mulMatrix.MatView.33.f32` | 237.185 ns | 37.141 ns | 6.386x | Faster |
| `bench.mulMatrix.MatView.33.f64` | 244.265 ns | 67.834 ns | 3.601x | Faster |
| `bench.mulMatrix.MatView.512.f32` | 63.020 µs | 25.086 µs | 2.512x | Faster |
| `bench.mulMatrix.MatView.512.f64` | 68.709 µs | 50.998 µs | 1.347x | Faster |
| `bench.normL1.slice.3.f32` | 5.539 ns | 5.389 ns | 1.028x | Faster |
| `bench.normL1.slice.3.f64` | 6.019 ns | 5.256 ns | 1.145x | Faster |
| `bench.normL1.slice.33.f32` | 10.916 ns | 6.200 ns | 1.761x | Faster |
| `bench.normL1.slice.33.f64` | 11.546 ns | 5.917 ns | 1.951x | Faster |
| `bench.normL1.slice.4096.f32` | 2.501 µs | 284.897 ns | 8.779x | Faster |
| `bench.normL1.slice.4096.f64` | 2.431 µs | 585.615 ns | 4.152x | Faster |
| `bench.normL1.slice.65537.f32` | 41.534 µs | 4.950 µs | 8.391x | Faster |
| `bench.normL1.slice.65537.f64` | 39.186 µs | 9.796 µs | 4.000x | Faster |
| `bench.normL2.Vec.12.f32` | 6.039 ns | 5.962 ns | 1.013x | Faster |
| `bench.normL2.Vec.12.f64` | 6.497 ns | 5.091 ns | 1.276x | Faster |
| `bench.normL2.Vec.16.f32` | 7.264 ns | 5.066 ns | 1.434x | Faster |
| `bench.normL2.Vec.16.f64` | 7.756 ns | 5.073 ns | 1.529x | Faster |
| `bench.normL2.Vec.2.f32` | 4.492 ns | 4.591 ns | 0.978x | Slower |
| `bench.normL2.Vec.2.f64` | 4.560 ns | 4.578 ns | 0.996x | Slower |
| `bench.normL2.Vec.3.f32` | 4.579 ns | 4.602 ns | 0.995x | Slower |
| `bench.normL2.Vec.3.f64` | 4.607 ns | 4.586 ns | 1.005x | Not significant |
| `bench.normL2.Vec.4.f32` | 4.797 ns | 4.791 ns | 1.001x | Faster |
| `bench.normL2.Vec.4.f64` | 4.777 ns | 4.598 ns | 1.039x | Faster |
| `bench.normL2.Vec.6.f32` | 4.989 ns | 5.210 ns | 0.958x | Slower |
| `bench.normL2.Vec.6.f64` | 5.211 ns | 4.794 ns | 1.087x | Faster |
| `bench.normL2.Vec.8.f32` | 5.189 ns | 4.803 ns | 1.080x | Faster |
| `bench.normL2.Vec.8.f64` | 5.416 ns | 4.818 ns | 1.124x | Faster |
| `bench.normL2.slice.3.f32` | 6.814 ns | 7.049 ns | 0.967x | Slower |
| `bench.normL2.slice.3.f64` | 6.887 ns | 7.065 ns | 0.975x | Not significant |
| `bench.normL2.slice.33.f32` | 14.968 ns | 8.085 ns | 1.851x | Faster |
| `bench.normL2.slice.33.f64` | 16.337 ns | 8.289 ns | 1.971x | Faster |
| `bench.normL2.slice.4096.f32` | 2.548 µs | 289.827 ns | 8.791x | Faster |
| `bench.normL2.slice.4096.f64` | 2.528 µs | 594.482 ns | 4.253x | Faster |
| `bench.normL2.slice.65537.f32` | 41.241 µs | 4.880 µs | 8.450x | Faster |
| `bench.normL2.slice.65537.f64` | 39.240 µs | 9.812 µs | 3.999x | Faster |
| `bench.normL2Square.slice.3.f32` | 7.920 ns | 7.797 ns | 1.016x | Faster |
| `bench.normL2Square.slice.3.f64` | 8.127 ns | 8.078 ns | 1.006x | Not significant |
| `bench.normL2Square.slice.33.f32` | 12.987 ns | 8.266 ns | 1.571x | Faster |
| `bench.normL2Square.slice.33.f64` | 13.349 ns | 7.871 ns | 1.696x | Faster |
| `bench.normL2Square.slice.4096.f32` | 2.544 µs | 304.464 ns | 8.356x | Faster |
| `bench.normL2Square.slice.4096.f64` | 2.434 µs | 592.411 ns | 4.109x | Faster |
| `bench.normL2Square.slice.65537.f32` | 40.976 µs | 4.881 µs | 8.395x | Faster |
| `bench.normL2Square.slice.65537.f64` | 39.153 µs | 10.383 µs | 3.771x | Faster |
| `bench.outer.Mat.12x12.f32` | 16.453 ns | 15.789 ns | 1.042x | Faster |
| `bench.outer.Mat.12x12.f64` | 26.984 ns | 22.233 ns | 1.214x | Faster |
| `bench.outer.Mat.3x3.f32` | 9.279 ns | 9.685 ns | 0.958x | Slower |
| `bench.outer.Mat.3x3.f64` | 9.487 ns | 9.330 ns | 1.017x | Faster |
| `bench.outer.Mat.6x6.f32` | 10.915 ns | 14.579 ns | 0.749x | Slower |
| `bench.outer.Mat.6x6.f64` | 15.354 ns | 15.599 ns | 0.984x | Slower |
| `bench.outer.MatView.128.f32` | 3.778 µs | 459.564 ns | 8.221x | Faster |
| `bench.outer.MatView.128.f64` | 3.615 µs | 876.701 ns | 4.124x | Faster |
| `bench.outer.MatView.12x12.f32` | 43.999 ns | 40.328 ns | 1.091x | Faster |
| `bench.outer.MatView.12x12.f64` | 45.472 ns | 32.961 ns | 1.380x | Faster |
| `bench.outer.MatView.3.f32` | 20.975 ns | 18.223 ns | 1.151x | Faster |
| `bench.outer.MatView.3.f64` | 19.901 ns | 18.147 ns | 1.097x | Faster |
| `bench.outer.MatView.33.f32` | 246.454 ns | 80.816 ns | 3.050x | Faster |
| `bench.outer.MatView.33.f64` | 246.434 ns | 93.774 ns | 2.628x | Faster |
| `bench.outer.MatView.3x3.f32` | 19.995 ns | 18.461 ns | 1.083x | Faster |
| `bench.outer.MatView.3x3.f64` | 20.292 ns | 18.242 ns | 1.112x | Faster |
| `bench.outer.MatView.512.f32` | 61.427 µs | 8.700 µs | 7.061x | Faster |
| `bench.outer.MatView.512.f64` | 58.251 µs | 18.611 µs | 3.130x | Faster |
| `bench.outer.MatView.6x6.f32` | 27.479 ns | 20.255 ns | 1.357x | Faster |
| `bench.outer.MatView.6x6.f64` | 27.868 ns | 24.015 ns | 1.160x | Faster |
| `bench.outerAdd.Mat.12.f32` | 17.025 ns | 20.087 ns | 0.848x | Slower |
| `bench.outerAdd.Mat.12.f64` | 29.326 ns | 26.112 ns | 1.123x | Faster |
| `bench.outerAdd.Mat.2.f32` | 10.683 ns | 10.344 ns | 1.033x | Faster |
| `bench.outerAdd.Mat.2.f64` | 10.883 ns | 10.104 ns | 1.077x | Faster |
| `bench.outerAdd.Mat.3.f32` | 11.503 ns | 12.303 ns | 0.935x | Slower |
| `bench.outerAdd.Mat.3.f64` | 12.028 ns | 13.953 ns | 0.862x | Slower |
| `bench.outerAdd.Mat.4.f32` | 13.475 ns | 13.469 ns | 1.000x | Not significant |
| `bench.outerAdd.Mat.4.f64` | 14.610 ns | 10.748 ns | 1.359x | Faster |
| `bench.outerAdd.Mat.6.f32` | 14.665 ns | 15.182 ns | 0.966x | Slower |
| `bench.outerAdd.Mat.6.f64` | 15.924 ns | 15.201 ns | 1.048x | Faster |
| `bench.outerAdd.Mat.8.f32` | 12.022 ns | 15.203 ns | 0.791x | Slower |
| `bench.outerAdd.Mat.8.f64` | 15.687 ns | 22.963 ns | 0.683x | Slower |
| `bench.outerAdd.MatView.12.f32` | 61.887 ns | 48.320 ns | 1.281x | Faster |
| `bench.outerAdd.MatView.12.f64` | 65.562 ns | 38.462 ns | 1.705x | Faster |
| `bench.outerAdd.MatView.128.f32` | 6.353 µs | 1.380 µs | 4.604x | Faster |
| `bench.outerAdd.MatView.128.f64` | 6.990 µs | 2.681 µs | 2.607x | Faster |
| `bench.outerAdd.MatView.2.f32` | 21.622 ns | 20.742 ns | 1.042x | Faster |
| `bench.outerAdd.MatView.2.f64` | 21.363 ns | 20.885 ns | 1.023x | Faster |
| `bench.outerAdd.MatView.3.f32` | 23.111 ns | 21.144 ns | 1.093x | Faster |
| `bench.outerAdd.MatView.3.f64` | 25.966 ns | 21.379 ns | 1.215x | Faster |
| `bench.outerAdd.MatView.33.f32` | 392.469 ns | 116.455 ns | 3.370x | Faster |
| `bench.outerAdd.MatView.33.f64` | 408.346 ns | 162.968 ns | 2.506x | Faster |
| `bench.outerAdd.MatView.4.f32` | 25.632 ns | 21.352 ns | 1.200x | Faster |
| `bench.outerAdd.MatView.4.f64` | 28.325 ns | 23.636 ns | 1.198x | Faster |
| `bench.outerAdd.MatView.512.f32` | 105.367 µs | 27.158 µs | 3.880x | Faster |
| `bench.outerAdd.MatView.512.f64` | 121.209 µs | 55.002 µs | 2.204x | Faster |
| `bench.outerAdd.MatView.6.f32` | 31.302 ns | 25.650 ns | 1.220x | Faster |
| `bench.outerAdd.MatView.6.f64` | 37.688 ns | 27.988 ns | 1.347x | Faster |
| `bench.outerAdd.MatView.8.f32` | 35.036 ns | 27.224 ns | 1.287x | Faster |
| `bench.outerAdd.MatView.8.f64` | 36.298 ns | 29.244 ns | 1.241x | Faster |
| `bench.permute.slice.3.f32` | 20.367 ns | 20.229 ns | 1.007x | Not significant |
| `bench.permute.slice.3.f64` | 19.970 ns | 21.073 ns | 0.948x | Slower |
| `bench.permute.slice.33.f32` | 22.596 ns | 22.364 ns | 1.010x | Not significant |
| `bench.permute.slice.33.f64` | 21.309 ns | 23.256 ns | 0.916x | Slower |
| `bench.permute.slice.4096.f32` | 1.062 µs | 1.045 µs | 1.016x | Faster |
| `bench.permute.slice.4096.f64` | 1.110 µs | 1.094 µs | 1.015x | Faster |
| `bench.permute.slice.65537.f32` | 33.631 µs | 32.935 µs | 1.021x | Faster |
| `bench.permute.slice.65537.f64` | 37.861 µs | 36.635 µs | 1.033x | Faster |
| `bench.rowops.Mat.12.f32` | 19.699 ns | 21.686 ns | 0.908x | Slower |
| `bench.rowops.Mat.12.f64` | 32.427 ns | 24.064 ns | 1.348x | Faster |
| `bench.rowops.Mat.2.f32` | 14.717 ns | 14.303 ns | 1.029x | Faster |
| `bench.rowops.Mat.2.f64` | 14.646 ns | 14.305 ns | 1.024x | Faster |
| `bench.rowops.Mat.3.f32` | 14.718 ns | 14.927 ns | 0.986x | Slower |
| `bench.rowops.Mat.3.f64` | 14.686 ns | 14.520 ns | 1.011x | Not significant |
| `bench.rowops.Mat.4.f32` | 14.347 ns | 14.321 ns | 1.002x | Not significant |
| `bench.rowops.Mat.4.f64` | 14.971 ns | 13.707 ns | 1.092x | Faster |
| `bench.rowops.Mat.6.f32` | 16.484 ns | 16.196 ns | 1.018x | Not significant |
| `bench.rowops.Mat.6.f64` | 18.137 ns | 17.274 ns | 1.050x | Faster |
| `bench.rowops.Mat.8.f32` | 14.512 ns | 15.755 ns | 0.921x | Slower |
| `bench.rowops.Mat.8.f64` | 18.271 ns | 23.118 ns | 0.790x | Slower |
| `bench.rowops.MatView.12.f32` | 25.203 ns | 24.499 ns | 1.029x | Faster |
| `bench.rowops.MatView.12.f64` | 25.917 ns | 25.974 ns | 0.998x | Not significant |
| `bench.rowops.MatView.2.f32` | 23.436 ns | 22.546 ns | 1.039x | Faster |
| `bench.rowops.MatView.2.f64` | 22.086 ns | 22.395 ns | 0.986x | Slower |
| `bench.rowops.MatView.3.f32` | 23.630 ns | 23.342 ns | 1.012x | Faster |
| `bench.rowops.MatView.3.f64` | 24.254 ns | 22.997 ns | 1.055x | Faster |
| `bench.rowops.MatView.4.f32` | 24.643 ns | 23.275 ns | 1.059x | Faster |
| `bench.rowops.MatView.4.f64` | 24.400 ns | 22.331 ns | 1.093x | Faster |
| `bench.rowops.MatView.6.f32` | 25.086 ns | 23.686 ns | 1.059x | Faster |
| `bench.rowops.MatView.6.f64` | 25.005 ns | 24.083 ns | 1.038x | Faster |
| `bench.rowops.MatView.8.f32` | 24.311 ns | 23.205 ns | 1.048x | Faster |
| `bench.rowops.MatView.8.f64` | 24.330 ns | 24.279 ns | 1.002x | Faster |
| `bench.rowopsRect.Mat.12x6x3.f32` | 6.171 ns | 4.931 ns | 1.252x | Faster |
| `bench.rowopsRect.Mat.12x6x3.f64` | 12.986 ns | 12.153 ns | 1.069x | Faster |
| `bench.rowopsRect.Mat.2x3x4.f32` | 9.194 ns | 9.489 ns | 0.969x | Slower |
| `bench.rowopsRect.Mat.2x3x4.f64` | 3.037 ns | 2.954 ns | 1.028x | Faster |
| `bench.rowopsRect.Mat.3x2x3.f32` | 2.797 ns | 2.703 ns | 1.035x | Faster |
| `bench.rowopsRect.Mat.3x2x3.f64` | 3.044 ns | 2.790 ns | 1.091x | Faster |
| `bench.rowopsRect.Mat.4x8x3.f32` | 4.009 ns | 3.078 ns | 1.303x | Faster |
| `bench.rowopsRect.Mat.4x8x3.f64` | 6.973 ns | 9.644 ns | 0.723x | Slower |
| `bench.rowopsRect.Mat.6x12x8.f32` | 9.494 ns | 7.902 ns | 1.201x | Faster |
| `bench.rowopsRect.Mat.6x12x8.f64` | 16.298 ns | 12.120 ns | 1.345x | Faster |
| `bench.rowopsRect.MatView.12x6x3.f32` | 5.861 ns | 4.921 ns | 1.191x | Faster |
| `bench.rowopsRect.MatView.12x6x3.f64` | 11.888 ns | 12.188 ns | 0.975x | Slower |
| `bench.rowopsRect.MatView.2x3x4.f32` | 9.359 ns | 9.406 ns | 0.995x | Not significant |
| `bench.rowopsRect.MatView.2x3x4.f64` | 2.986 ns | 2.798 ns | 1.067x | Faster |
| `bench.rowopsRect.MatView.3x2x3.f32` | 2.362 ns | 2.698 ns | 0.876x | Slower |
| `bench.rowopsRect.MatView.3x2x3.f64` | 2.782 ns | 2.786 ns | 0.998x | Slower |
| `bench.rowopsRect.MatView.4x8x3.f32` | 3.915 ns | 3.195 ns | 1.225x | Faster |
| `bench.rowopsRect.MatView.4x8x3.f64` | 4.232 ns | 9.591 ns | 0.441x | Slower |
| `bench.rowopsRect.MatView.6x12x8.f32` | 9.059 ns | 8.401 ns | 1.078x | Faster |
| `bench.rowopsRect.MatView.6x12x8.f64` | 12.838 ns | 12.403 ns | 1.035x | Faster |
| `bench.scale.slice.3.f32` | 16.831 ns | 18.032 ns | 0.933x | Slower |
| `bench.scale.slice.3.f64` | 17.240 ns | 18.327 ns | 0.941x | Slower |
| `bench.scale.slice.33.f32` | 17.997 ns | 18.244 ns | 0.986x | Not significant |
| `bench.scale.slice.33.f64` | 19.304 ns | 17.714 ns | 1.090x | Faster |
| `bench.scale.slice.4096.f32` | 847.434 ns | 126.860 ns | 6.680x | Faster |
| `bench.scale.slice.4096.f64` | 857.779 ns | 422.531 ns | 2.030x | Faster |
| `bench.scale.slice.65537.f32` | 13.456 µs | 3.407 µs | 3.949x | Faster |
| `bench.scale.slice.65537.f64` | 13.612 µs | 8.041 µs | 1.693x | Faster |
| `bench.scaleMatrix.MatView.128.f32` | 3.504 µs | 886.292 ns | 3.954x | Faster |
| `bench.scaleMatrix.MatView.128.f64` | 3.372 µs | 1.697 µs | 1.988x | Faster |
| `bench.scaleMatrix.MatView.3.f32` | 7.314 ns | 6.644 ns | 1.101x | Faster |
| `bench.scaleMatrix.MatView.3.f64` | 6.890 ns | 6.840 ns | 1.007x | Faster |
| `bench.scaleMatrix.MatView.33.f32` | 233.231 ns | 30.143 ns | 7.737x | Faster |
| `bench.scaleMatrix.MatView.33.f64` | 223.427 ns | 57.659 ns | 3.875x | Faster |
| `bench.scaleMatrix.MatView.512.f32` | 57.255 µs | 17.199 µs | 3.329x | Faster |
| `bench.scaleMatrix.MatView.512.f64` | 54.910 µs | 34.695 µs | 1.583x | Faster |
| `bench.scaleRow.MatView.128.f32` | 919.628 ns | 900.178 ns | 1.022x | Faster |
| `bench.scaleRow.MatView.128.f64` | 1.774 µs | 1.691 µs | 1.049x | Faster |
| `bench.scaleRow.MatView.3.f32` | 16.561 ns | 15.651 ns | 1.058x | Faster |
| `bench.scaleRow.MatView.3.f64` | 16.723 ns | 15.647 ns | 1.069x | Faster |
| `bench.scaleRow.MatView.33.f32` | 41.533 ns | 35.334 ns | 1.175x | Faster |
| `bench.scaleRow.MatView.33.f64` | 66.759 ns | 65.895 ns | 1.013x | Not significant |
| `bench.scaleRow.MatView.512.f32` | 17.253 µs | 17.058 µs | 1.011x | Not significant |
| `bench.scaleRow.MatView.512.f64` | 32.721 µs | 34.860 µs | 0.939x | Slower |
| `bench.stream.NDArray.256.f32` | 118.533 ns | 16.854 ns | 7.033x | Faster |
| `bench.stream.NDArray.256.f64` | 119.325 ns | 24.181 ns | 4.935x | Faster |
| `bench.stream.NDArray.2x4x8x8x8.f32` | 2.408 µs | 283.070 ns | 8.508x | Faster |
| `bench.stream.NDArray.2x4x8x8x8.f64` | 2.412 µs | 617.676 ns | 3.905x | Faster |
| `bench.stream.NDArray.32x32.f32` | 576.286 ns | 54.674 ns | 10.540x | Faster |
| `bench.stream.NDArray.32x32.f64` | 575.840 ns | 122.606 ns | 4.697x | Faster |
| `bench.stream.NDArray.4x8x8x4.f32` | 600.936 ns | 50.248 ns | 11.959x | Faster |
| `bench.stream.NDArray.4x8x8x4.f64` | 576.819 ns | 129.894 ns | 4.441x | Faster |
| `bench.stream.NDArray.4x8x8x8.f32` | 1.186 µs | 133.975 ns | 8.851x | Faster |
| `bench.stream.NDArray.4x8x8x8.f64` | 1.200 µs | 293.494 ns | 4.089x | Faster |
| `bench.stream.NDArray.8x8x16.f32` | 589.954 ns | 50.528 ns | 11.676x | Faster |
| `bench.stream.NDArray.8x8x16.f64` | 605.655 ns | 123.567 ns | 4.901x | Faster |
| `bench.stream.NDArray.8x8x8.f32` | 270.711 ns | 27.397 ns | 9.881x | Faster |
| `bench.stream.NDArray.8x8x8.f64` | 271.491 ns | 45.585 ns | 5.956x | Faster |
| `bench.sub.slice.3.f32` | 13.321 ns | 14.304 ns | 0.931x | Slower |
| `bench.sub.slice.3.f64` | 13.711 ns | 14.123 ns | 0.971x | Slower |
| `bench.sub.slice.33.f32` | 17.880 ns | 14.094 ns | 1.269x | Faster |
| `bench.sub.slice.33.f64` | 17.875 ns | 14.303 ns | 1.250x | Faster |
| `bench.sub.slice.4096.f32` | 946.274 ns | 313.228 ns | 3.021x | Faster |
| `bench.sub.slice.4096.f64` | 998.035 ns | 642.506 ns | 1.553x | Faster |
| `bench.sub.slice.65537.f32` | 15.617 µs | 5.605 µs | 2.786x | Faster |
| `bench.sub.slice.65537.f64` | 17.214 µs | 12.056 µs | 1.428x | Faster |
| `bench.subMatrix.MatView.128.f32` | 3.814 µs | 1.309 µs | 2.913x | Faster |
| `bench.subMatrix.MatView.128.f64` | 4.053 µs | 2.487 µs | 1.630x | Faster |
| `bench.subMatrix.MatView.3.f32` | 5.952 ns | 4.606 ns | 1.292x | Faster |
| `bench.subMatrix.MatView.3.f64` | 5.778 ns | 4.800 ns | 1.204x | Faster |
| `bench.subMatrix.MatView.33.f32` | 234.766 ns | 34.534 ns | 6.798x | Faster |
| `bench.subMatrix.MatView.33.f64` | 240.904 ns | 68.115 ns | 3.537x | Faster |
| `bench.subMatrix.MatView.512.f32` | 67.610 µs | 24.340 µs | 2.778x | Faster |
| `bench.subMatrix.MatView.512.f64` | 66.150 µs | 50.791 µs | 1.302x | Faster |
| `bench.sum.slice.1.f32` | 1.926 ns | 1.726 ns | 1.116x | Faster |
| `bench.sum.slice.1.f64` | 1.555 ns | 1.721 ns | 0.903x | Slower |
| `bench.sum.slice.1003.f32` | 582.626 ns | 50.262 ns | 11.592x | Faster |
| `bench.sum.slice.1003.f64` | 571.503 ns | 128.341 ns | 4.453x | Faster |
| `bench.sum.slice.1048576.f32` | 656.781 µs | 84.393 µs | 7.782x | Faster |
| `bench.sum.slice.1048576.f64` | 662.332 µs | 159.595 µs | 4.150x | Faster |
| `bench.sum.slice.16.f32` | 2.757 ns | 2.444 ns | 1.128x | Faster |
| `bench.sum.slice.16.f64` | 2.487 ns | 2.511 ns | 0.990x | Not significant |
| `bench.sum.slice.257.f32` | 124.999 ns | 9.115 ns | 13.714x | Faster |
| `bench.sum.slice.257.f64` | 122.379 ns | 19.150 ns | 6.391x | Faster |
| `bench.sum.slice.3.f32` | 2.269 ns | 2.154 ns | 1.053x | Faster |
| `bench.sum.slice.3.f64` | 1.956 ns | 2.322 ns | 0.842x | Slower |
| `bench.sum.slice.31.f32` | 5.362 ns | 4.333 ns | 1.237x | Faster |
| `bench.sum.slice.31.f64` | 5.323 ns | 3.811 ns | 1.397x | Faster |
| `bench.sum.slice.4096.f32` | 2.406 µs | 293.073 ns | 8.211x | Faster |
| `bench.sum.slice.4096.f64` | 2.539 µs | 626.555 ns | 4.053x | Faster |
| `bench.sum.slice.64.f32` | 14.710 ns | 2.814 ns | 5.228x | Faster |
| `bench.sum.slice.64.f64` | 14.663 ns | 3.253 ns | 4.507x | Faster |
| `bench.sum.slice.65537.f32` | 39.313 µs | 4.868 µs | 8.075x | Faster |
| `bench.sum.slice.65537.f64` | 40.978 µs | 10.403 µs | 3.939x | Faster |
| `bench.sum.slice.7.f32` | 3.071 ns | 2.904 ns | 1.058x | Faster |
| `bench.sum.slice.7.f64` | 2.841 ns | 2.988 ns | 0.951x | Slower |
| `bench.trace.MatView.128.f32` | 64.085 ns | 30.693 ns | 2.088x | Faster |
| `bench.trace.MatView.128.f64` | 61.030 ns | 31.996 ns | 1.907x | Faster |
| `bench.trace.MatView.3.f32` | 13.525 ns | 13.271 ns | 1.019x | Not significant |
| `bench.trace.MatView.3.f64` | 13.333 ns | 12.652 ns | 1.054x | Faster |
| `bench.trace.MatView.33.f32` | 16.902 ns | 15.546 ns | 1.087x | Faster |
| `bench.trace.MatView.33.f64` | 16.948 ns | 14.718 ns | 1.152x | Faster |
| `bench.trace.MatView.512.f32` | 311.508 ns | 145.313 ns | 2.144x | Faster |
| `bench.trace.MatView.512.f64` | 307.504 ns | 194.370 ns | 1.582x | Faster |
| `bench.transpose.Mat.12.f32` | 33.277 ns | 35.439 ns | 0.939x | Slower |
| `bench.transpose.Mat.12.f64` | 71.731 ns | 35.136 ns | 2.042x | Faster |
| `bench.transpose.Mat.2.f32` | 11.640 ns | 11.351 ns | 1.025x | Faster |
| `bench.transpose.Mat.2.f64` | 11.506 ns | 11.346 ns | 1.014x | Faster |
| `bench.transpose.Mat.3.f32` | 11.286 ns | 11.947 ns | 0.945x | Slower |
| `bench.transpose.Mat.3.f64` | 11.613 ns | 11.547 ns | 1.006x | Not significant |
| `bench.transpose.Mat.4.f32` | 11.713 ns | 11.768 ns | 0.995x | Not significant |
| `bench.transpose.Mat.4.f64` | 12.390 ns | 11.742 ns | 1.055x | Faster |
| `bench.transpose.Mat.6.f32` | 13.471 ns | 12.413 ns | 1.085x | Faster |
| `bench.transpose.Mat.6.f64` | 20.527 ns | 12.853 ns | 1.597x | Faster |
| `bench.transpose.Mat.8.f32` | 13.685 ns | 17.531 ns | 0.781x | Slower |
| `bench.transpose.Mat.8.f64` | 26.831 ns | 26.591 ns | 1.009x | Faster |
| `bench.transpose.MatView.1024.f32` | 8.397 ms | 752.611 µs | 11.157x | Faster |
| `bench.transpose.MatView.1024.f64` | 7.754 ms | 1.571 ms | 4.936x | Faster |
| `bench.transpose.MatView.12.f32` | 42.788 ns | 36.789 ns | 1.163x | Faster |
| `bench.transpose.MatView.12.f64` | 51.443 ns | 37.953 ns | 1.355x | Faster |
| `bench.transpose.MatView.127.f32` | 3.409 µs | 1.485 µs | 2.297x | Faster |
| `bench.transpose.MatView.127.f64` | 3.542 µs | 2.228 µs | 1.590x | Faster |
| `bench.transpose.MatView.128.f32` | 15.243 µs | 1.367 µs | 11.149x | Faster |
| `bench.transpose.MatView.128.f64` | 21.876 µs | 5.340 µs | 4.096x | Faster |
| `bench.transpose.MatView.16.f32` | 64.044 ns | 38.728 ns | 1.654x | Faster |
| `bench.transpose.MatView.16.f64` | 62.004 ns | 46.359 ns | 1.337x | Faster |
| `bench.transpose.MatView.2.f32` | 20.934 ns | 22.819 ns | 0.917x | Slower |
| `bench.transpose.MatView.2.f64` | 21.526 ns | 22.184 ns | 0.970x | Slower |
| `bench.transpose.MatView.256.f32` | 101.422 µs | 8.115 µs | 12.498x | Faster |
| `bench.transpose.MatView.256.f64` | 183.582 µs | 41.704 µs | 4.402x | Faster |
| `bench.transpose.MatView.3.f32` | 22.594 ns | 24.474 ns | 0.923x | Slower |
| `bench.transpose.MatView.3.f64` | 24.885 ns | 23.632 ns | 1.053x | Faster |
| `bench.transpose.MatView.32.f32` | 228.181 ns | 90.849 ns | 2.512x | Faster |
| `bench.transpose.MatView.32.f64` | 226.659 ns | 133.884 ns | 1.693x | Faster |
| `bench.transpose.MatView.4.f32` | 24.249 ns | 26.332 ns | 0.921x | Slower |
| `bench.transpose.MatView.4.f64` | 28.251 ns | 22.727 ns | 1.243x | Faster |
| `bench.transpose.MatView.512.f32` | 837.052 µs | 94.269 µs | 8.879x | Faster |
| `bench.transpose.MatView.512.f64` | 1.989 ms | 388.836 µs | 5.114x | Faster |
| `bench.transpose.MatView.6.f32` | 29.599 ns | 31.927 ns | 0.927x | Slower |
| `bench.transpose.MatView.6.f64` | 36.635 ns | 28.012 ns | 1.308x | Faster |
| `bench.transpose.MatView.64.f32` | 902.851 ns | 310.409 ns | 2.909x | Faster |
| `bench.transpose.MatView.64.f64` | 2.703 µs | 597.251 ns | 4.527x | Faster |
| `bench.transpose.MatView.8.f32` | 30.095 ns | 24.275 ns | 1.240x | Faster |
| `bench.transpose.MatView.8.f64` | 27.055 ns | 26.439 ns | 1.023x | Faster |
| `bench.transposeRect.Mat.12x6x3.f32` | 9.622 ns | 10.050 ns | 0.957x | Slower |
| `bench.transposeRect.Mat.12x6x3.f64` | 12.229 ns | 9.693 ns | 1.262x | Faster |
| `bench.transposeRect.Mat.2x3x4.f32` | 2.344 ns | 2.301 ns | 1.019x | Faster |
| `bench.transposeRect.Mat.2x3x4.f64` | 2.805 ns | 2.381 ns | 1.178x | Faster |
| `bench.transposeRect.Mat.3x2x3.f32` | 2.367 ns | 2.096 ns | 1.129x | Faster |
| `bench.transposeRect.Mat.3x2x3.f64` | 2.785 ns | 2.472 ns | 1.127x | Faster |
| `bench.transposeRect.Mat.4x8x3.f32` | 4.749 ns | 3.469 ns | 1.369x | Faster |
| `bench.transposeRect.Mat.4x8x3.f64` | 5.868 ns | 5.393 ns | 1.088x | Faster |
| `bench.transposeRect.Mat.6x12x8.f32` | 8.892 ns | 7.924 ns | 1.122x | Faster |
| `bench.transposeRect.Mat.6x12x8.f64` | 19.205 ns | 10.406 ns | 1.846x | Faster |
| `bench.transposeRect.MatView.12x6x3.f32` | 9.287 ns | 10.167 ns | 0.913x | Slower |
| `bench.transposeRect.MatView.12x6x3.f64` | 11.064 ns | 9.815 ns | 1.127x | Faster |
| `bench.transposeRect.MatView.2x3x4.f32` | 2.536 ns | 2.357 ns | 1.076x | Faster |
| `bench.transposeRect.MatView.2x3x4.f64` | 2.570 ns | 2.357 ns | 1.090x | Faster |
| `bench.transposeRect.MatView.3x2x3.f32` | 2.558 ns | 2.074 ns | 1.234x | Faster |
| `bench.transposeRect.MatView.3x2x3.f64` | 2.567 ns | 2.570 ns | 0.999x | Slower |
| `bench.transposeRect.MatView.4x8x3.f32` | 3.972 ns | 2.716 ns | 1.462x | Faster |
| `bench.transposeRect.MatView.4x8x3.f64` | 5.103 ns | 4.539 ns | 1.124x | Faster |
| `bench.transposeRect.MatView.6x12x8.f32` | 8.125 ns | 8.062 ns | 1.008x | Not significant |
| `bench.transposeRect.MatView.6x12x8.f64` | 15.437 ns | 10.501 ns | 1.470x | Faster |

## Data and reproduction

- Per-case CSV: `benchmarks/results/zig-simd-256.ranksum.csv` (machine-local, gitignored).
- Full statistical JSON: `benchmarks/results/zig-simd-256.ranksum.json` (machine-local, gitignored).
- Run benchmarks: `.venv/bin/python tools/run_simd_benchmarks.py --label-prefix zig-simd-256 --simd-bits 256 --samples 10 --target-ms 10 --include-slow`
- Generate report: `.venv/bin/python tools/analyze_simd_performance.py --prefix zig-simd-256 --bits 256`
