# 512-bit AVX-512 Zig SIMD Performance Report

Dataset: `zig-simd-512`, AMD Ryzen 7 8845HS w/ Radeon 780M Graphics, Zig 0.17.1; 1,114 workloads comparing scalar/auto-vectorised Zig against explicit 512-bit manual SIMD in wall-clock time per call (10 samples each).

Measured window (UTC, including traversal controls): 2026-12-22T15:04:19.940607+00:00 to 2026-12-22T15:12:50.590148+00:00. SciPy 1.18.1.

## Methodology

- Wall-clock time per operation (`elapsed_ns / repetitions`) measured with a native monotonic clock in Zig `ReleaseFast` (native CPU target, FP contraction disabled, compiler auto-vectorisation enabled). Manual width: 16 f32 / 8 f64 lanes. Allocation/JSON/setup excluded; dispatch, barriers and case-specific resets/copies included. No suspend detected.
- Two-sided Wilcoxon rank-sum / Mann-Whitney U test (exact U distribution, or exact permutation test for ties) with Benjamini-Hochberg FDR adjustment (`q_bh < 0.05`) across all 1,114 primary comparisons (58 matching-traversal controls adjusted separately).
- Significant cases are labelled `Faster` or `Slower` only when median wall-clock time and rank directions agree. `Speedup = auto median / manual median` (> 1 favours manual SIMD).

## Summary counts

| Significant faster | Not significant | Significant slower | Not faster |
|---:|---:|---:|---:|
| 619 | 121 | 374 | 495 |

Sensitivity to multiple-testing correction:

| Correction | Faster | Not significant | Slower |
|---|---:|---:|---:|
| Unadjusted p < 0.05 | 619 | 121 | 374 |
| BH q < 0.05 (primary) | 619 | 121 | 374 |
| BY q < 0.05 | 591 | 171 | 352 |

## Key findings

- **Size trend:** dimensions <= 16 have 301/760 significant wins and 347 slowdowns (median speedup 0.996x); dimensions > 16 have 318/354 wins and 27 slowdowns (median speedup 2.540x).
- **`dotBatch3`:** 2 faster / 0 not significant / 6 slower; median speedup 0.818x.
- **`lu`:** 45 faster / 10 not significant / 17 slower; median speedup 1.045x.
- **`cholesky`:** 21 faster / 5 not significant / 22 slower; median speedup 0.998x.
- **`luReuse`:** 15 faster / 12 not significant / 9 slower; median speedup 1.004x.
- **Million-element dot:** f32: 653.335 µs auto vs 63.977 µs manual (10.21x), f64: 671.153 µs auto vs 201.533 µs manual (3.33x).

## Wall-clock performance by operation

Each row summarises all shapes and dtypes for that operation (median of per-case median wall-clock times, plus fastest/slowest manual case).

| Operation | Cases | Faster / NS / Slower | Median auto | Median manual | Manual range | Median speedup |
|---|---:|---:|---:|---:|---:|---:|
| `add` | 22 | 15 / 1 / 6 | 22.435 ns | 14.521 ns | 11.018 ns - 507.196 µs | 1.305x |
| `addMatrix` | 16 | 16 / 0 / 0 | 4.038 µs | 1.865 µs | 10.011 ns - 486.393 µs | 2.606x |
| `addScaledRow` | 8 | 4 / 3 / 1 | 479.839 ns | 475.814 ns | 15.926 ns - 34.180 µs | 1.019x |
| `allFinite` | 8 | 7 / 0 / 1 | 626.627 ns | 64.517 ns | 8.867 ns - 4.393 µs | 4.194x |
| `axpy` | 22 | 6 / 1 / 15 | 5.984 ns | 8.560 ns | 5.871 ns - 17.742 µs | 0.750x |
| `cholesky` | 48 | 21 / 5 / 22 | 192.005 ns | 200.928 ns | 21.778 ns - 12.293 ms | 0.998x |
| `choleskyBatch16` | 24 | 1 / 3 / 20 | 389.007 ns | 490.241 ns | 42.764 ns - 3.138 µs | 0.925x |
| `choleskyReuse` | 36 | 6 / 11 / 19 | 93.509 ns | 98.588 ns | 2.954 ns - 717.431 µs | 0.986x |
| `det` | 6 | 1 / 0 / 5 | 18.255 ns | 19.323 ns | 18.527 ns - 20.410 ns | 0.965x |
| `div` | 8 | 6 / 0 / 2 | 1.303 µs | 173.760 ns | 15.960 ns - 15.889 µs | 3.062x |
| `divMatrix` | 8 | 8 / 0 / 0 | 5.454 µs | 751.154 ns | 8.950 ns - 63.813 µs | 4.152x |
| `dot` | 36 | 24 / 2 / 10 | 4.604 ns | 4.316 ns | 1.541 ns - 201.533 µs | 1.123x |
| `dotBatch3` | 8 | 2 / 0 / 6 | 952.032 ns | 1.311 µs | 19.276 ns - 44.322 µs | 0.818x |
| `factorCholesky` | 36 | 21 / 1 / 14 | 155.994 ns | 155.585 ns | 19.902 ns - 11.242 ms | 1.019x |
| `factorLU` | 36 | 24 / 2 / 10 | 168.536 ns | 153.826 ns | 19.253 ns - 5.686 ms | 1.164x |
| `fill` | 8 | 4 / 1 / 3 | 124.591 ns | 63.439 ns | 16.915 ns - 3.798 µs | 1.054x |
| `fillMatrix` | 8 | 3 / 1 / 4 | 263.361 ns | 244.382 ns | 7.255 ns - 16.746 µs | 0.991x |
| `gauss` | 60 | 36 / 11 / 13 | 100.107 ns | 98.862 ns | 16.497 ns - 498.675 ns | 1.044x |
| `inv` | 6 | 1 / 1 / 4 | 23.508 ns | 24.761 ns | 19.879 ns - 33.314 ns | 0.967x |
| `lu` | 72 | 45 / 10 / 17 | 193.665 ns | 188.000 ns | 21.598 ns - 5.934 ms | 1.045x |
| `luBatch16` | 24 | 2 / 7 / 15 | 671.889 ns | 682.851 ns | 69.508 ns - 4.080 µs | 0.978x |
| `luReuse` | 36 | 15 / 12 / 9 | 112.257 ns | 113.194 ns | 4.467 ns - 259.924 µs | 1.004x |
| `matmul` | 74 | 24 / 6 / 44 | 75.937 ns | 89.359 ns | 9.344 ns - 12.526 ms | 0.844x |
| `matmulRect` | 24 | 8 / 2 / 14 | 19.806 ns | 27.251 ns | 2.548 ns - 8.859 µs | 0.926x |
| `matrixAllFinite` | 8 | 8 / 0 / 0 | 2.157 µs | 292.964 ns | 10.696 ns - 18.699 µs | 6.575x |
| `matrixMaxAbs` | 8 | 7 / 0 / 1 | 3.655 µs | 802.253 ns | 9.917 ns - 46.542 µs | 2.426x |
| `matrixNorm` | 8 | 6 / 1 / 1 | 5.518 µs | 371.315 ns | 9.378 ns - 23.207 µs | 7.942x |
| `matvec` | 76 | 38 / 6 / 32 | 12.671 ns | 15.700 ns | 2.927 ns - 74.924 µs | 1.005x |
| `matvecRect` | 20 | 6 / 5 / 9 | 5.721 ns | 6.415 ns | 2.083 ns - 14.785 ns | 0.995x |
| `max` | 22 | 15 / 2 / 5 | 16.267 ns | 9.056 ns | 4.664 ns - 86.686 µs | 1.890x |
| `maxAbs` | 8 | 4 / 1 / 3 | 820.726 ns | 180.938 ns | 9.644 ns - 11.517 µs | 1.628x |
| `mean` | 8 | 6 / 1 / 1 | 1.249 µs | 72.403 ns | 1.713 ns - 5.206 µs | 4.760x |
| `min` | 8 | 7 / 1 / 0 | 852.453 ns | 72.878 ns | 3.363 ns - 5.028 µs | 3.469x |
| `mul` | 22 | 16 / 0 / 6 | 25.632 ns | 17.809 ns | 14.548 ns - 507.709 µs | 1.301x |
| `mulMatrix` | 8 | 7 / 1 / 0 | 1.991 µs | 674.275 ns | 6.884 ns - 50.672 µs | 2.007x |
| `normL1` | 8 | 7 / 0 / 1 | 1.287 µs | 91.642 ns | 5.609 ns - 5.470 µs | 4.618x |
| `normL2` | 22 | 13 / 1 / 8 | 6.327 ns | 6.239 ns | 4.585 ns - 5.420 µs | 1.028x |
| `normL2Square` | 8 | 8 / 0 / 0 | 1.302 µs | 84.972 ns | 7.061 ns - 5.378 µs | 4.521x |
| `outer` | 20 | 15 / 0 / 5 | 26.433 ns | 22.370 ns | 8.786 ns - 18.787 µs | 1.114x |
| `outerAdd` | 30 | 16 / 3 / 11 | 22.326 ns | 23.867 ns | 9.122 ns - 53.445 µs | 1.046x |
| `permute` | 8 | 2 / 0 / 6 | 531.863 ns | 548.687 ns | 17.929 ns - 38.284 µs | 0.946x |
| `rowops` | 24 | 12 / 8 / 4 | 20.496 ns | 20.970 ns | 13.542 ns - 25.549 ns | 1.019x |
| `rowopsRect` | 20 | 15 / 3 / 2 | 6.170 ns | 4.318 ns | 2.331 ns - 12.933 ns | 1.117x |
| `scale` | 8 | 6 / 0 / 2 | 452.495 ns | 76.558 ns | 15.409 ns - 8.494 µs | 1.403x |
| `scaleMatrix` | 8 | 6 / 0 / 2 | 1.863 µs | 453.775 ns | 6.660 ns - 34.011 µs | 2.680x |
| `scaleRow` | 8 | 4 / 2 / 2 | 474.995 ns | 466.221 ns | 14.011 ns - 34.363 µs | 1.015x |
| `stream` | 14 | 14 / 0 / 0 | 607.800 ns | 46.597 ns | 14.385 ns - 303.896 ns | 11.330x |
| `sub` | 8 | 6 / 0 / 2 | 499.337 ns | 168.374 ns | 13.265 ns - 12.709 µs | 1.370x |
| `subMatrix` | 8 | 8 / 0 / 0 | 1.971 µs | 694.559 ns | 4.754 ns - 50.850 µs | 2.029x |
| `sum` | 22 | 15 / 1 / 6 | 14.392 ns | 5.474 ns | 1.919 ns - 81.849 µs | 3.654x |
| `trace` | 8 | 8 / 0 / 0 | 39.019 ns | 24.106 ns | 11.741 ns - 192.098 ns | 1.347x |
| `transpose` | 40 | 30 / 3 / 7 | 34.995 ns | 40.655 ns | 9.962 ns - 515.388 µs | 1.111x |
| `transposeRect` | 20 | 14 / 2 / 4 | 5.000 ns | 4.135 ns | 2.139 ns - 18.868 ns | 1.083x |

## Wall-clock performance by size, dtype and representation

### size_bucket

| Group | Cases | Faster / NS / Slower | Median auto | Median manual | Median speedup |
|---|---:|---:|---:|---:|---:|
| 1–4 | 358 | 115 / 67 / 176 | 15.175 ns | 16.900 ns | 0.990x |
| 5–16 | 402 | 186 / 45 / 171 | 78.942 ns | 85.123 ns | 1.003x |
| 17–64 | 116 | 99 / 2 / 15 | 224.952 ns | 40.628 ns | 1.671x |
| 65–256 | 80 | 74 / 4 / 2 | 15.406 µs | 2.789 µs | 2.789x |
| 257–4,096 | 110 | 100 / 3 / 7 | 2.569 µs | 884.984 ns | 3.937x |
| >4,096 | 48 | 45 / 0 / 3 | 37.872 µs | 5.485 µs | 4.877x |

### dtype

| Group | Cases | Faster / NS / Slower | Median auto | Median manual | Median speedup |
|---|---:|---:|---:|---:|---:|
| f32 | 557 | 290 / 59 / 208 | 65.652 ns | 55.748 ns | 1.020x |
| f64 | 557 | 329 / 62 / 166 | 69.658 ns | 59.801 ns | 1.045x |

### representation

| Group | Cases | Faster / NS / Slower | Median auto | Median manual | Median speedup |
|---|---:|---:|---:|---:|---:|
| Mat | 304 | 121 / 62 / 121 | 26.761 ns | 36.914 ns | 1.002x |
| MatView | 532 | 315 / 47 / 170 | 201.239 ns | 142.174 ns | 1.055x |
| NDArray | 14 | 14 / 0 / 0 | 607.800 ns | 46.597 ns | 11.330x |
| Vec | 42 | 11 / 3 / 28 | 5.365 ns | 5.285 ns | 0.970x |
| VecView | 22 | 18 / 1 / 3 | 24.947 ns | 6.545 ns | 3.836x |
| slice | 200 | 140 / 8 / 52 | 27.561 ns | 19.701 ns | 1.446x |

## Matrix multiplication: traversal control

Comparator is scalar Zig using the same microtile traversal with compiler auto-vectorisation enabled.

| Faster than control | Not significant | Slower than control |
|---:|---:|---:|
| 34 | 4 | 20 |

| f64 square side | Control median | Manual median | Speedup vs control | q (BH) | Outcome |
|---:|---:|---:|---:|---:|---|
| 16 | 142.856 ns | 142.324 ns | 1.004x | 0.111 | Not significant |
| 64 | 7.849 µs | 8.308 µs | 0.945x | 1.43e-05 | Slower |
| 128 | 61.699 µs | 66.390 µs | 0.929x | 1.43e-05 | Slower |
| 256 | 586.200 µs | 572.842 µs | 1.023x | 1.43e-05 | Faster |
| 512 | 13.068 ms | 12.526 ms | 1.043x | 1.43e-05 | Faster |

## Representative wins, losses and inconclusive cases

| Case | Auto median | Manual median | Speedup | q (BH) | Outcome |
|---|---:|---:|---:|---:|---|
| `bench.matmul.MatView.512.f64` | 733.869 ms | 12.526 ms | 58.586x | 1.64e-05 | Faster |
| `bench.matmul.MatView.512.f32` | 317.186 ms | 2.621 ms | 121.013x | 1.64e-05 | Faster |
| `bench.matmul.MatView.256.f64` | 31.520 ms | 572.842 µs | 55.025x | 1.64e-05 | Faster |
| `bench.choleskyReuse.MatView.256.f64` | 66.220 µs | 66.623 µs | 0.994x | 0.65 | Not significant |
| `bench.addScaledRow.MatView.512.f32` | 16.357 µs | 16.257 µs | 1.006x | 0.0986 | Not significant |
| `bench.fillMatrix.MatView.512.f32` | 8.494 µs | 8.563 µs | 0.992x | 0.373 | Not significant |
| `bench.choleskyReuse.MatView.512.f64` | 705.080 µs | 717.431 µs | 0.983x | 0.00249 | Slower |
| `bench.dotBatch3.slice.65537.f32` | 30.316 µs | 41.608 µs | 0.729x | 1.64e-05 | Slower |
| `bench.dotBatch3.slice.65537.f64` | 34.359 µs | 44.322 µs | 0.775x | 1.64e-05 | Slower |

## All Zig benchmark wall-clock timings

| Case | Auto median | Manual median | Speedup | Outcome |
|---|---:|---:|---:|---|
| `bench.add.slice.1.f32` | 10.698 ns | 11.018 ns | 0.971x | Slower |
| `bench.add.slice.1.f64` | 10.746 ns | 11.877 ns | 0.905x | Slower |
| `bench.add.slice.1003.f32` | 212.878 ns | 40.693 ns | 5.231x | Faster |
| `bench.add.slice.1003.f64` | 226.606 ns | 80.102 ns | 2.829x | Faster |
| `bench.add.slice.1048576.f32` | 266.315 µs | 131.494 µs | 2.025x | Faster |
| `bench.add.slice.1048576.f64` | 629.032 µs | 507.196 µs | 1.240x | Faster |
| `bench.add.slice.16.f32` | 12.228 ns | 11.358 ns | 1.077x | Faster |
| `bench.add.slice.16.f64` | 12.263 ns | 12.197 ns | 1.005x | Faster |
| `bench.add.slice.257.f32` | 63.898 ns | 14.273 ns | 4.477x | Faster |
| `bench.add.slice.257.f64` | 63.528 ns | 22.031 ns | 2.884x | Faster |
| `bench.add.slice.3.f32` | 11.125 ns | 11.792 ns | 0.943x | Slower |
| `bench.add.slice.3.f64` | 11.383 ns | 12.645 ns | 0.900x | Slower |
| `bench.add.slice.31.f32` | 15.938 ns | 14.005 ns | 1.138x | Faster |
| `bench.add.slice.31.f64` | 15.501 ns | 15.633 ns | 0.992x | Not significant |
| `bench.add.slice.4096.f32` | 982.390 ns | 324.595 ns | 3.027x | Faster |
| `bench.add.slice.4096.f64` | 1.023 µs | 626.332 ns | 1.634x | Faster |
| `bench.add.slice.64.f32` | 22.567 ns | 12.486 ns | 1.807x | Faster |
| `bench.add.slice.64.f64` | 22.303 ns | 12.541 ns | 1.778x | Faster |
| `bench.add.slice.65537.f32` | 15.057 µs | 5.326 µs | 2.827x | Faster |
| `bench.add.slice.65537.f64` | 17.619 µs | 12.861 µs | 1.370x | Faster |
| `bench.add.slice.7.f32` | 12.018 ns | 12.421 ns | 0.968x | Slower |
| `bench.add.slice.7.f64` | 11.796 ns | 14.768 ns | 0.799x | Slower |
| `bench.addMatrix.MatView.1024.f32` | 277.498 µs | 124.933 µs | 2.221x | Faster |
| `bench.addMatrix.MatView.1024.f64` | 631.022 µs | 486.393 µs | 1.297x | Faster |
| `bench.addMatrix.MatView.127.f32` | 3.617 µs | 1.292 µs | 2.799x | Faster |
| `bench.addMatrix.MatView.127.f64` | 4.259 µs | 2.437 µs | 1.747x | Faster |
| `bench.addMatrix.MatView.128.f32` | 3.816 µs | 1.244 µs | 3.069x | Faster |
| `bench.addMatrix.MatView.128.f64` | 4.288 µs | 2.478 µs | 1.730x | Faster |
| `bench.addMatrix.MatView.16.f32` | 56.337 ns | 10.011 ns | 5.627x | Faster |
| `bench.addMatrix.MatView.16.f64` | 55.932 ns | 18.449 ns | 3.032x | Faster |
| `bench.addMatrix.MatView.256.f32` | 15.595 µs | 5.444 µs | 2.864x | Faster |
| `bench.addMatrix.MatView.256.f64` | 17.342 µs | 12.057 µs | 1.438x | Faster |
| `bench.addMatrix.MatView.32.f32` | 211.736 ns | 34.922 ns | 6.063x | Faster |
| `bench.addMatrix.MatView.32.f64` | 231.150 ns | 67.505 ns | 3.424x | Faster |
| `bench.addMatrix.MatView.512.f32` | 59.211 µs | 24.543 µs | 2.413x | Faster |
| `bench.addMatrix.MatView.512.f64` | 68.768 µs | 48.370 µs | 1.422x | Faster |
| `bench.addMatrix.MatView.64.f32` | 928.670 ns | 309.917 ns | 2.997x | Faster |
| `bench.addMatrix.MatView.64.f64` | 1.017 µs | 655.917 ns | 1.550x | Faster |
| `bench.addScaledRow.MatView.128.f32` | 885.597 ns | 880.805 ns | 1.005x | Not significant |
| `bench.addScaledRow.MatView.128.f64` | 1.809 µs | 1.785 µs | 1.014x | Not significant |
| `bench.addScaledRow.MatView.3.f32` | 16.309 ns | 15.926 ns | 1.024x | Faster |
| `bench.addScaledRow.MatView.3.f64` | 16.646 ns | 16.260 ns | 1.024x | Faster |
| `bench.addScaledRow.MatView.33.f32` | 44.228 ns | 41.356 ns | 1.069x | Faster |
| `bench.addScaledRow.MatView.33.f64` | 74.081 ns | 70.823 ns | 1.046x | Faster |
| `bench.addScaledRow.MatView.512.f32` | 16.357 µs | 16.257 µs | 1.006x | Not significant |
| `bench.addScaledRow.MatView.512.f64` | 32.466 µs | 34.180 µs | 0.950x | Slower |
| `bench.allFinite.slice.3.f32` | 8.981 ns | 9.149 ns | 0.982x | Slower |
| `bench.allFinite.slice.3.f64` | 9.964 ns | 9.067 ns | 1.099x | Faster |
| `bench.allFinite.slice.33.f32` | 16.277 ns | 8.867 ns | 1.836x | Faster |
| `bench.allFinite.slice.33.f64` | 22.817 ns | 9.937 ns | 2.296x | Faster |
| `bench.allFinite.slice.4096.f32` | 1.230 µs | 119.098 ns | 10.331x | Faster |
| `bench.allFinite.slice.4096.f64` | 1.746 µs | 250.794 ns | 6.963x | Faster |
| `bench.allFinite.slice.65537.f32` | 19.006 µs | 2.151 µs | 8.836x | Faster |
| `bench.allFinite.slice.65537.f64` | 26.762 µs | 4.393 µs | 6.092x | Faster |
| `bench.axpy.Vec.12.f32` | 5.655 ns | 8.483 ns | 0.667x | Slower |
| `bench.axpy.Vec.12.f64` | 6.016 ns | 5.871 ns | 1.025x | Not significant |
| `bench.axpy.Vec.16.f32` | 5.952 ns | 7.752 ns | 0.768x | Slower |
| `bench.axpy.Vec.16.f64` | 5.842 ns | 8.748 ns | 0.668x | Slower |
| `bench.axpy.Vec.2.f32` | 5.507 ns | 7.777 ns | 0.708x | Slower |
| `bench.axpy.Vec.2.f64` | 5.756 ns | 7.959 ns | 0.723x | Slower |
| `bench.axpy.Vec.3.f32` | 5.398 ns | 7.956 ns | 0.678x | Slower |
| `bench.axpy.Vec.3.f64` | 6.429 ns | 8.868 ns | 0.725x | Slower |
| `bench.axpy.Vec.4.f32` | 5.404 ns | 7.494 ns | 0.721x | Slower |
| `bench.axpy.Vec.4.f64` | 5.645 ns | 8.285 ns | 0.681x | Slower |
| `bench.axpy.Vec.6.f32` | 5.866 ns | 8.612 ns | 0.681x | Slower |
| `bench.axpy.Vec.6.f64` | 6.235 ns | 8.509 ns | 0.733x | Slower |
| `bench.axpy.Vec.8.f32` | 5.433 ns | 8.499 ns | 0.639x | Slower |
| `bench.axpy.Vec.8.f64` | 5.903 ns | 7.546 ns | 0.782x | Slower |
| `bench.axpy.slice.3.f32` | 21.822 ns | 22.758 ns | 0.959x | Slower |
| `bench.axpy.slice.3.f64` | 21.964 ns | 22.168 ns | 0.991x | Slower |
| `bench.axpy.slice.33.f32` | 24.605 ns | 21.650 ns | 1.136x | Faster |
| `bench.axpy.slice.33.f64` | 25.561 ns | 23.351 ns | 1.095x | Faster |
| `bench.axpy.slice.4096.f32` | 1.212 µs | 360.751 ns | 3.359x | Faster |
| `bench.axpy.slice.4096.f64` | 1.421 µs | 845.882 ns | 1.679x | Faster |
| `bench.axpy.slice.65537.f32` | 19.039 µs | 7.075 µs | 2.691x | Faster |
| `bench.axpy.slice.65537.f64` | 24.923 µs | 17.742 µs | 1.405x | Faster |
| `bench.cholesky.Mat.12.f32` | 441.535 ns | 440.116 ns | 1.003x | Not significant |
| `bench.cholesky.Mat.12.f64` | 519.237 ns | 603.598 ns | 0.860x | Slower |
| `bench.cholesky.Mat.12x12.signed_alternating.f32` | 449.855 ns | 449.184 ns | 1.001x | Not significant |
| `bench.cholesky.Mat.12x12.signed_alternating.f64` | 508.213 ns | 592.600 ns | 0.858x | Slower |
| `bench.cholesky.Mat.2.f32` | 22.167 ns | 21.778 ns | 1.018x | Faster |
| `bench.cholesky.Mat.2.f64` | 24.531 ns | 27.591 ns | 0.889x | Slower |
| `bench.cholesky.Mat.3.f32` | 39.538 ns | 64.023 ns | 0.618x | Slower |
| `bench.cholesky.Mat.3.f64` | 48.713 ns | 52.314 ns | 0.931x | Slower |
| `bench.cholesky.Mat.3x3.signed_alternating.f32` | 39.614 ns | 67.290 ns | 0.589x | Slower |
| `bench.cholesky.Mat.3x3.signed_alternating.f64` | 46.692 ns | 49.738 ns | 0.939x | Slower |
| `bench.cholesky.Mat.4.f32` | 60.082 ns | 90.718 ns | 0.662x | Slower |
| `bench.cholesky.Mat.4.f64` | 73.934 ns | 71.968 ns | 1.027x | Faster |
| `bench.cholesky.Mat.6.f32` | 101.646 ns | 140.175 ns | 0.725x | Slower |
| `bench.cholesky.Mat.6.f64` | 128.948 ns | 126.274 ns | 1.021x | Faster |
| `bench.cholesky.Mat.6x6.signed_alternating.f32` | 106.053 ns | 143.585 ns | 0.739x | Slower |
| `bench.cholesky.Mat.6x6.signed_alternating.f64` | 128.704 ns | 126.541 ns | 1.017x | Faster |
| `bench.cholesky.Mat.8.f32` | 205.206 ns | 224.221 ns | 0.915x | Slower |
| `bench.cholesky.Mat.8.f64` | 241.016 ns | 222.750 ns | 1.082x | Faster |
| `bench.cholesky.MatView.12.f32` | 508.532 ns | 480.871 ns | 1.058x | Faster |
| `bench.cholesky.MatView.12.f64` | 553.653 ns | 572.673 ns | 0.967x | Slower |
| `bench.cholesky.MatView.128.f32` | 163.201 µs | 140.262 µs | 1.164x | Faster |
| `bench.cholesky.MatView.128.f64` | 169.953 µs | 151.620 µs | 1.121x | Faster |
| `bench.cholesky.MatView.12x12.signed_alternating.f32` | 511.938 ns | 458.192 ns | 1.117x | Faster |
| `bench.cholesky.MatView.12x12.signed_alternating.f64` | 550.448 ns | 552.877 ns | 0.996x | Not significant |
| `bench.cholesky.MatView.16.f32` | 849.064 ns | 815.253 ns | 1.041x | Faster |
| `bench.cholesky.MatView.16.f64` | 986.208 ns | 1.013 µs | 0.974x | Slower |
| `bench.cholesky.MatView.2.f32` | 54.248 ns | 53.553 ns | 1.013x | Faster |
| `bench.cholesky.MatView.2.f64` | 59.980 ns | 62.339 ns | 0.962x | Slower |
| `bench.cholesky.MatView.256.f32` | 1.344 ms | 1.211 ms | 1.110x | Faster |
| `bench.cholesky.MatView.256.f64` | 1.418 ms | 1.311 ms | 1.082x | Faster |
| `bench.cholesky.MatView.3.f32` | 73.688 ns | 77.365 ns | 0.952x | Slower |
| `bench.cholesky.MatView.3.f64` | 77.578 ns | 92.515 ns | 0.839x | Slower |
| `bench.cholesky.MatView.32.f32` | 3.779 µs | 3.558 µs | 1.062x | Faster |
| `bench.cholesky.MatView.32.f64` | 4.288 µs | 4.033 µs | 1.063x | Faster |
| `bench.cholesky.MatView.3x3.signed_alternating.f32` | 72.443 ns | 73.403 ns | 0.987x | Slower |
| `bench.cholesky.MatView.3x3.signed_alternating.f64` | 81.030 ns | 88.885 ns | 0.912x | Slower |
| `bench.cholesky.MatView.4.f32` | 88.839 ns | 118.733 ns | 0.748x | Slower |
| `bench.cholesky.MatView.4.f64` | 104.680 ns | 117.075 ns | 0.894x | Slower |
| `bench.cholesky.MatView.512.f32` | 12.287 ms | 11.310 ms | 1.086x | Faster |
| `bench.cholesky.MatView.512.f64` | 12.895 ms | 12.293 ms | 1.049x | Faster |
| `bench.cholesky.MatView.6.f32` | 159.243 ns | 168.551 ns | 0.945x | Slower |
| `bench.cholesky.MatView.6.f64` | 178.803 ns | 179.105 ns | 0.998x | Not significant |
| `bench.cholesky.MatView.64.f32` | 21.591 µs | 19.356 µs | 1.115x | Faster |
| `bench.cholesky.MatView.64.f64` | 23.667 µs | 20.563 µs | 1.151x | Faster |
| `bench.cholesky.MatView.6x6.signed_alternating.f32` | 158.879 ns | 168.071 ns | 0.945x | Slower |
| `bench.cholesky.MatView.6x6.signed_alternating.f64` | 177.437 ns | 177.782 ns | 0.998x | Not significant |
| `bench.cholesky.MatView.8.f32` | 257.018 ns | 245.039 ns | 1.049x | Faster |
| `bench.cholesky.MatView.8.f64` | 286.669 ns | 256.618 ns | 1.117x | Faster |
| `bench.choleskyBatch16.Mat.12x12.f32` | 1.625 µs | 2.034 µs | 0.799x | Slower |
| `bench.choleskyBatch16.Mat.12x12.f64` | 1.707 µs | 3.138 µs | 0.544x | Slower |
| `bench.choleskyBatch16.Mat.2x2.f32` | 42.591 ns | 42.764 ns | 0.996x | Not significant |
| `bench.choleskyBatch16.Mat.2x2.f64` | 63.182 ns | 60.929 ns | 1.037x | Faster |
| `bench.choleskyBatch16.Mat.3x3.f32` | 68.709 ns | 72.133 ns | 0.953x | Slower |
| `bench.choleskyBatch16.Mat.3x3.f64` | 88.879 ns | 90.139 ns | 0.986x | Slower |
| `bench.choleskyBatch16.Mat.4x4.f32` | 136.801 ns | 137.570 ns | 0.994x | Slower |
| `bench.choleskyBatch16.Mat.4x4.f64` | 151.121 ns | 158.942 ns | 0.951x | Not significant |
| `bench.choleskyBatch16.Mat.6x6.f32` | 316.138 ns | 602.595 ns | 0.525x | Slower |
| `bench.choleskyBatch16.Mat.6x6.f64` | 353.933 ns | 371.080 ns | 0.954x | Slower |
| `bench.choleskyBatch16.Mat.8x8.f32` | 661.243 ns | 902.311 ns | 0.733x | Slower |
| `bench.choleskyBatch16.Mat.8x8.f64` | 729.712 ns | 736.162 ns | 0.991x | Not significant |
| `bench.choleskyBatch16.MatView.12x12.f32` | 2.130 µs | 2.367 µs | 0.900x | Slower |
| `bench.choleskyBatch16.MatView.12x12.f64` | 2.331 µs | 2.734 µs | 0.853x | Slower |
| `bench.choleskyBatch16.MatView.2x2.f32` | 182.916 ns | 220.004 ns | 0.831x | Slower |
| `bench.choleskyBatch16.MatView.2x2.f64` | 198.630 ns | 208.049 ns | 0.955x | Slower |
| `bench.choleskyBatch16.MatView.3x3.f32` | 297.441 ns | 343.393 ns | 0.866x | Slower |
| `bench.choleskyBatch16.MatView.3x3.f64` | 326.535 ns | 334.819 ns | 0.975x | Slower |
| `bench.choleskyBatch16.MatView.4x4.f32` | 424.082 ns | 492.597 ns | 0.861x | Slower |
| `bench.choleskyBatch16.MatView.4x4.f64` | 452.615 ns | 487.886 ns | 0.928x | Slower |
| `bench.choleskyBatch16.MatView.6x6.f32` | 725.194 ns | 864.076 ns | 0.839x | Slower |
| `bench.choleskyBatch16.MatView.6x6.f64` | 750.761 ns | 845.916 ns | 0.888x | Slower |
| `bench.choleskyBatch16.MatView.8x8.f32` | 1.220 µs | 1.323 µs | 0.922x | Slower |
| `bench.choleskyBatch16.MatView.8x8.f64` | 1.291 µs | 1.379 µs | 0.936x | Slower |
| `bench.choleskyReuse.Mat.12.f32` | 98.108 ns | 131.654 ns | 0.745x | Slower |
| `bench.choleskyReuse.Mat.12.f64` | 112.871 ns | 198.901 ns | 0.567x | Slower |
| `bench.choleskyReuse.Mat.2.f32` | 3.056 ns | 2.954 ns | 1.035x | Not significant |
| `bench.choleskyReuse.Mat.2.f64` | 3.880 ns | 3.887 ns | 0.998x | Not significant |
| `bench.choleskyReuse.Mat.3.f32` | 4.941 ns | 4.885 ns | 1.012x | Faster |
| `bench.choleskyReuse.Mat.3.f64` | 6.137 ns | 6.209 ns | 0.988x | Slower |
| `bench.choleskyReuse.Mat.4.f32` | 8.721 ns | 8.313 ns | 1.049x | Faster |
| `bench.choleskyReuse.Mat.4.f64` | 9.993 ns | 10.136 ns | 0.986x | Not significant |
| `bench.choleskyReuse.Mat.6.f32` | 19.726 ns | 40.066 ns | 0.492x | Slower |
| `bench.choleskyReuse.Mat.6.f64` | 23.477 ns | 23.410 ns | 1.003x | Not significant |
| `bench.choleskyReuse.Mat.8.f32` | 41.194 ns | 59.116 ns | 0.697x | Slower |
| `bench.choleskyReuse.Mat.8.f64` | 47.992 ns | 47.730 ns | 1.005x | Not significant |
| `bench.choleskyReuse.MatView.12.f32` | 169.415 ns | 178.914 ns | 0.947x | Slower |
| `bench.choleskyReuse.MatView.12.f64` | 195.130 ns | 213.686 ns | 0.913x | Slower |
| `bench.choleskyReuse.MatView.128.f32` | 8.735 µs | 9.436 µs | 0.926x | Slower |
| `bench.choleskyReuse.MatView.128.f64` | 10.040 µs | 9.795 µs | 1.025x | Faster |
| `bench.choleskyReuse.MatView.16.f32` | 241.727 ns | 240.800 ns | 1.004x | Faster |
| `bench.choleskyReuse.MatView.16.f64` | 271.279 ns | 291.186 ns | 0.932x | Slower |
| `bench.choleskyReuse.MatView.2.f32` | 31.873 ns | 33.630 ns | 0.948x | Slower |
| `bench.choleskyReuse.MatView.2.f64` | 34.052 ns | 34.766 ns | 0.979x | Slower |
| `bench.choleskyReuse.MatView.256.f32` | 39.291 µs | 38.113 µs | 1.031x | Faster |
| `bench.choleskyReuse.MatView.256.f64` | 66.220 µs | 66.623 µs | 0.994x | Not significant |
| `bench.choleskyReuse.MatView.3.f32` | 44.001 ns | 44.999 ns | 0.978x | Slower |
| `bench.choleskyReuse.MatView.3.f64` | 47.768 ns | 47.898 ns | 0.997x | Not significant |
| `bench.choleskyReuse.MatView.32.f32` | 658.618 ns | 710.415 ns | 0.927x | Slower |
| `bench.choleskyReuse.MatView.32.f64` | 720.742 ns | 774.023 ns | 0.931x | Slower |
| `bench.choleskyReuse.MatView.4.f32` | 56.828 ns | 56.603 ns | 1.004x | Not significant |
| `bench.choleskyReuse.MatView.4.f64` | 58.663 ns | 60.883 ns | 0.964x | Not significant |
| `bench.choleskyReuse.MatView.512.f32` | 318.033 µs | 310.617 µs | 1.024x | Faster |
| `bench.choleskyReuse.MatView.512.f64` | 705.080 µs | 717.431 µs | 0.983x | Slower |
| `bench.choleskyReuse.MatView.6.f32` | 82.718 ns | 83.548 ns | 0.990x | Not significant |
| `bench.choleskyReuse.MatView.6.f64` | 88.909 ns | 90.207 ns | 0.986x | Slower |
| `bench.choleskyReuse.MatView.64.f32` | 2.279 µs | 2.344 µs | 0.972x | Slower |
| `bench.choleskyReuse.MatView.64.f64` | 2.458 µs | 2.495 µs | 0.985x | Slower |
| `bench.choleskyReuse.MatView.8.f32` | 106.396 ns | 106.968 ns | 0.995x | Slower |
| `bench.choleskyReuse.MatView.8.f64` | 120.031 ns | 121.438 ns | 0.988x | Not significant |
| `bench.det.Mat.2x2.f32` | 17.885 ns | 18.527 ns | 0.965x | Slower |
| `bench.det.Mat.2x2.f64` | 17.660 ns | 18.759 ns | 0.941x | Slower |
| `bench.det.Mat.3x3.f32` | 18.318 ns | 20.008 ns | 0.916x | Slower |
| `bench.det.Mat.3x3.f64` | 18.193 ns | 18.850 ns | 0.965x | Slower |
| `bench.det.Mat.4x4.f32` | 20.429 ns | 19.795 ns | 1.032x | Faster |
| `bench.det.Mat.4x4.f64` | 19.893 ns | 20.410 ns | 0.975x | Slower |
| `bench.div.slice.3.f32` | 16.388 ns | 16.788 ns | 0.976x | Slower |
| `bench.div.slice.3.f64` | 15.457 ns | 17.711 ns | 0.873x | Slower |
| `bench.div.slice.33.f32` | 29.384 ns | 15.960 ns | 1.841x | Faster |
| `bench.div.slice.33.f64` | 37.390 ns | 16.998 ns | 2.200x | Faster |
| `bench.div.slice.4096.f32` | 2.569 µs | 329.808 ns | 7.790x | Faster |
| `bench.div.slice.4096.f64` | 4.081 µs | 924.086 ns | 4.416x | Faster |
| `bench.div.slice.65537.f32` | 40.742 µs | 5.396 µs | 7.551x | Faster |
| `bench.div.slice.65537.f64` | 62.346 µs | 15.889 µs | 3.924x | Faster |
| `bench.divMatrix.MatView.128.f32` | 9.845 µs | 1.244 µs | 7.915x | Faster |
| `bench.divMatrix.MatView.128.f64` | 16.530 µs | 3.945 µs | 4.191x | Faster |
| `bench.divMatrix.MatView.3.f32` | 9.380 ns | 9.226 ns | 1.017x | Faster |
| `bench.divMatrix.MatView.3.f64` | 9.769 ns | 8.950 ns | 1.091x | Faster |
| `bench.divMatrix.MatView.33.f32` | 689.375 ns | 87.472 ns | 7.881x | Faster |
| `bench.divMatrix.MatView.33.f64` | 1.063 µs | 258.382 ns | 4.114x | Faster |
| `bench.divMatrix.MatView.512.f32` | 168.494 µs | 24.324 µs | 6.927x | Faster |
| `bench.divMatrix.MatView.512.f64` | 255.265 µs | 63.813 µs | 4.000x | Faster |
| `bench.dot.Vec.12.f32` | 4.801 ns | 4.941 ns | 0.972x | Slower |
| `bench.dot.Vec.12.f64` | 5.143 ns | 4.535 ns | 1.134x | Faster |
| `bench.dot.Vec.16.f32` | 5.810 ns | 5.222 ns | 1.113x | Faster |
| `bench.dot.Vec.16.f64` | 5.796 ns | 4.118 ns | 1.408x | Faster |
| `bench.dot.Vec.2.f32` | 3.639 ns | 3.886 ns | 0.937x | Slower |
| `bench.dot.Vec.2.f64` | 3.524 ns | 3.634 ns | 0.970x | Slower |
| `bench.dot.Vec.3.f32` | 3.542 ns | 3.872 ns | 0.915x | Slower |
| `bench.dot.Vec.3.f64` | 3.678 ns | 3.742 ns | 0.983x | Slower |
| `bench.dot.Vec.4.f32` | 3.872 ns | 3.886 ns | 0.997x | Not significant |
| `bench.dot.Vec.4.f64` | 3.873 ns | 3.751 ns | 1.033x | Faster |
| `bench.dot.Vec.6.f32` | 3.956 ns | 4.081 ns | 0.969x | Slower |
| `bench.dot.Vec.6.f64` | 4.216 ns | 3.957 ns | 1.066x | Faster |
| `bench.dot.Vec.8.f32` | 4.305 ns | 4.514 ns | 0.954x | Slower |
| `bench.dot.Vec.8.f64` | 4.406 ns | 3.974 ns | 1.109x | Faster |
| `bench.dot.VecView.1.f32` | 1.727 ns | 1.715 ns | 1.007x | Faster |
| `bench.dot.VecView.1.f64` | 1.466 ns | 1.541 ns | 0.952x | Slower |
| `bench.dot.VecView.1003.f32` | 596.013 ns | 61.464 ns | 9.697x | Faster |
| `bench.dot.VecView.1003.f64` | 605.083 ns | 66.036 ns | 9.163x | Faster |
| `bench.dot.VecView.1048576.f32` | 653.335 µs | 63.977 µs | 10.212x | Faster |
| `bench.dot.VecView.1048576.f64` | 671.153 µs | 201.533 µs | 3.330x | Faster |
| `bench.dot.VecView.16.f32` | 4.095 ns | 3.278 ns | 1.249x | Faster |
| `bench.dot.VecView.16.f64` | 3.938 ns | 2.112 ns | 1.864x | Faster |
| `bench.dot.VecView.257.f32` | 134.933 ns | 26.064 ns | 5.177x | Faster |
| `bench.dot.VecView.257.f64` | 135.305 ns | 31.168 ns | 4.341x | Faster |
| `bench.dot.VecView.3.f32` | 2.076 ns | 1.983 ns | 1.047x | Faster |
| `bench.dot.VecView.3.f64` | 1.772 ns | 2.281 ns | 0.777x | Slower |
| `bench.dot.VecView.31.f32` | 9.880 ns | 8.253 ns | 1.197x | Faster |
| `bench.dot.VecView.31.f64` | 9.550 ns | 4.803 ns | 1.988x | Faster |
| `bench.dot.VecView.4096.f32` | 2.584 µs | 153.229 ns | 16.862x | Faster |
| `bench.dot.VecView.4096.f64` | 2.528 µs | 410.943 ns | 6.151x | Faster |
| `bench.dot.VecView.64.f32` | 25.312 ns | 4.836 ns | 5.234x | Faster |
| `bench.dot.VecView.64.f64` | 24.581 ns | 4.517 ns | 5.442x | Faster |
| `bench.dot.VecView.65537.f32` | 41.686 µs | 3.499 µs | 11.914x | Faster |
| `bench.dot.VecView.65537.f64` | 41.584 µs | 8.334 µs | 4.990x | Faster |
| `bench.dot.VecView.7.f32` | 2.860 ns | 2.919 ns | 0.980x | Not significant |
| `bench.dot.VecView.7.f64` | 2.500 ns | 3.919 ns | 0.638x | Slower |
| `bench.dotBatch3.slice.3.f32` | 20.026 ns | 19.276 ns | 1.039x | Faster |
| `bench.dotBatch3.slice.3.f64` | 20.563 ns | 19.518 ns | 1.054x | Faster |
| `bench.dotBatch3.slice.33.f32` | 29.349 ns | 33.227 ns | 0.883x | Slower |
| `bench.dotBatch3.slice.33.f64` | 29.006 ns | 33.713 ns | 0.860x | Slower |
| `bench.dotBatch3.slice.4096.f32` | 1.875 µs | 2.639 µs | 0.710x | Slower |
| `bench.dotBatch3.slice.4096.f64` | 1.932 µs | 2.589 µs | 0.746x | Slower |
| `bench.dotBatch3.slice.65537.f32` | 30.316 µs | 41.608 µs | 0.729x | Slower |
| `bench.dotBatch3.slice.65537.f64` | 34.359 µs | 44.322 µs | 0.775x | Slower |
| `bench.factorCholesky.Mat.12x12.f32` | 350.714 ns | 296.977 ns | 1.181x | Faster |
| `bench.factorCholesky.Mat.12x12.f64` | 381.733 ns | 377.262 ns | 1.012x | Faster |
| `bench.factorCholesky.Mat.2x2.f32` | 20.102 ns | 19.902 ns | 1.010x | Faster |
| `bench.factorCholesky.Mat.2x2.f64` | 21.712 ns | 24.673 ns | 0.880x | Slower |
| `bench.factorCholesky.Mat.3x3.f32` | 26.320 ns | 32.253 ns | 0.816x | Slower |
| `bench.factorCholesky.Mat.3x3.f64` | 33.554 ns | 38.524 ns | 0.871x | Slower |
| `bench.factorCholesky.Mat.4x4.f32` | 41.259 ns | 53.179 ns | 0.776x | Slower |
| `bench.factorCholesky.Mat.4x4.f64` | 49.285 ns | 51.725 ns | 0.953x | Slower |
| `bench.factorCholesky.Mat.6x6.f32` | 77.290 ns | 76.258 ns | 1.014x | Faster |
| `bench.factorCholesky.Mat.6x6.f64` | 91.644 ns | 89.480 ns | 1.024x | Faster |
| `bench.factorCholesky.Mat.8x8.f32` | 142.823 ns | 129.472 ns | 1.103x | Faster |
| `bench.factorCholesky.Mat.8x8.f64` | 160.688 ns | 153.738 ns | 1.045x | Faster |
| `bench.factorCholesky.MatView.128.f32` | 154.091 µs | 130.168 µs | 1.184x | Faster |
| `bench.factorCholesky.MatView.128.f64` | 158.986 µs | 135.719 µs | 1.171x | Faster |
| `bench.factorCholesky.MatView.12x12.f32` | 343.973 ns | 330.360 ns | 1.041x | Faster |
| `bench.factorCholesky.MatView.12x12.f64` | 384.698 ns | 374.267 ns | 1.028x | Faster |
| `bench.factorCholesky.MatView.16.f32` | 653.058 ns | 572.362 ns | 1.141x | Faster |
| `bench.factorCholesky.MatView.16.f64` | 728.341 ns | 680.070 ns | 1.071x | Faster |
| `bench.factorCholesky.MatView.256.f32` | 1.282 ms | 1.125 ms | 1.140x | Faster |
| `bench.factorCholesky.MatView.256.f64` | 1.350 ms | 1.176 ms | 1.148x | Faster |
| `bench.factorCholesky.MatView.2x2.f32` | 31.508 ns | 33.269 ns | 0.947x | Slower |
| `bench.factorCholesky.MatView.2x2.f64` | 36.666 ns | 36.247 ns | 1.012x | Not significant |
| `bench.factorCholesky.MatView.32.f32` | 3.140 µs | 2.852 µs | 1.101x | Faster |
| `bench.factorCholesky.MatView.32.f64` | 3.586 µs | 3.399 µs | 1.055x | Faster |
| `bench.factorCholesky.MatView.3x3.f32` | 42.889 ns | 47.962 ns | 0.894x | Slower |
| `bench.factorCholesky.MatView.3x3.f64` | 46.250 ns | 54.252 ns | 0.852x | Slower |
| `bench.factorCholesky.MatView.4x4.f32` | 57.455 ns | 69.943 ns | 0.821x | Slower |
| `bench.factorCholesky.MatView.4x4.f64` | 63.603 ns | 74.231 ns | 0.857x | Slower |
| `bench.factorCholesky.MatView.512.f32` | 11.796 ms | 10.648 ms | 1.108x | Faster |
| `bench.factorCholesky.MatView.512.f64` | 12.843 ms | 11.242 ms | 1.142x | Faster |
| `bench.factorCholesky.MatView.64.f32` | 19.145 µs | 17.762 µs | 1.078x | Faster |
| `bench.factorCholesky.MatView.64.f64` | 21.239 µs | 18.110 µs | 1.173x | Faster |
| `bench.factorCholesky.MatView.6x6.f32` | 86.127 ns | 104.071 ns | 0.828x | Slower |
| `bench.factorCholesky.MatView.6x6.f64` | 101.771 ns | 111.215 ns | 0.915x | Slower |
| `bench.factorCholesky.MatView.8x8.f32` | 151.300 ns | 157.433 ns | 0.961x | Slower |
| `bench.factorCholesky.MatView.8x8.f64` | 166.931 ns | 170.011 ns | 0.982x | Slower |
| `bench.factorLU.Mat.12x12.f32` | 312.697 ns | 268.698 ns | 1.164x | Faster |
| `bench.factorLU.Mat.12x12.f64` | 378.556 ns | 288.082 ns | 1.314x | Faster |
| `bench.factorLU.Mat.2x2.f32` | 18.354 ns | 19.253 ns | 0.953x | Slower |
| `bench.factorLU.Mat.2x2.f64` | 26.089 ns | 20.273 ns | 1.287x | Faster |
| `bench.factorLU.Mat.3x3.f32` | 43.740 ns | 46.635 ns | 0.938x | Slower |
| `bench.factorLU.Mat.3x3.f64` | 45.506 ns | 47.470 ns | 0.959x | Slower |
| `bench.factorLU.Mat.4x4.f32` | 53.120 ns | 62.478 ns | 0.850x | Slower |
| `bench.factorLU.Mat.4x4.f64` | 57.122 ns | 60.780 ns | 0.940x | Slower |
| `bench.factorLU.Mat.6x6.f32` | 79.182 ns | 85.007 ns | 0.931x | Slower |
| `bench.factorLU.Mat.6x6.f64` | 85.536 ns | 93.396 ns | 0.916x | Slower |
| `bench.factorLU.Mat.8x8.f32` | 117.230 ns | 118.369 ns | 0.990x | Slower |
| `bench.factorLU.Mat.8x8.f64` | 141.152 ns | 136.338 ns | 1.035x | Faster |
| `bench.factorLU.MatView.128.f32` | 184.042 µs | 66.220 µs | 2.779x | Faster |
| `bench.factorLU.MatView.128.f64` | 196.541 µs | 94.232 µs | 2.086x | Faster |
| `bench.factorLU.MatView.12x12.f32` | 404.012 ns | 332.684 ns | 1.214x | Faster |
| `bench.factorLU.MatView.12x12.f64` | 443.904 ns | 320.046 ns | 1.387x | Faster |
| `bench.factorLU.MatView.16.f32` | 729.354 ns | 605.806 ns | 1.204x | Faster |
| `bench.factorLU.MatView.16.f64` | 861.741 ns | 570.588 ns | 1.510x | Faster |
| `bench.factorLU.MatView.256.f32` | 1.329 ms | 405.354 µs | 3.278x | Faster |
| `bench.factorLU.MatView.256.f64` | 1.453 ms | 659.155 µs | 2.205x | Faster |
| `bench.factorLU.MatView.2x2.f32` | 34.649 ns | 33.574 ns | 1.032x | Not significant |
| `bench.factorLU.MatView.2x2.f64` | 33.950 ns | 33.316 ns | 1.019x | Faster |
| `bench.factorLU.MatView.32.f32` | 3.987 µs | 2.459 µs | 1.622x | Faster |
| `bench.factorLU.MatView.32.f64` | 4.300 µs | 2.618 µs | 1.643x | Faster |
| `bench.factorLU.MatView.3x3.f32` | 41.129 ns | 48.112 ns | 0.855x | Slower |
| `bench.factorLU.MatView.3x3.f64` | 48.873 ns | 58.313 ns | 0.838x | Slower |
| `bench.factorLU.MatView.4x4.f32` | 64.234 ns | 62.355 ns | 1.030x | Faster |
| `bench.factorLU.MatView.4x4.f64` | 69.666 ns | 59.801 ns | 1.165x | Faster |
| `bench.factorLU.MatView.512.f32` | 10.606 ms | 2.861 ms | 3.708x | Faster |
| `bench.factorLU.MatView.512.f64` | 11.910 ms | 5.686 ms | 2.095x | Faster |
| `bench.factorLU.MatView.64.f32` | 24.741 µs | 11.312 µs | 2.187x | Faster |
| `bench.factorLU.MatView.64.f64` | 27.770 µs | 13.899 µs | 1.998x | Faster |
| `bench.factorLU.MatView.6x6.f32` | 109.455 ns | 107.863 ns | 1.015x | Not significant |
| `bench.factorLU.MatView.6x6.f64` | 126.608 ns | 110.221 ns | 1.149x | Faster |
| `bench.factorLU.MatView.8x8.f32` | 195.920 ns | 171.314 ns | 1.144x | Faster |
| `bench.factorLU.MatView.8x8.f64` | 208.343 ns | 171.592 ns | 1.214x | Faster |
| `bench.fill.slice.3.f32` | 16.394 ns | 17.877 ns | 0.917x | Slower |
| `bench.fill.slice.3.f64` | 16.569 ns | 16.915 ns | 0.980x | Slower |
| `bench.fill.slice.33.f32` | 17.331 ns | 17.328 ns | 1.000x | Not significant |
| `bench.fill.slice.33.f64` | 16.384 ns | 17.171 ns | 0.954x | Slower |
| `bench.fill.slice.4096.f32` | 231.850 ns | 109.002 ns | 2.127x | Faster |
| `bench.fill.slice.4096.f64` | 238.525 ns | 215.120 ns | 1.109x | Faster |
| `bench.fill.slice.65537.f32` | 3.532 µs | 1.784 µs | 1.980x | Faster |
| `bench.fill.slice.65537.f64` | 4.840 µs | 3.798 µs | 1.275x | Faster |
| `bench.fillMatrix.MatView.128.f32` | 451.568 ns | 429.351 ns | 1.052x | Faster |
| `bench.fillMatrix.MatView.128.f64` | 894.747 ns | 903.764 ns | 0.990x | Slower |
| `bench.fillMatrix.MatView.3.f32` | 6.878 ns | 7.255 ns | 0.948x | Slower |
| `bench.fillMatrix.MatView.3.f64` | 7.077 ns | 7.512 ns | 0.942x | Slower |
| `bench.fillMatrix.MatView.33.f32` | 39.360 ns | 29.304 ns | 1.343x | Faster |
| `bench.fillMatrix.MatView.33.f64` | 75.153 ns | 59.413 ns | 1.265x | Faster |
| `bench.fillMatrix.MatView.512.f32` | 8.494 µs | 8.563 µs | 0.992x | Not significant |
| `bench.fillMatrix.MatView.512.f64` | 15.745 µs | 16.746 µs | 0.940x | Slower |
| `bench.gauss.Mat.12.f32` | 371.559 ns | 316.735 ns | 1.173x | Faster |
| `bench.gauss.Mat.12.f64` | 483.900 ns | 388.155 ns | 1.247x | Faster |
| `bench.gauss.Mat.12x12.dense_random.f32` | 372.634 ns | 306.508 ns | 1.216x | Faster |
| `bench.gauss.Mat.12x12.dense_random.f64` | 461.889 ns | 373.516 ns | 1.237x | Faster |
| `bench.gauss.Mat.12x12.pivot_required.f32` | 396.449 ns | 312.031 ns | 1.271x | Faster |
| `bench.gauss.Mat.12x12.pivot_required.f64` | 518.554 ns | 393.791 ns | 1.317x | Faster |
| `bench.gauss.Mat.12x12.signed_alternating.f32` | 389.245 ns | 319.530 ns | 1.218x | Faster |
| `bench.gauss.Mat.12x12.signed_alternating.f64` | 483.832 ns | 373.086 ns | 1.297x | Faster |
| `bench.gauss.Mat.2.f32` | 16.536 ns | 16.497 ns | 1.002x | Not significant |
| `bench.gauss.Mat.2.f64` | 19.273 ns | 18.958 ns | 1.017x | Not significant |
| `bench.gauss.Mat.3.f32` | 31.315 ns | 34.134 ns | 0.917x | Slower |
| `bench.gauss.Mat.3.f64` | 49.187 ns | 48.995 ns | 1.004x | Not significant |
| `bench.gauss.Mat.3x3.dense_random.f32` | 31.397 ns | 34.244 ns | 0.917x | Slower |
| `bench.gauss.Mat.3x3.dense_random.f64` | 46.740 ns | 46.640 ns | 1.002x | Not significant |
| `bench.gauss.Mat.3x3.pivot_required.f32` | 31.834 ns | 38.965 ns | 0.817x | Slower |
| `bench.gauss.Mat.3x3.pivot_required.f64` | 47.815 ns | 47.599 ns | 1.005x | Not significant |
| `bench.gauss.Mat.3x3.signed_alternating.f32` | 31.744 ns | 34.126 ns | 0.930x | Slower |
| `bench.gauss.Mat.3x3.signed_alternating.f64` | 49.016 ns | 47.874 ns | 1.024x | Faster |
| `bench.gauss.Mat.4.f32` | 63.795 ns | 47.214 ns | 1.351x | Faster |
| `bench.gauss.Mat.4.f64` | 63.852 ns | 63.125 ns | 1.012x | Not significant |
| `bench.gauss.Mat.6.f32` | 87.728 ns | 85.239 ns | 1.029x | Faster |
| `bench.gauss.Mat.6.f64` | 100.318 ns | 94.582 ns | 1.061x | Faster |
| `bench.gauss.Mat.6x6.dense_random.f32` | 86.781 ns | 85.726 ns | 1.012x | Not significant |
| `bench.gauss.Mat.6x6.dense_random.f64` | 99.468 ns | 93.545 ns | 1.063x | Faster |
| `bench.gauss.Mat.6x6.pivot_required.f32` | 93.478 ns | 103.143 ns | 0.906x | Slower |
| `bench.gauss.Mat.6x6.pivot_required.f64` | 125.540 ns | 115.827 ns | 1.084x | Faster |
| `bench.gauss.Mat.6x6.signed_alternating.f32` | 85.602 ns | 89.537 ns | 0.956x | Slower |
| `bench.gauss.Mat.6x6.signed_alternating.f64` | 99.896 ns | 92.145 ns | 1.084x | Faster |
| `bench.gauss.Mat.8.f32` | 135.399 ns | 150.217 ns | 0.901x | Slower |
| `bench.gauss.Mat.8.f64` | 170.487 ns | 158.014 ns | 1.079x | Faster |
| `bench.gauss.MatView.12.f32` | 489.341 ns | 434.034 ns | 1.127x | Faster |
| `bench.gauss.MatView.12.f64` | 578.536 ns | 456.268 ns | 1.268x | Faster |
| `bench.gauss.MatView.12x12.dense_random.f32` | 494.142 ns | 437.936 ns | 1.128x | Faster |
| `bench.gauss.MatView.12x12.dense_random.f64` | 574.929 ns | 430.944 ns | 1.334x | Faster |
| `bench.gauss.MatView.12x12.pivot_required.f32` | 503.896 ns | 441.335 ns | 1.142x | Faster |
| `bench.gauss.MatView.12x12.pivot_required.f64` | 590.317 ns | 498.675 ns | 1.184x | Faster |
| `bench.gauss.MatView.12x12.signed_alternating.f32` | 478.966 ns | 464.779 ns | 1.031x | Faster |
| `bench.gauss.MatView.12x12.signed_alternating.f64` | 585.468 ns | 431.811 ns | 1.356x | Faster |
| `bench.gauss.MatView.2.f32` | 40.646 ns | 44.044 ns | 0.923x | Slower |
| `bench.gauss.MatView.2.f64` | 44.052 ns | 48.070 ns | 0.916x | Slower |
| `bench.gauss.MatView.3.f32` | 58.721 ns | 59.438 ns | 0.988x | Slower |
| `bench.gauss.MatView.3.f64` | 65.197 ns | 65.093 ns | 1.002x | Not significant |
| `bench.gauss.MatView.3x3.dense_random.f32` | 59.213 ns | 59.831 ns | 0.990x | Not significant |
| `bench.gauss.MatView.3x3.dense_random.f64` | 65.112 ns | 63.109 ns | 1.032x | Faster |
| `bench.gauss.MatView.3x3.pivot_required.f32` | 64.733 ns | 66.620 ns | 0.972x | Slower |
| `bench.gauss.MatView.3x3.pivot_required.f64` | 69.658 ns | 79.364 ns | 0.878x | Slower |
| `bench.gauss.MatView.3x3.signed_alternating.f32` | 58.084 ns | 60.703 ns | 0.957x | Slower |
| `bench.gauss.MatView.3x3.signed_alternating.f64` | 65.336 ns | 65.179 ns | 1.002x | Not significant |
| `bench.gauss.MatView.4.f32` | 80.384 ns | 81.166 ns | 0.990x | Not significant |
| `bench.gauss.MatView.4.f64` | 90.067 ns | 85.537 ns | 1.053x | Faster |
| `bench.gauss.MatView.6.f32` | 146.837 ns | 141.127 ns | 1.040x | Faster |
| `bench.gauss.MatView.6.f64` | 167.301 ns | 156.072 ns | 1.072x | Faster |
| `bench.gauss.MatView.6x6.dense_random.f32` | 146.757 ns | 142.025 ns | 1.033x | Faster |
| `bench.gauss.MatView.6x6.dense_random.f64` | 168.332 ns | 146.340 ns | 1.150x | Faster |
| `bench.gauss.MatView.6x6.pivot_required.f32` | 160.182 ns | 141.430 ns | 1.133x | Faster |
| `bench.gauss.MatView.6x6.pivot_required.f64` | 181.605 ns | 154.975 ns | 1.172x | Faster |
| `bench.gauss.MatView.6x6.signed_alternating.f32` | 145.675 ns | 139.121 ns | 1.047x | Faster |
| `bench.gauss.MatView.6x6.signed_alternating.f64` | 170.068 ns | 146.108 ns | 1.164x | Faster |
| `bench.gauss.MatView.8.f32` | 236.725 ns | 205.421 ns | 1.152x | Faster |
| `bench.gauss.MatView.8.f64` | 278.149 ns | 220.805 ns | 1.260x | Faster |
| `bench.inv.Mat.2x2.f32` | 19.325 ns | 19.879 ns | 0.972x | Slower |
| `bench.inv.Mat.2x2.f64` | 19.669 ns | 20.613 ns | 0.954x | Slower |
| `bench.inv.Mat.3x3.f32` | 21.783 ns | 22.654 ns | 0.962x | Slower |
| `bench.inv.Mat.3x3.f64` | 25.232 ns | 26.869 ns | 0.939x | Slower |
| `bench.inv.Mat.4x4.f32` | 37.346 ns | 33.314 ns | 1.121x | Faster |
| `bench.inv.Mat.4x4.f64` | 32.175 ns | 32.088 ns | 1.003x | Not significant |
| `bench.lu.Mat.12.f32` | 501.528 ns | 457.118 ns | 1.097x | Faster |
| `bench.lu.Mat.12.f64` | 576.520 ns | 554.802 ns | 1.039x | Faster |
| `bench.lu.Mat.12x12.dense_random.f32` | 485.180 ns | 435.294 ns | 1.115x | Faster |
| `bench.lu.Mat.12x12.dense_random.f64` | 551.429 ns | 524.449 ns | 1.051x | Faster |
| `bench.lu.Mat.12x12.pivot_required.f32` | 507.818 ns | 440.647 ns | 1.152x | Faster |
| `bench.lu.Mat.12x12.pivot_required.f64` | 618.523 ns | 557.067 ns | 1.110x | Faster |
| `bench.lu.Mat.12x12.signed_alternating.f32` | 505.089 ns | 456.879 ns | 1.106x | Faster |
| `bench.lu.Mat.12x12.signed_alternating.f64` | 577.867 ns | 539.249 ns | 1.072x | Faster |
| `bench.lu.Mat.2.f32` | 22.060 ns | 21.598 ns | 1.021x | Faster |
| `bench.lu.Mat.2.f64` | 32.682 ns | 24.497 ns | 1.334x | Faster |
| `bench.lu.Mat.3.f32` | 66.626 ns | 66.968 ns | 0.995x | Not significant |
| `bench.lu.Mat.3.f64` | 56.991 ns | 56.489 ns | 1.009x | Not significant |
| `bench.lu.Mat.3x3.dense_random.f32` | 65.960 ns | 68.077 ns | 0.969x | Slower |
| `bench.lu.Mat.3x3.dense_random.f64` | 56.962 ns | 56.564 ns | 1.007x | Not significant |
| `bench.lu.Mat.3x3.pivot_required.f32` | 73.386 ns | 70.932 ns | 1.035x | Faster |
| `bench.lu.Mat.3x3.pivot_required.f64` | 63.052 ns | 60.344 ns | 1.045x | Faster |
| `bench.lu.Mat.3x3.signed_alternating.f32` | 67.265 ns | 68.573 ns | 0.981x | Slower |
| `bench.lu.Mat.3x3.signed_alternating.f64` | 56.654 ns | 53.554 ns | 1.058x | Faster |
| `bench.lu.Mat.4.f32` | 91.188 ns | 80.691 ns | 1.130x | Faster |
| `bench.lu.Mat.4.f64` | 94.374 ns | 94.668 ns | 0.997x | Not significant |
| `bench.lu.Mat.6.f32` | 146.923 ns | 137.068 ns | 1.072x | Faster |
| `bench.lu.Mat.6.f64` | 161.908 ns | 155.713 ns | 1.040x | Faster |
| `bench.lu.Mat.6x6.dense_random.f32` | 147.175 ns | 145.088 ns | 1.014x | Faster |
| `bench.lu.Mat.6x6.dense_random.f64` | 160.836 ns | 155.347 ns | 1.035x | Faster |
| `bench.lu.Mat.6x6.pivot_required.f32` | 149.317 ns | 159.369 ns | 0.937x | Slower |
| `bench.lu.Mat.6x6.pivot_required.f64` | 186.435 ns | 186.333 ns | 1.001x | Not significant |
| `bench.lu.Mat.6x6.signed_alternating.f32` | 149.179 ns | 143.615 ns | 1.039x | Faster |
| `bench.lu.Mat.6x6.signed_alternating.f64` | 164.203 ns | 161.346 ns | 1.018x | Faster |
| `bench.lu.Mat.8.f32` | 212.650 ns | 204.708 ns | 1.039x | Not significant |
| `bench.lu.Mat.8.f64` | 227.820 ns | 233.987 ns | 0.974x | Slower |
| `bench.lu.MatView.12.f32` | 581.875 ns | 556.451 ns | 1.046x | Faster |
| `bench.lu.MatView.12.f64` | 680.613 ns | 570.972 ns | 1.192x | Faster |
| `bench.lu.MatView.128.f32` | 197.435 µs | 83.668 µs | 2.360x | Faster |
| `bench.lu.MatView.128.f64` | 213.709 µs | 110.300 µs | 1.938x | Faster |
| `bench.lu.MatView.12x12.dense_random.f32` | 584.632 ns | 771.571 ns | 0.758x | Slower |
| `bench.lu.MatView.12x12.dense_random.f64` | 649.195 ns | 542.603 ns | 1.196x | Faster |
| `bench.lu.MatView.12x12.pivot_required.f32` | 615.734 ns | 547.887 ns | 1.124x | Faster |
| `bench.lu.MatView.12x12.pivot_required.f64` | 679.346 ns | 575.502 ns | 1.180x | Faster |
| `bench.lu.MatView.12x12.signed_alternating.f32` | 585.087 ns | 637.326 ns | 0.918x | Slower |
| `bench.lu.MatView.12x12.signed_alternating.f64` | 681.678 ns | 568.929 ns | 1.198x | Faster |
| `bench.lu.MatView.16.f32` | 1.034 µs | 961.022 ns | 1.075x | Faster |
| `bench.lu.MatView.16.f64` | 1.209 µs | 919.995 ns | 1.314x | Faster |
| `bench.lu.MatView.2.f32` | 51.828 ns | 55.346 ns | 0.936x | Slower |
| `bench.lu.MatView.2.f64` | 54.806 ns | 56.800 ns | 0.965x | Slower |
| `bench.lu.MatView.256.f32` | 1.421 ms | 479.609 µs | 2.963x | Faster |
| `bench.lu.MatView.256.f64` | 1.501 ms | 715.591 µs | 2.098x | Faster |
| `bench.lu.MatView.3.f32` | 73.365 ns | 80.569 ns | 0.911x | Slower |
| `bench.lu.MatView.3.f64` | 77.644 ns | 82.481 ns | 0.941x | Slower |
| `bench.lu.MatView.32.f32` | 4.935 µs | 3.535 µs | 1.396x | Faster |
| `bench.lu.MatView.32.f64` | 5.675 µs | 3.617 µs | 1.569x | Faster |
| `bench.lu.MatView.3x3.dense_random.f32` | 72.403 ns | 76.964 ns | 0.941x | Slower |
| `bench.lu.MatView.3x3.dense_random.f64` | 80.388 ns | 81.816 ns | 0.983x | Slower |
| `bench.lu.MatView.3x3.pivot_required.f32` | 78.713 ns | 82.930 ns | 0.949x | Slower |
| `bench.lu.MatView.3x3.pivot_required.f64` | 94.055 ns | 100.142 ns | 0.939x | Slower |
| `bench.lu.MatView.3x3.signed_alternating.f32` | 73.619 ns | 79.887 ns | 0.922x | Slower |
| `bench.lu.MatView.3x3.signed_alternating.f64` | 81.262 ns | 81.959 ns | 0.991x | Not significant |
| `bench.lu.MatView.4.f32` | 100.604 ns | 110.734 ns | 0.909x | Slower |
| `bench.lu.MatView.4.f64` | 113.711 ns | 104.254 ns | 1.091x | Faster |
| `bench.lu.MatView.512.f32` | 10.896 ms | 3.145 ms | 3.465x | Faster |
| `bench.lu.MatView.512.f64` | 12.257 ms | 5.934 ms | 2.066x | Faster |
| `bench.lu.MatView.6.f32` | 185.047 ns | 180.008 ns | 1.028x | Not significant |
| `bench.lu.MatView.6.f64` | 201.584 ns | 184.169 ns | 1.095x | Faster |
| `bench.lu.MatView.64.f32` | 29.382 µs | 15.213 µs | 1.931x | Faster |
| `bench.lu.MatView.64.f64` | 31.697 µs | 17.858 µs | 1.775x | Faster |
| `bench.lu.MatView.6x6.dense_random.f32` | 185.071 ns | 185.208 ns | 0.999x | Not significant |
| `bench.lu.MatView.6x6.dense_random.f64` | 200.894 ns | 191.150 ns | 1.051x | Faster |
| `bench.lu.MatView.6x6.pivot_required.f32` | 182.648 ns | 192.212 ns | 0.950x | Slower |
| `bench.lu.MatView.6x6.pivot_required.f64` | 212.011 ns | 200.840 ns | 1.056x | Faster |
| `bench.lu.MatView.6x6.signed_alternating.f32` | 183.975 ns | 184.166 ns | 0.999x | Not significant |
| `bench.lu.MatView.6x6.signed_alternating.f64` | 205.039 ns | 189.668 ns | 1.081x | Faster |
| `bench.lu.MatView.8.f32` | 307.414 ns | 280.040 ns | 1.098x | Faster |
| `bench.lu.MatView.8.f64` | 334.419 ns | 278.518 ns | 1.201x | Faster |
| `bench.luBatch16.Mat.12x12.f32` | 2.784 µs | 2.913 µs | 0.956x | Slower |
| `bench.luBatch16.Mat.12x12.f64` | 3.191 µs | 4.080 µs | 0.782x | Slower |
| `bench.luBatch16.Mat.2x2.f32` | 72.357 ns | 69.508 ns | 1.041x | Faster |
| `bench.luBatch16.Mat.2x2.f64` | 116.952 ns | 117.315 ns | 0.997x | Not significant |
| `bench.luBatch16.Mat.3x3.f32` | 121.263 ns | 128.191 ns | 0.946x | Slower |
| `bench.luBatch16.Mat.3x3.f64` | 188.040 ns | 187.978 ns | 1.000x | Not significant |
| `bench.luBatch16.Mat.4x4.f32` | 239.693 ns | 239.594 ns | 1.000x | Not significant |
| `bench.luBatch16.Mat.4x4.f64` | 289.010 ns | 302.982 ns | 0.954x | Slower |
| `bench.luBatch16.Mat.6x6.f32` | 686.410 ns | 679.785 ns | 1.010x | Not significant |
| `bench.luBatch16.Mat.6x6.f64` | 798.569 ns | 830.796 ns | 0.961x | Slower |
| `bench.luBatch16.Mat.8x8.f32` | 1.167 µs | 1.193 µs | 0.978x | Slower |
| `bench.luBatch16.Mat.8x8.f64` | 1.336 µs | 1.357 µs | 0.984x | Not significant |
| `bench.luBatch16.MatView.12x12.f32` | 3.123 µs | 3.192 µs | 0.978x | Slower |
| `bench.luBatch16.MatView.12x12.f64` | 3.236 µs | 3.662 µs | 0.884x | Slower |
| `bench.luBatch16.MatView.2x2.f32` | 277.471 ns | 294.253 ns | 0.943x | Slower |
| `bench.luBatch16.MatView.2x2.f64` | 283.539 ns | 277.541 ns | 1.022x | Faster |
| `bench.luBatch16.MatView.3x3.f32` | 389.997 ns | 434.970 ns | 0.897x | Slower |
| `bench.luBatch16.MatView.3x3.f64` | 423.075 ns | 434.452 ns | 0.974x | Slower |
| `bench.luBatch16.MatView.4x4.f32` | 642.691 ns | 650.104 ns | 0.989x | Slower |
| `bench.luBatch16.MatView.4x4.f64` | 657.369 ns | 685.917 ns | 0.958x | Slower |
| `bench.luBatch16.MatView.6x6.f32` | 1.113 µs | 1.121 µs | 0.993x | Slower |
| `bench.luBatch16.MatView.6x6.f64` | 1.160 µs | 1.173 µs | 0.989x | Not significant |
| `bench.luBatch16.MatView.8x8.f32` | 1.679 µs | 1.690 µs | 0.993x | Not significant |
| `bench.luBatch16.MatView.8x8.f64` | 1.704 µs | 1.990 µs | 0.856x | Slower |
| `bench.luReuse.Mat.12.f32` | 178.860 ns | 179.039 ns | 0.999x | Not significant |
| `bench.luReuse.Mat.12.f64` | 213.589 ns | 259.714 ns | 0.822x | Slower |
| `bench.luReuse.Mat.2.f32` | 4.676 ns | 4.467 ns | 1.047x | Faster |
| `bench.luReuse.Mat.2.f64` | 7.306 ns | 7.261 ns | 1.006x | Not significant |
| `bench.luReuse.Mat.3.f32` | 8.003 ns | 7.748 ns | 1.033x | Faster |
| `bench.luReuse.Mat.3.f64` | 11.932 ns | 11.900 ns | 1.003x | Not significant |
| `bench.luReuse.Mat.4.f32` | 15.415 ns | 14.652 ns | 1.052x | Faster |
| `bench.luReuse.Mat.4.f64` | 19.243 ns | 19.194 ns | 1.003x | Not significant |
| `bench.luReuse.Mat.6.f32` | 43.964 ns | 43.905 ns | 1.001x | Not significant |
| `bench.luReuse.Mat.6.f64` | 53.037 ns | 52.431 ns | 1.012x | Faster |
| `bench.luReuse.Mat.8.f32` | 92.322 ns | 92.071 ns | 1.003x | Not significant |
| `bench.luReuse.Mat.8.f64` | 97.960 ns | 100.917 ns | 0.971x | Not significant |
| `bench.luReuse.MatView.12.f32` | 215.148 ns | 224.756 ns | 0.957x | Slower |
| `bench.luReuse.MatView.12.f64` | 237.571 ns | 255.994 ns | 0.928x | Slower |
| `bench.luReuse.MatView.128.f32` | 15.511 µs | 15.335 µs | 1.011x | Faster |
| `bench.luReuse.MatView.128.f64` | 18.324 µs | 15.643 µs | 1.171x | Faster |
| `bench.luReuse.MatView.16.f32` | 334.618 ns | 328.272 ns | 1.019x | Faster |
| `bench.luReuse.MatView.16.f64` | 358.052 ns | 376.223 ns | 0.952x | Slower |
| `bench.luReuse.MatView.2.f32` | 35.980 ns | 34.741 ns | 1.036x | Faster |
| `bench.luReuse.MatView.2.f64` | 37.674 ns | 37.511 ns | 1.004x | Not significant |
| `bench.luReuse.MatView.256.f32` | 65.476 µs | 61.764 µs | 1.060x | Faster |
| `bench.luReuse.MatView.256.f64` | 75.645 µs | 62.761 µs | 1.205x | Faster |
| `bench.luReuse.MatView.3.f32` | 46.351 ns | 46.435 ns | 0.998x | Not significant |
| `bench.luReuse.MatView.3.f64` | 47.617 ns | 49.726 ns | 0.958x | Slower |
| `bench.luReuse.MatView.32.f32` | 1.054 µs | 1.103 µs | 0.955x | Slower |
| `bench.luReuse.MatView.32.f64` | 1.128 µs | 1.176 µs | 0.959x | Slower |
| `bench.luReuse.MatView.4.f32` | 57.745 ns | 61.248 ns | 0.943x | Slower |
| `bench.luReuse.MatView.4.f64` | 62.306 ns | 62.911 ns | 0.990x | Not significant |
| `bench.luReuse.MatView.512.f32` | 274.900 µs | 254.535 µs | 1.080x | Faster |
| `bench.luReuse.MatView.512.f64` | 317.067 µs | 259.924 µs | 1.220x | Faster |
| `bench.luReuse.MatView.6.f32` | 92.082 ns | 92.212 ns | 0.999x | Not significant |
| `bench.luReuse.MatView.6.f64` | 96.723 ns | 97.138 ns | 0.996x | Slower |
| `bench.luReuse.MatView.64.f32` | 4.115 µs | 4.000 µs | 1.029x | Faster |
| `bench.luReuse.MatView.64.f64` | 4.580 µs | 4.300 µs | 1.065x | Faster |
| `bench.luReuse.MatView.8.f32` | 126.554 ns | 125.471 ns | 1.009x | Not significant |
| `bench.luReuse.MatView.8.f64` | 137.181 ns | 134.341 ns | 1.021x | Faster |
| `bench.matmul.Mat.12.f32` | 76.889 ns | 322.955 ns | 0.238x | Slower |
| `bench.matmul.Mat.12.f64` | 123.054 ns | 227.437 ns | 0.541x | Slower |
| `bench.matmul.Mat.12x12.dense_random.f32` | 78.702 ns | 322.158 ns | 0.244x | Slower |
| `bench.matmul.Mat.12x12.dense_random.f64` | 118.814 ns | 213.877 ns | 0.556x | Slower |
| `bench.matmul.Mat.12x12.pivot_required.f32` | 80.237 ns | 315.131 ns | 0.255x | Slower |
| `bench.matmul.Mat.12x12.pivot_required.f64` | 123.968 ns | 222.170 ns | 0.558x | Slower |
| `bench.matmul.Mat.12x12.signed_alternating.f32` | 77.226 ns | 322.054 ns | 0.240x | Slower |
| `bench.matmul.Mat.12x12.signed_alternating.f64` | 124.472 ns | 213.827 ns | 0.582x | Slower |
| `bench.matmul.Mat.2.f32` | 9.553 ns | 9.344 ns | 1.022x | Faster |
| `bench.matmul.Mat.2.f64` | 9.659 ns | 9.679 ns | 0.998x | Not significant |
| `bench.matmul.Mat.3.f32` | 10.894 ns | 10.833 ns | 1.006x | Not significant |
| `bench.matmul.Mat.3.f64` | 13.663 ns | 13.618 ns | 1.003x | Not significant |
| `bench.matmul.Mat.3x3.dense_random.f32` | 11.194 ns | 11.195 ns | 1.000x | Not significant |
| `bench.matmul.Mat.3x3.dense_random.f64` | 13.659 ns | 13.367 ns | 1.022x | Faster |
| `bench.matmul.Mat.3x3.pivot_required.f32` | 10.843 ns | 10.799 ns | 1.004x | Faster |
| `bench.matmul.Mat.3x3.pivot_required.f64` | 13.646 ns | 13.851 ns | 0.985x | Not significant |
| `bench.matmul.Mat.3x3.signed_alternating.f32` | 11.188 ns | 10.843 ns | 1.032x | Not significant |
| `bench.matmul.Mat.3x3.signed_alternating.f64` | 13.758 ns | 13.203 ns | 1.042x | Faster |
| `bench.matmul.Mat.4.f32` | 13.329 ns | 12.847 ns | 1.037x | Faster |
| `bench.matmul.Mat.4.f64` | 13.567 ns | 13.765 ns | 0.986x | Slower |
| `bench.matmul.Mat.6.f32` | 24.318 ns | 47.761 ns | 0.509x | Slower |
| `bench.matmul.Mat.6.f64` | 37.898 ns | 49.052 ns | 0.773x | Slower |
| `bench.matmul.Mat.6x6.dense_random.f32` | 26.056 ns | 49.295 ns | 0.529x | Slower |
| `bench.matmul.Mat.6x6.dense_random.f64` | 38.042 ns | 48.497 ns | 0.784x | Slower |
| `bench.matmul.Mat.6x6.pivot_required.f32` | 24.489 ns | 46.961 ns | 0.521x | Slower |
| `bench.matmul.Mat.6x6.pivot_required.f64` | 37.796 ns | 48.001 ns | 0.787x | Slower |
| `bench.matmul.Mat.6x6.signed_alternating.f32` | 25.541 ns | 48.649 ns | 0.525x | Slower |
| `bench.matmul.Mat.6x6.signed_alternating.f64` | 38.002 ns | 48.595 ns | 0.782x | Slower |
| `bench.matmul.Mat.8.f32` | 30.083 ns | 92.747 ns | 0.324x | Slower |
| `bench.matmul.Mat.8.f64` | 32.562 ns | 50.772 ns | 0.641x | Slower |
| `bench.matmul.MatView.12.f32` | 398.114 ns | 461.405 ns | 0.863x | Slower |
| `bench.matmul.MatView.12.f64` | 412.402 ns | 186.115 ns | 2.216x | Faster |
| `bench.matmul.MatView.127.f32` | 896.874 µs | 127.869 µs | 7.014x | Faster |
| `bench.matmul.MatView.127.f64` | 857.439 µs | 115.067 µs | 7.452x | Faster |
| `bench.matmul.MatView.128.f32` | 976.596 µs | 32.899 µs | 29.685x | Faster |
| `bench.matmul.MatView.128.f64` | 1.461 ms | 66.390 µs | 22.005x | Faster |
| `bench.matmul.MatView.12x12.dense_random.f32` | 414.002 ns | 474.625 ns | 0.872x | Slower |
| `bench.matmul.MatView.12x12.dense_random.f64` | 400.971 ns | 185.170 ns | 2.165x | Faster |
| `bench.matmul.MatView.12x12.pivot_required.f32` | 399.239 ns | 587.057 ns | 0.680x | Slower |
| `bench.matmul.MatView.12x12.pivot_required.f64` | 415.951 ns | 187.840 ns | 2.214x | Faster |
| `bench.matmul.MatView.12x12.signed_alternating.f32` | 413.389 ns | 471.627 ns | 0.877x | Slower |
| `bench.matmul.MatView.12x12.signed_alternating.f64` | 400.860 ns | 181.993 ns | 2.203x | Faster |
| `bench.matmul.MatView.16.f32` | 945.190 ns | 77.633 ns | 12.175x | Faster |
| `bench.matmul.MatView.16.f64` | 989.310 ns | 142.324 ns | 6.951x | Faster |
| `bench.matmul.MatView.2.f32` | 6.455 ns | 12.330 ns | 0.523x | Slower |
| `bench.matmul.MatView.2.f64` | 6.879 ns | 9.681 ns | 0.711x | Slower |
| `bench.matmul.MatView.256.f32` | 11.589 ms | 265.519 µs | 43.647x | Faster |
| `bench.matmul.MatView.256.f64` | 31.520 ms | 572.842 µs | 55.025x | Faster |
| `bench.matmul.MatView.3.f32` | 16.030 ns | 20.341 ns | 0.788x | Slower |
| `bench.matmul.MatView.3.f64` | 14.766 ns | 20.506 ns | 0.720x | Slower |
| `bench.matmul.MatView.32.f32` | 9.359 µs | 510.677 ns | 18.327x | Faster |
| `bench.matmul.MatView.32.f64` | 9.509 µs | 1.004 µs | 9.474x | Faster |
| `bench.matmul.MatView.3x3.dense_random.f32` | 16.667 ns | 20.222 ns | 0.824x | Slower |
| `bench.matmul.MatView.3x3.dense_random.f64` | 15.269 ns | 20.423 ns | 0.748x | Slower |
| `bench.matmul.MatView.3x3.pivot_required.f32` | 16.100 ns | 20.209 ns | 0.797x | Slower |
| `bench.matmul.MatView.3x3.pivot_required.f64` | 14.775 ns | 20.157 ns | 0.733x | Slower |
| `bench.matmul.MatView.3x3.signed_alternating.f32` | 14.196 ns | 20.969 ns | 0.677x | Slower |
| `bench.matmul.MatView.3x3.signed_alternating.f64` | 14.706 ns | 19.902 ns | 0.739x | Slower |
| `bench.matmul.MatView.4.f32` | 26.125 ns | 35.071 ns | 0.745x | Slower |
| `bench.matmul.MatView.4.f64` | 27.827 ns | 61.918 ns | 0.449x | Slower |
| `bench.matmul.MatView.512.f32` | 317.186 ms | 2.621 ms | 121.013x | Faster |
| `bench.matmul.MatView.512.f64` | 733.869 ms | 12.526 ms | 58.586x | Faster |
| `bench.matmul.MatView.6.f32` | 80.880 ns | 93.070 ns | 0.869x | Slower |
| `bench.matmul.MatView.6.f64` | 75.762 ns | 118.168 ns | 0.641x | Slower |
| `bench.matmul.MatView.64.f32` | 98.969 µs | 4.030 µs | 24.559x | Faster |
| `bench.matmul.MatView.64.f64` | 103.836 µs | 8.308 µs | 12.498x | Faster |
| `bench.matmul.MatView.6x6.dense_random.f32` | 78.228 ns | 88.025 ns | 0.889x | Slower |
| `bench.matmul.MatView.6x6.dense_random.f64` | 75.465 ns | 115.635 ns | 0.653x | Slower |
| `bench.matmul.MatView.6x6.pivot_required.f32` | 76.988 ns | 87.650 ns | 0.878x | Slower |
| `bench.matmul.MatView.6x6.pivot_required.f64` | 76.111 ns | 120.012 ns | 0.634x | Slower |
| `bench.matmul.MatView.6x6.signed_alternating.f32` | 73.840 ns | 90.694 ns | 0.814x | Slower |
| `bench.matmul.MatView.6x6.signed_alternating.f64` | 76.857 ns | 115.629 ns | 0.665x | Slower |
| `bench.matmul.MatView.8.f32` | 118.988 ns | 167.344 ns | 0.711x | Slower |
| `bench.matmul.MatView.8.f64` | 120.659 ns | 19.879 ns | 6.070x | Faster |
| `bench.matmulRect.Mat.12x6x3.f32` | 18.785 ns | 17.644 ns | 1.065x | Faster |
| `bench.matmulRect.Mat.12x6x3.f64` | 29.594 ns | 23.401 ns | 1.265x | Faster |
| `bench.matmulRect.Mat.2x3x4.f32` | 3.326 ns | 2.548 ns | 1.305x | Faster |
| `bench.matmulRect.Mat.2x3x4.f64` | 3.356 ns | 3.354 ns | 1.001x | Not significant |
| `bench.matmulRect.Mat.3x2x3.f32` | 2.709 ns | 2.734 ns | 0.991x | Slower |
| `bench.matmulRect.Mat.3x2x3.f64` | 3.048 ns | 2.927 ns | 1.042x | Not significant |
| `bench.matmulRect.Mat.4x8x3.f32` | 7.783 ns | 8.497 ns | 0.916x | Slower |
| `bench.matmulRect.Mat.4x8x3.f64` | 11.070 ns | 12.849 ns | 0.862x | Slower |
| `bench.matmulRect.Mat.6x12x8.f32` | 18.406 ns | 110.731 ns | 0.166x | Slower |
| `bench.matmulRect.Mat.6x12x8.f64` | 20.826 ns | 37.461 ns | 0.556x | Slower |
| `bench.matmulRect.MatView.128x32x64.f32` | 76.354 µs | 4.054 µs | 18.833x | Faster |
| `bench.matmulRect.MatView.128x32x64.f64` | 77.475 µs | 8.859 µs | 8.745x | Faster |
| `bench.matmulRect.MatView.12x6x3.f32` | 83.000 ns | 88.699 ns | 0.936x | Slower |
| `bench.matmulRect.MatView.12x6x3.f64` | 80.302 ns | 90.321 ns | 0.889x | Slower |
| `bench.matmulRect.MatView.2x3x4.f32` | 12.128 ns | 18.762 ns | 0.646x | Slower |
| `bench.matmulRect.MatView.2x3x4.f64` | 12.023 ns | 24.282 ns | 0.495x | Slower |
| `bench.matmulRect.MatView.32x128x16.f32` | 27.225 µs | 1.026 µs | 26.531x | Faster |
| `bench.matmulRect.MatView.32x128x16.f64` | 27.182 µs | 2.151 µs | 12.636x | Faster |
| `bench.matmulRect.MatView.3x2x3.f32` | 12.735 ns | 17.861 ns | 0.713x | Slower |
| `bench.matmulRect.MatView.3x2x3.f64` | 12.481 ns | 16.483 ns | 0.757x | Slower |
| `bench.matmulRect.MatView.4x8x3.f32` | 23.354 ns | 35.845 ns | 0.652x | Slower |
| `bench.matmulRect.MatView.4x8x3.f64` | 21.990 ns | 30.221 ns | 0.728x | Slower |
| `bench.matmulRect.MatView.6x12x8.f32` | 129.492 ns | 167.793 ns | 0.772x | Slower |
| `bench.matmulRect.MatView.6x12x8.f64` | 129.700 ns | 30.836 ns | 4.206x | Faster |
| `bench.matrixAllFinite.MatView.128.f32` | 3.785 µs | 514.865 ns | 7.351x | Faster |
| `bench.matrixAllFinite.MatView.128.f64` | 8.059 µs | 1.100 µs | 7.325x | Faster |
| `bench.matrixAllFinite.MatView.3.f32` | 12.404 ns | 11.673 ns | 1.063x | Faster |
| `bench.matrixAllFinite.MatView.3.f64` | 13.868 ns | 10.696 ns | 1.297x | Faster |
| `bench.matrixAllFinite.MatView.33.f32` | 244.314 ns | 37.039 ns | 6.596x | Faster |
| `bench.matrixAllFinite.MatView.33.f64` | 529.614 ns | 71.063 ns | 7.453x | Faster |
| `bench.matrixAllFinite.MatView.512.f32` | 61.127 µs | 9.616 µs | 6.357x | Faster |
| `bench.matrixAllFinite.MatView.512.f64` | 122.567 µs | 18.699 µs | 6.555x | Faster |
| `bench.matrixMaxAbs.MatView.128.f32` | 6.860 µs | 1.421 µs | 4.829x | Faster |
| `bench.matrixMaxAbs.MatView.128.f64` | 6.908 µs | 2.865 µs | 2.411x | Faster |
| `bench.matrixMaxAbs.MatView.3.f32` | 9.950 ns | 9.917 ns | 1.003x | Faster |
| `bench.matrixMaxAbs.MatView.3.f64` | 10.282 ns | 10.616 ns | 0.969x | Slower |
| `bench.matrixMaxAbs.MatView.33.f32` | 426.698 ns | 95.248 ns | 4.480x | Faster |
| `bench.matrixMaxAbs.MatView.33.f64` | 449.200 ns | 183.944 ns | 2.442x | Faster |
| `bench.matrixMaxAbs.MatView.512.f32` | 109.700 µs | 21.940 µs | 5.000x | Faster |
| `bench.matrixMaxAbs.MatView.512.f64` | 110.107 µs | 46.542 µs | 2.366x | Faster |
| `bench.matrixNorm.MatView.128.f32` | 10.366 µs | 663.595 ns | 15.621x | Faster |
| `bench.matrixNorm.MatView.128.f64` | 10.412 µs | 1.404 µs | 7.415x | Faster |
| `bench.matrixNorm.MatView.3.f32` | 9.168 ns | 12.447 ns | 0.737x | Slower |
| `bench.matrixNorm.MatView.3.f64` | 9.552 ns | 9.378 ns | 1.018x | Not significant |
| `bench.matrixNorm.MatView.33.f32` | 649.061 ns | 41.310 ns | 15.712x | Faster |
| `bench.matrixNorm.MatView.33.f64` | 669.369 ns | 79.035 ns | 8.469x | Faster |
| `bench.matrixNorm.MatView.512.f32` | 162.595 µs | 11.118 µs | 14.624x | Faster |
| `bench.matrixNorm.MatView.512.f64` | 169.144 µs | 23.207 µs | 7.288x | Faster |
| `bench.matvec.Mat.12.f32` | 23.950 ns | 36.941 ns | 0.648x | Slower |
| `bench.matvec.Mat.12.f64` | 32.394 ns | 49.239 ns | 0.658x | Slower |
| `bench.matvec.Mat.12x12.dense_random.f32` | 23.377 ns | 35.096 ns | 0.666x | Slower |
| `bench.matvec.Mat.12x12.dense_random.f64` | 31.454 ns | 48.999 ns | 0.642x | Slower |
| `bench.matvec.Mat.12x12.pivot_required.f32` | 24.250 ns | 35.081 ns | 0.691x | Slower |
| `bench.matvec.Mat.12x12.pivot_required.f64` | 32.937 ns | 49.186 ns | 0.670x | Slower |
| `bench.matvec.Mat.12x12.signed_alternating.f32` | 23.977 ns | 36.887 ns | 0.650x | Slower |
| `bench.matvec.Mat.12x12.signed_alternating.f64` | 32.893 ns | 46.433 ns | 0.708x | Slower |
| `bench.matvec.Mat.2.f32` | 7.745 ns | 7.493 ns | 1.034x | Faster |
| `bench.matvec.Mat.2.f64` | 7.705 ns | 7.745 ns | 0.995x | Not significant |
| `bench.matvec.Mat.3.f32` | 8.173 ns | 8.101 ns | 1.009x | Not significant |
| `bench.matvec.Mat.3.f64` | 7.919 ns | 8.173 ns | 0.969x | Not significant |
| `bench.matvec.Mat.3x3.dense_random.f32` | 7.880 ns | 7.878 ns | 1.000x | Not significant |
| `bench.matvec.Mat.3x3.dense_random.f64` | 7.917 ns | 8.081 ns | 0.980x | Slower |
| `bench.matvec.Mat.3x3.pivot_required.f32` | 8.059 ns | 7.901 ns | 1.020x | Faster |
| `bench.matvec.Mat.3x3.pivot_required.f64` | 7.962 ns | 7.896 ns | 1.008x | Faster |
| `bench.matvec.Mat.3x3.signed_alternating.f32` | 8.172 ns | 7.915 ns | 1.033x | Faster |
| `bench.matvec.Mat.3x3.signed_alternating.f64` | 8.212 ns | 7.883 ns | 1.042x | Faster |
| `bench.matvec.Mat.4.f32` | 7.699 ns | 7.965 ns | 0.967x | Not significant |
| `bench.matvec.Mat.4.f64` | 7.878 ns | 7.987 ns | 0.986x | Slower |
| `bench.matvec.Mat.6.f32` | 9.480 ns | 9.552 ns | 0.993x | Not significant |
| `bench.matvec.Mat.6.f64` | 10.837 ns | 10.323 ns | 1.050x | Faster |
| `bench.matvec.Mat.6x6.dense_random.f32` | 9.362 ns | 9.377 ns | 0.998x | Slower |
| `bench.matvec.Mat.6x6.dense_random.f64` | 11.100 ns | 9.957 ns | 1.115x | Faster |
| `bench.matvec.Mat.6x6.pivot_required.f32` | 9.352 ns | 9.328 ns | 1.003x | Faster |
| `bench.matvec.Mat.6x6.pivot_required.f64` | 11.310 ns | 10.206 ns | 1.108x | Faster |
| `bench.matvec.Mat.6x6.signed_alternating.f32` | 10.802 ns | 9.684 ns | 1.116x | Faster |
| `bench.matvec.Mat.6x6.signed_alternating.f64` | 11.469 ns | 9.956 ns | 1.152x | Faster |
| `bench.matvec.Mat.8.f32` | 9.911 ns | 10.353 ns | 0.957x | Slower |
| `bench.matvec.Mat.8.f64` | 13.852 ns | 15.336 ns | 0.903x | Slower |
| `bench.matvec.MatView.1024.f32` | 636.477 µs | 37.997 µs | 16.751x | Faster |
| `bench.matvec.MatView.1024.f64` | 614.548 µs | 74.924 µs | 8.202x | Faster |
| `bench.matvec.MatView.12.f32` | 65.652 ns | 75.997 ns | 0.864x | Slower |
| `bench.matvec.MatView.12.f64` | 33.627 ns | 37.391 ns | 0.899x | Slower |
| `bench.matvec.MatView.127.f32` | 6.449 µs | 1.472 µs | 4.380x | Faster |
| `bench.matvec.MatView.127.f64` | 6.485 µs | 1.419 µs | 4.570x | Faster |
| `bench.matvec.MatView.128.f32` | 7.039 µs | 838.094 ns | 8.398x | Faster |
| `bench.matvec.MatView.128.f64` | 6.603 µs | 1.017 µs | 6.491x | Faster |
| `bench.matvec.MatView.12x12.dense_random.f32` | 32.819 ns | 75.975 ns | 0.432x | Slower |
| `bench.matvec.MatView.12x12.dense_random.f64` | 33.082 ns | 36.311 ns | 0.911x | Slower |
| `bench.matvec.MatView.12x12.pivot_required.f32` | 39.223 ns | 72.684 ns | 0.540x | Slower |
| `bench.matvec.MatView.12x12.pivot_required.f64` | 33.908 ns | 36.831 ns | 0.921x | Slower |
| `bench.matvec.MatView.12x12.signed_alternating.f32` | 32.929 ns | 76.071 ns | 0.433x | Slower |
| `bench.matvec.MatView.12x12.signed_alternating.f64` | 33.014 ns | 36.317 ns | 0.909x | Slower |
| `bench.matvec.MatView.16.f32` | 61.968 ns | 53.274 ns | 1.163x | Faster |
| `bench.matvec.MatView.16.f64` | 60.539 ns | 40.602 ns | 1.491x | Faster |
| `bench.matvec.MatView.2.f32` | 3.248 ns | 7.008 ns | 0.464x | Slower |
| `bench.matvec.MatView.2.f64` | 3.266 ns | 2.927 ns | 1.116x | Faster |
| `bench.matvec.MatView.256.f32` | 33.944 µs | 2.713 µs | 12.513x | Faster |
| `bench.matvec.MatView.256.f64` | 35.131 µs | 4.155 µs | 8.455x | Faster |
| `bench.matvec.MatView.3.f32` | 4.796 ns | 11.134 ns | 0.431x | Slower |
| `bench.matvec.MatView.3.f64` | 5.163 ns | 4.196 ns | 1.231x | Faster |
| `bench.matvec.MatView.32.f32` | 332.350 ns | 122.011 ns | 2.724x | Faster |
| `bench.matvec.MatView.32.f64` | 303.994 ns | 114.268 ns | 2.660x | Faster |
| `bench.matvec.MatView.3x3.dense_random.f32` | 4.795 ns | 10.889 ns | 0.440x | Slower |
| `bench.matvec.MatView.3x3.dense_random.f64` | 4.810 ns | 4.088 ns | 1.177x | Faster |
| `bench.matvec.MatView.3x3.pivot_required.f32` | 4.618 ns | 10.819 ns | 0.427x | Slower |
| `bench.matvec.MatView.3x3.pivot_required.f64` | 4.755 ns | 4.065 ns | 1.170x | Faster |
| `bench.matvec.MatView.3x3.signed_alternating.f32` | 5.414 ns | 11.077 ns | 0.489x | Slower |
| `bench.matvec.MatView.3x3.signed_alternating.f64` | 4.793 ns | 4.037 ns | 1.187x | Faster |
| `bench.matvec.MatView.4.f32` | 6.666 ns | 15.940 ns | 0.418x | Slower |
| `bench.matvec.MatView.4.f64` | 7.018 ns | 5.839 ns | 1.202x | Faster |
| `bench.matvec.MatView.512.f32` | 151.466 µs | 10.632 µs | 14.247x | Faster |
| `bench.matvec.MatView.512.f64` | 145.467 µs | 17.986 µs | 8.088x | Faster |
| `bench.matvec.MatView.6.f32` | 12.607 ns | 26.793 ns | 0.471x | Slower |
| `bench.matvec.MatView.6.f64` | 12.676 ns | 10.100 ns | 1.255x | Faster |
| `bench.matvec.MatView.64.f32` | 1.485 µs | 296.358 ns | 5.010x | Faster |
| `bench.matvec.MatView.64.f64` | 1.565 µs | 290.542 ns | 5.385x | Faster |
| `bench.matvec.MatView.6x6.dense_random.f32` | 11.982 ns | 26.816 ns | 0.447x | Slower |
| `bench.matvec.MatView.6x6.dense_random.f64` | 12.787 ns | 10.165 ns | 1.258x | Faster |
| `bench.matvec.MatView.6x6.pivot_required.f32` | 12.015 ns | 26.422 ns | 0.455x | Slower |
| `bench.matvec.MatView.6x6.pivot_required.f64` | 12.517 ns | 10.072 ns | 1.243x | Faster |
| `bench.matvec.MatView.6x6.signed_alternating.f32` | 12.687 ns | 27.010 ns | 0.470x | Slower |
| `bench.matvec.MatView.6x6.signed_alternating.f64` | 12.665 ns | 9.747 ns | 1.299x | Faster |
| `bench.matvec.MatView.8.f32` | 15.095 ns | 41.342 ns | 0.365x | Slower |
| `bench.matvec.MatView.8.f64` | 23.060 ns | 15.459 ns | 1.492x | Faster |
| `bench.matvecRect.Mat.12x6x3.f32` | 7.748 ns | 7.747 ns | 1.000x | Not significant |
| `bench.matvecRect.Mat.12x6x3.f64` | 12.073 ns | 12.191 ns | 0.990x | Slower |
| `bench.matvecRect.Mat.2x3x4.f32` | 2.716 ns | 3.013 ns | 0.901x | Slower |
| `bench.matvecRect.Mat.2x3x4.f64` | 2.803 ns | 2.796 ns | 1.003x | Not significant |
| `bench.matvecRect.Mat.3x2x3.f32` | 2.984 ns | 3.226 ns | 0.925x | Slower |
| `bench.matvecRect.Mat.3x2x3.f64` | 2.955 ns | 2.808 ns | 1.052x | Faster |
| `bench.matvecRect.Mat.4x8x3.f32` | 6.299 ns | 6.231 ns | 1.011x | Not significant |
| `bench.matvecRect.Mat.4x8x3.f64` | 5.880 ns | 6.662 ns | 0.883x | Slower |
| `bench.matvecRect.Mat.6x12x8.f32` | 11.395 ns | 11.133 ns | 1.024x | Faster |
| `bench.matvecRect.Mat.6x12x8.f64` | 14.618 ns | 14.785 ns | 0.989x | Not significant |
| `bench.matvecRect.MatView.12x6x3.f32` | 7.422 ns | 7.431 ns | 0.999x | Not significant |
| `bench.matvecRect.MatView.12x6x3.f64` | 12.329 ns | 11.885 ns | 1.037x | Faster |
| `bench.matvecRect.MatView.2x3x4.f32` | 2.163 ns | 2.367 ns | 0.914x | Slower |
| `bench.matvecRect.MatView.2x3x4.f64` | 2.148 ns | 2.083 ns | 1.031x | Faster |
| `bench.matvecRect.MatView.3x2x3.f32` | 2.161 ns | 2.187 ns | 0.988x | Slower |
| `bench.matvecRect.MatView.3x2x3.f64` | 2.201 ns | 2.084 ns | 1.056x | Faster |
| `bench.matvecRect.MatView.4x8x3.f32` | 5.562 ns | 5.792 ns | 0.960x | Slower |
| `bench.matvecRect.MatView.4x8x3.f64` | 5.475 ns | 6.599 ns | 0.830x | Slower |
| `bench.matvecRect.MatView.6x12x8.f32` | 11.423 ns | 10.288 ns | 1.110x | Faster |
| `bench.matvecRect.MatView.6x12x8.f64` | 13.475 ns | 14.616 ns | 0.922x | Slower |
| `bench.max.slice.1.f32` | 5.136 ns | 4.740 ns | 1.084x | Faster |
| `bench.max.slice.1.f64` | 4.511 ns | 4.664 ns | 0.967x | Slower |
| `bench.max.slice.1003.f32` | 401.127 ns | 36.332 ns | 11.041x | Faster |
| `bench.max.slice.1003.f64` | 397.445 ns | 73.538 ns | 5.405x | Faster |
| `bench.max.slice.1048576.f32` | 438.734 µs | 43.720 µs | 10.035x | Faster |
| `bench.max.slice.1048576.f64` | 439.509 µs | 86.686 µs | 5.070x | Faster |
| `bench.max.slice.16.f32` | 7.487 ns | 7.720 ns | 0.970x | Slower |
| `bench.max.slice.16.f64` | 6.666 ns | 6.666 ns | 1.000x | Not significant |
| `bench.max.slice.257.f32` | 84.289 ns | 11.243 ns | 7.497x | Faster |
| `bench.max.slice.257.f64` | 81.456 ns | 20.241 ns | 4.024x | Faster |
| `bench.max.slice.3.f32` | 5.777 ns | 5.386 ns | 1.073x | Faster |
| `bench.max.slice.3.f64` | 5.378 ns | 5.377 ns | 1.000x | Not significant |
| `bench.max.slice.31.f32` | 8.547 ns | 7.691 ns | 1.111x | Faster |
| `bench.max.slice.31.f64` | 7.944 ns | 9.220 ns | 0.862x | Slower |
| `bench.max.slice.4096.f32` | 1.684 µs | 151.159 ns | 11.144x | Faster |
| `bench.max.slice.4096.f64` | 1.693 µs | 310.070 ns | 5.461x | Faster |
| `bench.max.slice.64.f32` | 16.952 ns | 8.891 ns | 1.906x | Faster |
| `bench.max.slice.64.f64` | 15.582 ns | 8.313 ns | 1.874x | Faster |
| `bench.max.slice.65537.f32` | 26.957 µs | 2.574 µs | 10.474x | Faster |
| `bench.max.slice.65537.f64` | 27.445 µs | 5.294 µs | 5.184x | Faster |
| `bench.max.slice.7.f32` | 6.610 ns | 6.641 ns | 0.995x | Slower |
| `bench.max.slice.7.f64` | 5.805 ns | 6.023 ns | 0.964x | Slower |
| `bench.maxAbs.slice.3.f32` | 9.461 ns | 9.644 ns | 0.981x | Slower |
| `bench.maxAbs.slice.3.f64` | 9.610 ns | 9.803 ns | 0.980x | Not significant |
| `bench.maxAbs.slice.33.f32` | 12.999 ns | 14.602 ns | 0.890x | Slower |
| `bench.maxAbs.slice.33.f64` | 12.609 ns | 16.362 ns | 0.771x | Slower |
| `bench.maxAbs.slice.4096.f32` | 1.628 µs | 345.514 ns | 4.713x | Faster |
| `bench.maxAbs.slice.4096.f64` | 1.711 µs | 675.218 ns | 2.534x | Faster |
| `bench.maxAbs.slice.65537.f32` | 26.196 µs | 5.500 µs | 4.763x | Faster |
| `bench.maxAbs.slice.65537.f64` | 26.202 µs | 11.517 µs | 2.275x | Faster |
| `bench.mean.slice.3.f32` | 1.709 ns | 1.843 ns | 0.927x | Not significant |
| `bench.mean.slice.3.f64` | 1.564 ns | 1.713 ns | 0.913x | Slower |
| `bench.mean.slice.33.f32` | 5.823 ns | 4.792 ns | 1.215x | Faster |
| `bench.mean.slice.33.f64` | 5.733 ns | 3.009 ns | 1.905x | Faster |
| `bench.mean.slice.4096.f32` | 2.560 µs | 140.014 ns | 18.282x | Faster |
| `bench.mean.slice.4096.f64` | 2.492 µs | 291.010 ns | 8.563x | Faster |
| `bench.mean.slice.65537.f32` | 41.584 µs | 2.566 µs | 16.207x | Faster |
| `bench.mean.slice.65537.f64` | 39.637 µs | 5.206 µs | 7.614x | Faster |
| `bench.min.slice.3.f32` | 3.819 ns | 3.525 ns | 1.084x | Faster |
| `bench.min.slice.3.f64` | 3.360 ns | 3.363 ns | 0.999x | Not significant |
| `bench.min.slice.33.f32` | 6.658 ns | 3.834 ns | 1.737x | Faster |
| `bench.min.slice.33.f64` | 6.375 ns | 4.513 ns | 1.412x | Faster |
| `bench.min.slice.4096.f32` | 1.708 µs | 141.242 ns | 12.094x | Faster |
| `bench.min.slice.4096.f64` | 1.698 µs | 323.560 ns | 5.249x | Faster |
| `bench.min.slice.65537.f32` | 27.598 µs | 2.523 µs | 10.939x | Faster |
| `bench.min.slice.65537.f64` | 26.155 µs | 5.028 µs | 5.202x | Faster |
| `bench.mul.slice.1.f32` | 14.119 ns | 15.060 ns | 0.937x | Slower |
| `bench.mul.slice.1.f64` | 13.980 ns | 15.408 ns | 0.907x | Slower |
| `bench.mul.slice.1003.f32` | 225.845 ns | 43.339 ns | 5.211x | Faster |
| `bench.mul.slice.1003.f64` | 226.134 ns | 73.033 ns | 3.096x | Faster |
| `bench.mul.slice.1048576.f32` | 275.685 µs | 150.057 µs | 1.837x | Faster |
| `bench.mul.slice.1048576.f64` | 627.493 µs | 507.709 µs | 1.236x | Faster |
| `bench.mul.slice.16.f32` | 16.138 ns | 14.548 ns | 1.109x | Faster |
| `bench.mul.slice.16.f64` | 15.938 ns | 15.057 ns | 1.058x | Faster |
| `bench.mul.slice.257.f32` | 67.516 ns | 17.427 ns | 3.874x | Faster |
| `bench.mul.slice.257.f64` | 66.877 ns | 25.216 ns | 2.652x | Faster |
| `bench.mul.slice.3.f32` | 14.260 ns | 15.419 ns | 0.925x | Slower |
| `bench.mul.slice.3.f64` | 14.182 ns | 16.484 ns | 0.860x | Slower |
| `bench.mul.slice.31.f32` | 19.308 ns | 17.222 ns | 1.121x | Faster |
| `bench.mul.slice.31.f64` | 18.807 ns | 18.612 ns | 1.011x | Faster |
| `bench.mul.slice.4096.f32` | 979.916 ns | 314.917 ns | 3.112x | Faster |
| `bench.mul.slice.4096.f64` | 1.024 µs | 627.681 ns | 1.631x | Faster |
| `bench.mul.slice.64.f32` | 26.117 ns | 15.287 ns | 1.708x | Faster |
| `bench.mul.slice.64.f64` | 25.147 ns | 15.264 ns | 1.648x | Faster |
| `bench.mul.slice.65537.f32` | 15.566 µs | 5.470 µs | 2.846x | Faster |
| `bench.mul.slice.65537.f64` | 17.299 µs | 12.655 µs | 1.367x | Faster |
| `bench.mul.slice.7.f32` | 14.920 ns | 16.518 ns | 0.903x | Slower |
| `bench.mul.slice.7.f64` | 15.071 ns | 18.190 ns | 0.829x | Slower |
| `bench.mulMatrix.MatView.128.f32` | 3.737 µs | 1.268 µs | 2.948x | Faster |
| `bench.mulMatrix.MatView.128.f64` | 3.978 µs | 2.611 µs | 1.524x | Faster |
| `bench.mulMatrix.MatView.3.f32` | 7.467 ns | 7.539 ns | 0.990x | Not significant |
| `bench.mulMatrix.MatView.3.f64` | 7.130 ns | 6.884 ns | 1.036x | Faster |
| `bench.mulMatrix.MatView.33.f32` | 230.597 ns | 39.945 ns | 5.773x | Faster |
| `bench.mulMatrix.MatView.33.f64` | 244.960 ns | 80.955 ns | 3.026x | Faster |
| `bench.mulMatrix.MatView.512.f32` | 61.393 µs | 24.646 µs | 2.491x | Faster |
| `bench.mulMatrix.MatView.512.f64` | 68.635 µs | 50.672 µs | 1.355x | Faster |
| `bench.normL1.slice.3.f32` | 5.864 ns | 6.844 ns | 0.857x | Slower |
| `bench.normL1.slice.3.f64` | 6.069 ns | 5.609 ns | 1.082x | Faster |
| `bench.normL1.slice.33.f32` | 11.305 ns | 6.947 ns | 1.627x | Faster |
| `bench.normL1.slice.33.f64` | 10.928 ns | 6.446 ns | 1.695x | Faster |
| `bench.normL1.slice.4096.f32` | 2.563 µs | 176.338 ns | 14.534x | Faster |
| `bench.normL1.slice.4096.f64` | 2.569 µs | 305.491 ns | 8.409x | Faster |
| `bench.normL1.slice.65537.f32` | 40.171 µs | 2.590 µs | 15.513x | Faster |
| `bench.normL1.slice.65537.f64` | 41.241 µs | 5.470 µs | 7.540x | Faster |
| `bench.normL2.Vec.12.f32` | 6.005 ns | 6.434 ns | 0.933x | Slower |
| `bench.normL2.Vec.12.f64` | 6.648 ns | 6.689 ns | 0.994x | Not significant |
| `bench.normL2.Vec.16.f32` | 7.405 ns | 7.175 ns | 1.032x | Faster |
| `bench.normL2.Vec.16.f64` | 7.783 ns | 6.045 ns | 1.288x | Faster |
| `bench.normL2.Vec.2.f32` | 4.501 ns | 4.626 ns | 0.973x | Slower |
| `bench.normL2.Vec.2.f64` | 4.561 ns | 4.591 ns | 0.994x | Slower |
| `bench.normL2.Vec.3.f32` | 4.562 ns | 4.755 ns | 0.959x | Slower |
| `bench.normL2.Vec.3.f64` | 4.735 ns | 4.585 ns | 1.033x | Faster |
| `bench.normL2.Vec.4.f32` | 4.836 ns | 4.957 ns | 0.976x | Slower |
| `bench.normL2.Vec.4.f64` | 4.829 ns | 4.785 ns | 1.009x | Faster |
| `bench.normL2.Vec.6.f32` | 4.998 ns | 5.331 ns | 0.938x | Slower |
| `bench.normL2.Vec.6.f64` | 5.332 ns | 5.392 ns | 0.989x | Slower |
| `bench.normL2.Vec.8.f32` | 5.245 ns | 5.584 ns | 0.939x | Slower |
| `bench.normL2.Vec.8.f64` | 5.452 ns | 5.240 ns | 1.040x | Faster |
| `bench.normL2.slice.3.f32` | 6.805 ns | 6.644 ns | 1.024x | Faster |
| `bench.normL2.slice.3.f64` | 7.519 ns | 7.048 ns | 1.067x | Faster |
| `bench.normL2.slice.33.f32` | 15.408 ns | 10.415 ns | 1.479x | Faster |
| `bench.normL2.slice.33.f64` | 15.608 ns | 9.195 ns | 1.697x | Faster |
| `bench.normL2.slice.4096.f32` | 2.558 µs | 157.033 ns | 16.288x | Faster |
| `bench.normL2.slice.4096.f64` | 2.432 µs | 353.936 ns | 6.872x | Faster |
| `bench.normL2.slice.65537.f32` | 41.584 µs | 2.670 µs | 15.576x | Faster |
| `bench.normL2.slice.65537.f64` | 39.191 µs | 5.420 µs | 7.231x | Faster |
| `bench.normL2Square.slice.3.f32` | 7.254 ns | 7.212 ns | 1.006x | Faster |
| `bench.normL2Square.slice.3.f64` | 7.463 ns | 7.061 ns | 1.057x | Faster |
| `bench.normL2Square.slice.33.f32` | 13.404 ns | 8.255 ns | 1.624x | Faster |
| `bench.normL2Square.slice.33.f64` | 13.180 ns | 7.748 ns | 1.701x | Faster |
| `bench.normL2Square.slice.4096.f32` | 2.591 µs | 161.689 ns | 16.027x | Faster |
| `bench.normL2Square.slice.4096.f64` | 2.604 µs | 325.404 ns | 8.003x | Faster |
| `bench.normL2Square.slice.65537.f32` | 40.203 µs | 2.675 µs | 15.029x | Faster |
| `bench.normL2Square.slice.65537.f64` | 39.481 µs | 5.378 µs | 7.341x | Faster |
| `bench.outer.Mat.12x12.f32` | 16.554 ns | 16.268 ns | 1.018x | Faster |
| `bench.outer.Mat.12x12.f64` | 27.111 ns | 24.874 ns | 1.090x | Faster |
| `bench.outer.Mat.3x3.f32` | 8.706 ns | 8.786 ns | 0.991x | Slower |
| `bench.outer.Mat.3x3.f64` | 9.135 ns | 8.820 ns | 1.036x | Faster |
| `bench.outer.Mat.6x6.f32` | 11.155 ns | 14.680 ns | 0.760x | Slower |
| `bench.outer.Mat.6x6.f64` | 15.329 ns | 14.977 ns | 1.024x | Faster |
| `bench.outer.MatView.128.f32` | 3.603 µs | 476.358 ns | 7.564x | Faster |
| `bench.outer.MatView.128.f64` | 3.734 µs | 940.841 ns | 3.969x | Faster |
| `bench.outer.MatView.12x12.f32` | 44.031 ns | 39.714 ns | 1.109x | Faster |
| `bench.outer.MatView.12x12.f64` | 46.308 ns | 36.954 ns | 1.253x | Faster |
| `bench.outer.MatView.3.f32` | 18.450 ns | 19.000 ns | 0.971x | Slower |
| `bench.outer.MatView.3.f64` | 18.861 ns | 16.859 ns | 1.119x | Faster |
| `bench.outer.MatView.33.f32` | 246.521 ns | 64.656 ns | 3.813x | Faster |
| `bench.outer.MatView.33.f64` | 254.577 ns | 99.958 ns | 2.547x | Faster |
| `bench.outer.MatView.3x3.f32` | 18.039 ns | 19.054 ns | 0.947x | Slower |
| `bench.outer.MatView.3x3.f64` | 19.304 ns | 16.885 ns | 1.143x | Faster |
| `bench.outer.MatView.512.f32` | 57.511 µs | 8.304 µs | 6.926x | Faster |
| `bench.outer.MatView.512.f64` | 58.005 µs | 18.787 µs | 3.088x | Faster |
| `bench.outer.MatView.6x6.f32` | 25.755 ns | 26.915 ns | 0.957x | Slower |
| `bench.outer.MatView.6x6.f64` | 30.664 ns | 19.866 ns | 1.544x | Faster |
| `bench.outerAdd.Mat.12.f32` | 17.084 ns | 19.504 ns | 0.876x | Slower |
| `bench.outerAdd.Mat.12.f64` | 29.859 ns | 52.623 ns | 0.567x | Slower |
| `bench.outerAdd.Mat.2.f32` | 9.621 ns | 9.122 ns | 1.055x | Faster |
| `bench.outerAdd.Mat.2.f64` | 9.838 ns | 9.845 ns | 0.999x | Not significant |
| `bench.outerAdd.Mat.3.f32` | 10.970 ns | 18.887 ns | 0.581x | Slower |
| `bench.outerAdd.Mat.3.f64` | 11.344 ns | 10.845 ns | 1.046x | Faster |
| `bench.outerAdd.Mat.4.f32` | 13.654 ns | 13.635 ns | 1.001x | Not significant |
| `bench.outerAdd.Mat.4.f64` | 14.387 ns | 13.762 ns | 1.045x | Faster |
| `bench.outerAdd.Mat.6.f32` | 14.470 ns | 15.069 ns | 0.960x | Slower |
| `bench.outerAdd.Mat.6.f64` | 16.084 ns | 15.876 ns | 1.013x | Not significant |
| `bench.outerAdd.Mat.8.f32` | 11.003 ns | 15.184 ns | 0.725x | Slower |
| `bench.outerAdd.Mat.8.f64` | 14.786 ns | 24.399 ns | 0.606x | Slower |
| `bench.outerAdd.MatView.12.f32` | 62.070 ns | 52.504 ns | 1.182x | Faster |
| `bench.outerAdd.MatView.12.f64` | 67.354 ns | 45.207 ns | 1.490x | Faster |
| `bench.outerAdd.MatView.128.f32` | 6.054 µs | 1.440 µs | 4.204x | Faster |
| `bench.outerAdd.MatView.128.f64` | 7.232 µs | 2.965 µs | 2.439x | Faster |
| `bench.outerAdd.MatView.2.f32` | 19.449 ns | 20.947 ns | 0.928x | Slower |
| `bench.outerAdd.MatView.2.f64` | 19.470 ns | 19.692 ns | 0.989x | Slower |
| `bench.outerAdd.MatView.3.f32` | 21.003 ns | 23.495 ns | 0.894x | Slower |
| `bench.outerAdd.MatView.3.f64` | 22.052 ns | 20.241 ns | 1.089x | Faster |
| `bench.outerAdd.MatView.33.f32` | 377.540 ns | 107.363 ns | 3.516x | Faster |
| `bench.outerAdd.MatView.33.f64` | 424.562 ns | 182.876 ns | 2.322x | Faster |
| `bench.outerAdd.MatView.4.f32` | 22.600 ns | 27.224 ns | 0.830x | Slower |
| `bench.outerAdd.MatView.4.f64` | 25.046 ns | 20.858 ns | 1.201x | Faster |
| `bench.outerAdd.MatView.512.f32` | 103.906 µs | 27.071 µs | 3.838x | Faster |
| `bench.outerAdd.MatView.512.f64` | 123.826 µs | 53.445 µs | 2.317x | Faster |
| `bench.outerAdd.MatView.6.f32` | 29.504 ns | 37.508 ns | 0.787x | Slower |
| `bench.outerAdd.MatView.6.f64` | 35.728 ns | 24.239 ns | 1.474x | Faster |
| `bench.outerAdd.MatView.8.f32` | 36.135 ns | 32.538 ns | 1.111x | Faster |
| `bench.outerAdd.MatView.8.f64` | 46.663 ns | 26.107 ns | 1.787x | Faster |
| `bench.permute.slice.3.f32` | 17.756 ns | 17.929 ns | 0.990x | Slower |
| `bench.permute.slice.3.f64` | 17.001 ns | 18.138 ns | 0.937x | Slower |
| `bench.permute.slice.33.f32` | 19.527 ns | 20.825 ns | 0.938x | Slower |
| `bench.permute.slice.33.f64` | 18.334 ns | 19.883 ns | 0.922x | Slower |
| `bench.permute.slice.4096.f32` | 1.044 µs | 1.227 µs | 0.851x | Slower |
| `bench.permute.slice.4096.f64` | 1.106 µs | 1.077 µs | 1.028x | Faster |
| `bench.permute.slice.65537.f32` | 35.610 µs | 32.177 µs | 1.107x | Faster |
| `bench.permute.slice.65537.f64` | 36.553 µs | 38.284 µs | 0.955x | Slower |
| `bench.rowops.Mat.12.f32` | 19.869 ns | 22.320 ns | 0.890x | Slower |
| `bench.rowops.Mat.12.f64` | 29.172 ns | 25.549 ns | 1.142x | Faster |
| `bench.rowops.Mat.2.f32` | 14.989 ns | 13.619 ns | 1.101x | Faster |
| `bench.rowops.Mat.2.f64` | 14.710 ns | 14.413 ns | 1.021x | Faster |
| `bench.rowops.Mat.3.f32` | 15.057 ns | 13.757 ns | 1.094x | Faster |
| `bench.rowops.Mat.3.f64` | 15.055 ns | 14.212 ns | 1.059x | Faster |
| `bench.rowops.Mat.4.f32` | 14.891 ns | 13.542 ns | 1.100x | Faster |
| `bench.rowops.Mat.4.f64` | 14.982 ns | 14.631 ns | 1.024x | Faster |
| `bench.rowops.Mat.6.f32` | 16.265 ns | 15.801 ns | 1.029x | Faster |
| `bench.rowops.Mat.6.f64` | 17.725 ns | 17.634 ns | 1.005x | Not significant |
| `bench.rowops.Mat.8.f32` | 14.573 ns | 14.544 ns | 1.002x | Not significant |
| `bench.rowops.Mat.8.f64` | 19.936 ns | 24.252 ns | 0.822x | Slower |
| `bench.rowops.MatView.12.f32` | 22.621 ns | 22.738 ns | 0.995x | Not significant |
| `bench.rowops.MatView.12.f64` | 23.823 ns | 22.918 ns | 1.039x | Faster |
| `bench.rowops.MatView.2.f32` | 20.670 ns | 20.770 ns | 0.995x | Not significant |
| `bench.rowops.MatView.2.f64` | 20.322 ns | 20.907 ns | 0.972x | Slower |
| `bench.rowops.MatView.3.f32` | 20.857 ns | 20.951 ns | 0.996x | Not significant |
| `bench.rowops.MatView.3.f64` | 20.745 ns | 20.988 ns | 0.988x | Slower |
| `bench.rowops.MatView.4.f32` | 21.603 ns | 21.220 ns | 1.018x | Not significant |
| `bench.rowops.MatView.4.f64` | 21.344 ns | 21.041 ns | 1.014x | Not significant |
| `bench.rowops.MatView.6.f32` | 22.479 ns | 21.062 ns | 1.067x | Faster |
| `bench.rowops.MatView.6.f64` | 22.905 ns | 22.459 ns | 1.020x | Faster |
| `bench.rowops.MatView.8.f32` | 22.051 ns | 21.688 ns | 1.017x | Not significant |
| `bench.rowops.MatView.8.f64` | 24.000 ns | 21.612 ns | 1.111x | Faster |
| `bench.rowopsRect.Mat.12x6x3.f32` | 6.179 ns | 4.709 ns | 1.312x | Faster |
| `bench.rowopsRect.Mat.12x6x3.f64` | 15.179 ns | 11.882 ns | 1.277x | Faster |
| `bench.rowopsRect.Mat.2x3x4.f32` | 9.634 ns | 3.227 ns | 2.986x | Faster |
| `bench.rowopsRect.Mat.2x3x4.f64` | 2.944 ns | 2.726 ns | 1.080x | Faster |
| `bench.rowopsRect.Mat.3x2x3.f32` | 2.706 ns | 2.331 ns | 1.161x | Faster |
| `bench.rowopsRect.Mat.3x2x3.f64` | 3.014 ns | 2.749 ns | 1.096x | Faster |
| `bench.rowopsRect.Mat.4x8x3.f32` | 4.064 ns | 4.065 ns | 1.000x | Not significant |
| `bench.rowopsRect.Mat.4x8x3.f64` | 6.743 ns | 9.337 ns | 0.722x | Slower |
| `bench.rowopsRect.Mat.6x12x8.f32` | 9.394 ns | 7.841 ns | 1.198x | Faster |
| `bench.rowopsRect.Mat.6x12x8.f64` | 15.042 ns | 12.933 ns | 1.163x | Faster |
| `bench.rowopsRect.MatView.12x6x3.f32` | 6.160 ns | 4.570 ns | 1.348x | Faster |
| `bench.rowopsRect.MatView.12x6x3.f64` | 14.151 ns | 12.360 ns | 1.145x | Faster |
| `bench.rowopsRect.MatView.2x3x4.f32` | 9.646 ns | 3.177 ns | 3.036x | Faster |
| `bench.rowopsRect.MatView.2x3x4.f64` | 2.995 ns | 2.782 ns | 1.076x | Faster |
| `bench.rowopsRect.MatView.3x2x3.f32` | 2.366 ns | 2.354 ns | 1.005x | Not significant |
| `bench.rowopsRect.MatView.3x2x3.f64` | 2.721 ns | 2.681 ns | 1.015x | Faster |
| `bench.rowopsRect.MatView.4x8x3.f32` | 3.951 ns | 4.043 ns | 0.977x | Not significant |
| `bench.rowopsRect.MatView.4x8x3.f64` | 4.171 ns | 9.760 ns | 0.427x | Slower |
| `bench.rowopsRect.MatView.6x12x8.f32` | 9.094 ns | 7.989 ns | 1.138x | Faster |
| `bench.rowopsRect.MatView.6x12x8.f64` | 12.384 ns | 11.960 ns | 1.035x | Faster |
| `bench.scale.slice.3.f32` | 15.080 ns | 15.712 ns | 0.960x | Slower |
| `bench.scale.slice.3.f64` | 15.547 ns | 16.486 ns | 0.943x | Slower |
| `bench.scale.slice.33.f32` | 17.218 ns | 15.409 ns | 1.117x | Faster |
| `bench.scale.slice.33.f64` | 16.622 ns | 16.203 ns | 1.026x | Faster |
| `bench.scale.slice.4096.f32` | 887.771 ns | 136.630 ns | 6.498x | Faster |
| `bench.scale.slice.4096.f64` | 890.156 ns | 440.865 ns | 2.019x | Faster |
| `bench.scale.slice.65537.f32` | 13.933 µs | 3.509 µs | 3.971x | Faster |
| `bench.scale.slice.65537.f64` | 14.337 µs | 8.494 µs | 1.688x | Faster |
| `bench.scaleMatrix.MatView.128.f32` | 3.497 µs | 845.864 ns | 4.134x | Faster |
| `bench.scaleMatrix.MatView.128.f64` | 3.504 µs | 1.783 µs | 1.965x | Faster |
| `bench.scaleMatrix.MatView.3.f32` | 6.366 ns | 6.660 ns | 0.956x | Slower |
| `bench.scaleMatrix.MatView.3.f64` | 6.493 ns | 6.668 ns | 0.974x | Slower |
| `bench.scaleMatrix.MatView.33.f32` | 226.006 ns | 30.363 ns | 7.443x | Faster |
| `bench.scaleMatrix.MatView.33.f64` | 230.238 ns | 61.687 ns | 3.732x | Faster |
| `bench.scaleMatrix.MatView.512.f32` | 55.113 µs | 16.230 µs | 3.396x | Faster |
| `bench.scaleMatrix.MatView.512.f64` | 54.571 µs | 34.011 µs | 1.605x | Faster |
| `bench.scaleRow.MatView.128.f32` | 877.887 ns | 864.792 ns | 1.015x | Not significant |
| `bench.scaleRow.MatView.128.f64` | 1.802 µs | 1.775 µs | 1.015x | Faster |
| `bench.scaleRow.MatView.3.f32` | 14.716 ns | 14.011 ns | 1.050x | Faster |
| `bench.scaleRow.MatView.3.f64` | 14.308 ns | 14.769 ns | 0.969x | Slower |
| `bench.scaleRow.MatView.33.f32` | 40.293 ns | 34.630 ns | 1.164x | Faster |
| `bench.scaleRow.MatView.33.f64` | 72.103 ns | 67.649 ns | 1.066x | Faster |
| `bench.scaleRow.MatView.512.f32` | 16.554 µs | 16.539 µs | 1.001x | Not significant |
| `bench.scaleRow.MatView.512.f64` | 33.309 µs | 34.363 µs | 0.969x | Slower |
| `bench.stream.NDArray.256.f32` | 122.338 ns | 14.385 ns | 8.505x | Faster |
| `bench.stream.NDArray.256.f64` | 118.531 ns | 17.463 ns | 6.788x | Faster |
| `bench.stream.NDArray.2x4x8x8x8.f32` | 2.500 µs | 139.937 ns | 17.865x | Faster |
| `bench.stream.NDArray.2x4x8x8x8.f64` | 2.557 µs | 303.896 ns | 8.413x | Faster |
| `bench.stream.NDArray.32x32.f32` | 610.066 ns | 39.230 ns | 15.551x | Faster |
| `bench.stream.NDArray.32x32.f64` | 612.629 ns | 53.964 ns | 11.353x | Faster |
| `bench.stream.NDArray.4x8x8x4.f32` | 605.533 ns | 30.302 ns | 19.983x | Faster |
| `bench.stream.NDArray.4x8x8x4.f64` | 614.853 ns | 54.373 ns | 11.308x | Faster |
| `bench.stream.NDArray.4x8x8x8.f32` | 1.241 µs | 64.062 ns | 19.368x | Faster |
| `bench.stream.NDArray.4x8x8x8.f64` | 1.236 µs | 136.822 ns | 9.033x | Faster |
| `bench.stream.NDArray.8x8x16.f32` | 602.860 ns | 30.323 ns | 19.881x | Faster |
| `bench.stream.NDArray.8x8x16.f64` | 603.378 ns | 55.228 ns | 10.925x | Faster |
| `bench.stream.NDArray.8x8x8.f32` | 285.127 ns | 20.411 ns | 13.969x | Faster |
| `bench.stream.NDArray.8x8x8.f64` | 282.744 ns | 28.572 ns | 9.896x | Faster |
| `bench.sub.slice.3.f32` | 13.122 ns | 14.116 ns | 0.930x | Slower |
| `bench.sub.slice.3.f64` | 12.929 ns | 13.888 ns | 0.931x | Slower |
| `bench.sub.slice.33.f32` | 18.199 ns | 13.265 ns | 1.372x | Faster |
| `bench.sub.slice.33.f64` | 17.326 ns | 14.512 ns | 1.194x | Faster |
| `bench.sub.slice.4096.f32` | 980.476 ns | 322.235 ns | 3.043x | Faster |
| `bench.sub.slice.4096.f64` | 1.016 µs | 624.892 ns | 1.625x | Faster |
| `bench.sub.slice.65537.f32` | 15.084 µs | 5.196 µs | 2.903x | Faster |
| `bench.sub.slice.65537.f64` | 17.389 µs | 12.709 µs | 1.368x | Faster |
| `bench.subMatrix.MatView.128.f32` | 3.701 µs | 1.310 µs | 2.825x | Faster |
| `bench.subMatrix.MatView.128.f64` | 4.002 µs | 2.660 µs | 1.505x | Faster |
| `bench.subMatrix.MatView.3.f32` | 5.882 ns | 5.451 ns | 1.079x | Faster |
| `bench.subMatrix.MatView.3.f64` | 5.720 ns | 4.754 ns | 1.203x | Faster |
| `bench.subMatrix.MatView.33.f32` | 230.411 ns | 39.226 ns | 5.874x | Faster |
| `bench.subMatrix.MatView.33.f64` | 241.718 ns | 78.875 ns | 3.065x | Faster |
| `bench.subMatrix.MatView.512.f32` | 62.764 µs | 24.589 µs | 2.553x | Faster |
| `bench.subMatrix.MatView.512.f64` | 66.881 µs | 50.850 µs | 1.315x | Faster |
| `bench.sum.slice.1.f32` | 1.924 ns | 1.919 ns | 1.003x | Not significant |
| `bench.sum.slice.1.f64` | 1.706 ns | 1.926 ns | 0.886x | Slower |
| `bench.sum.slice.1003.f32` | 579.704 ns | 29.585 ns | 19.595x | Faster |
| `bench.sum.slice.1003.f64` | 586.265 ns | 55.371 ns | 10.588x | Faster |
| `bench.sum.slice.1048576.f32` | 661.780 µs | 42.069 µs | 15.731x | Faster |
| `bench.sum.slice.1048576.f64` | 660.982 µs | 81.849 µs | 8.076x | Faster |
| `bench.sum.slice.16.f32` | 2.761 ns | 3.135 ns | 0.881x | Slower |
| `bench.sum.slice.16.f64` | 2.580 ns | 2.476 ns | 1.042x | Faster |
| `bench.sum.slice.257.f32` | 124.851 ns | 8.017 ns | 15.573x | Faster |
| `bench.sum.slice.257.f64` | 125.206 ns | 29.783 ns | 4.204x | Faster |
| `bench.sum.slice.3.f32` | 2.355 ns | 2.282 ns | 1.032x | Faster |
| `bench.sum.slice.3.f64` | 2.188 ns | 2.308 ns | 0.948x | Slower |
| `bench.sum.slice.31.f32` | 5.588 ns | 6.583 ns | 0.849x | Slower |
| `bench.sum.slice.31.f64` | 5.309 ns | 4.320 ns | 1.229x | Faster |
| `bench.sum.slice.4096.f32` | 2.553 µs | 146.800 ns | 17.389x | Faster |
| `bench.sum.slice.4096.f64` | 2.519 µs | 283.741 ns | 8.876x | Faster |
| `bench.sum.slice.64.f32` | 14.749 ns | 4.365 ns | 3.379x | Faster |
| `bench.sum.slice.64.f64` | 14.034 ns | 3.572 ns | 3.929x | Faster |
| `bench.sum.slice.65537.f32` | 41.179 µs | 2.485 µs | 16.569x | Faster |
| `bench.sum.slice.65537.f64` | 39.434 µs | 4.964 µs | 7.945x | Faster |
| `bench.sum.slice.7.f32` | 3.078 ns | 3.153 ns | 0.976x | Slower |
| `bench.sum.slice.7.f64` | 3.109 ns | 3.291 ns | 0.945x | Slower |
| `bench.trace.MatView.128.f32` | 61.156 ns | 32.339 ns | 1.891x | Faster |
| `bench.trace.MatView.128.f64` | 63.407 ns | 32.976 ns | 1.923x | Faster |
| `bench.trace.MatView.3.f32` | 12.084 ns | 11.960 ns | 1.010x | Faster |
| `bench.trace.MatView.3.f64` | 11.899 ns | 11.741 ns | 1.013x | Faster |
| `bench.trace.MatView.33.f32` | 16.589 ns | 15.873 ns | 1.045x | Faster |
| `bench.trace.MatView.33.f64` | 16.882 ns | 15.053 ns | 1.122x | Faster |
| `bench.trace.MatView.512.f32` | 310.127 ns | 152.539 ns | 2.033x | Faster |
| `bench.trace.MatView.512.f64` | 302.144 ns | 192.098 ns | 1.573x | Faster |
| `bench.transpose.Mat.12.f32` | 34.023 ns | 55.748 ns | 0.610x | Slower |
| `bench.transpose.Mat.12.f64` | 60.981 ns | 48.715 ns | 1.252x | Faster |
| `bench.transpose.Mat.2.f32` | 10.904 ns | 9.962 ns | 1.095x | Faster |
| `bench.transpose.Mat.2.f64` | 10.630 ns | 10.913 ns | 0.974x | Slower |
| `bench.transpose.Mat.3.f32` | 10.879 ns | 10.536 ns | 1.033x | Faster |
| `bench.transpose.Mat.3.f64` | 10.904 ns | 10.580 ns | 1.031x | Faster |
| `bench.transpose.Mat.4.f32` | 11.124 ns | 10.158 ns | 1.095x | Faster |
| `bench.transpose.Mat.4.f64` | 10.820 ns | 10.986 ns | 0.985x | Not significant |
| `bench.transpose.Mat.6.f32` | 12.645 ns | 11.218 ns | 1.127x | Faster |
| `bench.transpose.Mat.6.f64` | 16.798 ns | 13.408 ns | 1.253x | Faster |
| `bench.transpose.Mat.8.f32` | 13.474 ns | 12.388 ns | 1.088x | Faster |
| `bench.transpose.Mat.8.f64` | 26.410 ns | 41.471 ns | 0.637x | Slower |
| `bench.transpose.MatView.1024.f32` | 8.297 ms | 290.756 µs | 28.537x | Faster |
| `bench.transpose.MatView.1024.f64` | 7.894 ms | 515.388 µs | 15.316x | Faster |
| `bench.transpose.MatView.12.f32` | 47.680 ns | 46.034 ns | 1.036x | Faster |
| `bench.transpose.MatView.12.f64` | 43.785 ns | 40.733 ns | 1.075x | Faster |
| `bench.transpose.MatView.127.f32` | 3.417 µs | 2.011 µs | 1.699x | Faster |
| `bench.transpose.MatView.127.f64` | 3.671 µs | 2.210 µs | 1.661x | Faster |
| `bench.transpose.MatView.128.f32` | 15.302 µs | 1.557 µs | 9.830x | Faster |
| `bench.transpose.MatView.128.f64` | 22.428 µs | 1.876 µs | 11.957x | Faster |
| `bench.transpose.MatView.16.f32` | 62.243 ns | 40.577 ns | 1.534x | Faster |
| `bench.transpose.MatView.16.f64` | 63.862 ns | 45.343 ns | 1.408x | Faster |
| `bench.transpose.MatView.2.f32` | 20.978 ns | 21.185 ns | 0.990x | Slower |
| `bench.transpose.MatView.2.f64` | 20.578 ns | 21.349 ns | 0.964x | Slower |
| `bench.transpose.MatView.256.f32` | 98.222 µs | 6.524 µs | 15.056x | Faster |
| `bench.transpose.MatView.256.f64` | 178.334 µs | 13.500 µs | 13.210x | Faster |
| `bench.transpose.MatView.3.f32` | 23.107 ns | 23.260 ns | 0.993x | Not significant |
| `bench.transpose.MatView.3.f64` | 23.110 ns | 22.854 ns | 1.011x | Faster |
| `bench.transpose.MatView.32.f32` | 223.898 ns | 106.410 ns | 2.104x | Faster |
| `bench.transpose.MatView.32.f64` | 228.167 ns | 121.643 ns | 1.876x | Faster |
| `bench.transpose.MatView.4.f32` | 26.922 ns | 24.721 ns | 1.089x | Faster |
| `bench.transpose.MatView.4.f64` | 25.195 ns | 25.398 ns | 0.992x | Not significant |
| `bench.transpose.MatView.512.f32` | 784.096 µs | 39.107 µs | 20.050x | Faster |
| `bench.transpose.MatView.512.f64` | 1.977 ms | 149.432 µs | 13.229x | Faster |
| `bench.transpose.MatView.6.f32` | 35.967 ns | 30.793 ns | 1.168x | Faster |
| `bench.transpose.MatView.6.f64` | 30.838 ns | 31.932 ns | 0.966x | Slower |
| `bench.transpose.MatView.64.f32` | 870.636 ns | 394.526 ns | 2.207x | Faster |
| `bench.transpose.MatView.64.f64` | 2.963 µs | 481.444 ns | 6.154x | Faster |
| `bench.transpose.MatView.8.f32` | 26.823 ns | 29.878 ns | 0.898x | Slower |
| `bench.transpose.MatView.8.f64` | 26.506 ns | 25.971 ns | 1.021x | Faster |
| `bench.transposeRect.Mat.12x6x3.f32` | 10.907 ns | 10.412 ns | 1.048x | Not significant |
| `bench.transposeRect.Mat.12x6x3.f64` | 12.696 ns | 11.823 ns | 1.074x | Faster |
| `bench.transposeRect.Mat.2x3x4.f32` | 2.400 ns | 2.157 ns | 1.113x | Faster |
| `bench.transposeRect.Mat.2x3x4.f64` | 2.803 ns | 2.362 ns | 1.187x | Faster |
| `bench.transposeRect.Mat.3x2x3.f32` | 2.295 ns | 2.164 ns | 1.061x | Faster |
| `bench.transposeRect.Mat.3x2x3.f64` | 2.710 ns | 2.581 ns | 1.050x | Faster |
| `bench.transposeRect.Mat.4x8x3.f32` | 4.841 ns | 3.568 ns | 1.357x | Faster |
| `bench.transposeRect.Mat.4x8x3.f64` | 5.908 ns | 5.135 ns | 1.151x | Faster |
| `bench.transposeRect.Mat.6x12x8.f32` | 8.900 ns | 10.894 ns | 0.817x | Slower |
| `bench.transposeRect.Mat.6x12x8.f64` | 18.723 ns | 18.868 ns | 0.992x | Slower |
| `bench.transposeRect.MatView.12x6x3.f32` | 9.297 ns | 10.273 ns | 0.905x | Slower |
| `bench.transposeRect.MatView.12x6x3.f64` | 10.967 ns | 9.777 ns | 1.122x | Faster |
| `bench.transposeRect.MatView.2x3x4.f32` | 2.567 ns | 2.139 ns | 1.200x | Faster |
| `bench.transposeRect.MatView.2x3x4.f64` | 2.575 ns | 2.359 ns | 1.092x | Faster |
| `bench.transposeRect.MatView.3x2x3.f32` | 2.505 ns | 2.140 ns | 1.171x | Faster |
| `bench.transposeRect.MatView.3x2x3.f64` | 2.563 ns | 2.468 ns | 1.038x | Faster |
| `bench.transposeRect.MatView.4x8x3.f32` | 4.295 ns | 3.318 ns | 1.295x | Faster |
| `bench.transposeRect.MatView.4x8x3.f64` | 5.159 ns | 4.701 ns | 1.097x | Faster |
| `bench.transposeRect.MatView.6x12x8.f32` | 8.199 ns | 9.310 ns | 0.881x | Slower |
| `bench.transposeRect.MatView.6x12x8.f64` | 16.151 ns | 16.177 ns | 0.998x | Not significant |

## Data and reproduction

- Per-case CSV: `benchmarks/results/zig-simd-512.ranksum.csv` (machine-local, gitignored).
- Full statistical JSON: `benchmarks/results/zig-simd-512.ranksum.json` (machine-local, gitignored).
- Run benchmarks: `.venv/bin/python tools/run_simd_benchmarks.py --label-prefix zig-simd-512 --simd-bits 512 --samples 10 --target-ms 10 --include-slow`
- Generate report: `.venv/bin/python tools/analyze_simd_performance.py --prefix zig-simd-512 --bits 512`
