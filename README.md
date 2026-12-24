<h1 align="center">Lagomath</h1>

<p align="center"><strong>Fast, general purpose numerical computing in Zig. For rabbits.</strong></p>

<p align="center">
  <a href="https://ziglang.org/download/"><img src="https://img.shields.io/badge/Zig-0.17.1-F7A41D?logo=zig&amp;logoColor=white" alt="Zig 0.17.1"></a>
  <a href="https://github.com/Computer-Aided-Validation-Laboratory/lagomath/actions/workflows/ci.yml"><img src="https://github.com/Computer-Aided-Validation-Laboratory/lagomath/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/Computer-Aided-Validation-Laboratory/lagomath/releases/latest"><img src="https://img.shields.io/github/v/release/Computer-Aided-Validation-Laboratory/lagomath" alt="Latest release"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue" alt="MIT license"></a>
</p>

Lagomath is a source-only Zig library for vector, matrix, and array operations,
linear solves, and matrix decompositions. Its public module is
[`src/lagomath.zig`](./src/lagomath.zig), imported as `lagomath`.
It uses Zig 0.17.1. Python supports repository verification and benchmarks.
The C ABI is optional.

`Vec` and `Mat` store fixed-size values inline. `VecView` and `MatView`
borrow caller-supplied storage. Numerical kernels use caller-provided output
and scratch space. Lagomath provides Gaussian elimination, LU, and Cholesky
solvers. LU and Cholesky factors can be reused across right-hand sides.

## Quickstart

```zig
const lm = @import("lagomath");
const Vec3 = lm.Vec(3, f64);
const v = Vec3.initSlice(&.{ 3, 4, 0 });
const length = v.normL2();
```

Use `lm.vecops`, `lm.matops`, `lm.rowops` and `lm.linsolve` for operations, including the `Checked` suffix. All vector representations provide `normL1`, `normL2` and `normL2Square`.

Standard kernels assert invariants and assume finite input for performance. Standard solvers return legitimate numerical failures. `Checked` variants of functions additionally validate input/storage and return errors. The optional C ABI always validates its arguments.

## Setup as a Zig dependency

### Pin a release

Add Lagomath to the consumer project's `build.zig.zon`. This example pins
the [`v2026.12.1` release](https://github.com/Computer-Aided-Validation-Laboratory/lagomath/releases/tag/v2026.12.1)
with its Zig package hash:

```zig
.dependencies = .{
    .lagomath = .{
        .url = "git+https://github.com/Computer-Aided-Validation-Laboratory/lagomath.git#v2026.12.1",
        .hash = "lagomath-2026.12.1-pAJCPFtOaABlshbK6y1hAGvDxvi0FFRmCv3k_WSVDNMh",
    },
},
```

In the consumer's `build.zig`, add the dependency module to the executable
or library that imports it:

```zig
const lagomath = b.dependency("lagomath", .{
    .target = target,
    .optimize = optimize,
});
exe.root_module.addImport("lagomath", lagomath.module("lagomath"));
```

Use `@import("lagomath")` in the consumer's source. An ordinary `zig build`
fetches and verifies the pinned release.

### Use an editable checkout

Keep the release pin in the manifest and clone Lagomath next to the consumer
project. From the consumer checkout, point Zig at the sibling directory:

```sh
zig build --fork=../lagomath
```

Add your usual build targets and flags after the override. Zig uses the
local checkout, including uncommitted edits, for that invocation. In a
project that gets Lagomath through Luca, use the same fork override for
Lagomath and add `--fork=../luca-render` when you also want to use local
Luca changes. A build without forks uses the release pins again.

The [consumer example](integration/consumer) shows how to wire the public
module into a separate build. Its manifest points at this checkout so it can
exercise the source tree directly.

## Examples and ownership

The [nine numbered examples](examples/zig/) cover types, borrowed views,
arrays, vector and matrix operations, row operations, Gaussian elimination,
LU reuse, and Cholesky reuse. Each example imports `lagomath` as `lm`.

```sh
zig build run-example
zig build examples
zig build run-ex07_GAUSS
```

`NDArray` requires at least one axis and positive axis lengths. `init`
borrows the caller's element buffer and allocates shape and stride metadata.
`initFlat` and `dupe` also allocate the element buffer. Free that buffer
separately from `deinit`, which releases the metadata.
[The array example](examples/zig/ex03_NDARRAY.zig) demonstrates cleanup.

The public module exposes the scalar and SIMD operation namespaces.
Legacy names such as `VecStack`, `MatStack`, `VecSlice`, and `MatSlice`
remain available as aliases. Use `Vec`, `Mat`, `VecView`, and `MatView`
for new code.

## Testing

Run from the Lagomath checkout. The `test` and `test-unit` build targets
run the Zig unit tests. `test-verbose` prints individual test results.

```sh
zig fmt --check src/ build.zig build.zig.zon examples/ integration/
zig build test-unit -Doptimize=Debug
zig build test-unit -Doptimize=ReleaseFast
zig build test-verbose
zig build run --build-file integration/consumer/build.zig -Doptimize=Debug
zig build run --build-file integration/consumer/build.zig -Doptimize=ReleaseFast
```

See the [developer guide](dev/README.md) for shared numerical fixtures,
C ABI and SIMD verification, and performance benchmarks.

## Maths feature reference

The entry points below use `const lm = @import("lagomath");`. Follow the
public exports in [`src/lagomath.zig`](src/lagomath.zig) for signatures and
additional variants.

### Primitives

| Feature | Entry point |
| --- | --- |
| Fixed-size vector with inline storage | `lm.Vec(N, T).initSlice`, `lm.initVec2`, `lm.initVec3` |
| Borrowed vector view | `lm.VecView(T).init` |
| Fixed-size matrix with inline storage | `lm.Mat(R, C, T).initRows`, `lm.Mat(R, C, T).initIdentity` for square matrices |
| Borrowed row-major matrix view | `lm.MatView(T).init` |
| Multidimensional array | `lm.NDArray(T).init` wraps a buffer, and `lm.NDArray(T).initFlat` allocates one |

### Scalar operations and solvers

| Feature | Entry point |
| --- | --- |
| Slice arithmetic and reductions | `lm.sliceops.add`, `lm.sliceops.mul`, `lm.sliceops.sum`, `lm.sliceops.min`, `lm.sliceops.max` |
| Vector dot product | `lm.vecops.dotVec`, `lm.vecops.dotVecView` |
| Vector norms | `lm.vecops.normL1Vec`, `lm.vecops.normL2Vec`, `lm.vecops.normL2SquareVec` |
| Scaled vector addition and 3D cross product | `lm.vecops.axpyVec`, `lm.vecops.axpyVecView`, `lm.Vec3Ops.cross` |
| Matrix–vector and matrix–matrix products | `lm.matops.mulVecMat`, `lm.matops.mulMatMat`, `lm.matops.mulVecMatView`, `lm.matops.mulMatMatView` |
| Outer product and Frobenius norm | `lm.matops.outerMat`, `lm.matops.frobeniusNormMat` |
| Transpose | `lm.Mat(R, C, T).transpose`, `lm.MatView(T).transpose` |
| Determinant and checked inverse for 2×2, 3×3, and 4×4 matrices | `lm.Mat22Ops.det`, `lm.Mat22Ops.invChecked` and the corresponding methods on `lm.Mat33Ops` and `lm.Mat44Ops` |
| Row swaps, scaling, and scaled row addition | `lm.rowops.swapRowsMat`, `lm.rowops.scaleRowMat`, `lm.rowops.addScaledRowMat` |
| Permute a vector | `lm.rowops.applyPermutationVec`, `lm.rowops.applyPermutationVecView` |
| Elementwise N-dimensional array arithmetic | `lm.NDArrayOps(T).add`, `lm.NDArrayOps(T).mulElemWise` |
| Gaussian elimination | `lm.linsolve.solveGaussMat`, `lm.linsolve.solveGaussMatView` |
| LU factorisation and reuse | `lm.linsolve.factorLUMat`, `lm.linsolve.solveLUFactoredMat` |
| Cholesky factorisation and reuse | `lm.linsolve.factorCholeskyMat`, `lm.linsolve.solveCholeskyFactoredMat` |
| Least squares with column-pivoted QR | `lm.linsolve.solveLeastSquaresColPivQR` |
| Symmetric eigenvalues and eigenvectors | `lm.linsolve.eigenValuesSymStack`, `lm.linsolve.eigenSymStack` |
| Smallest right singular vector | `lm.linsolve.smallestRightSingularVecStack` |

### Explicit SIMD operations

| Feature | Entry point |
| --- | --- |
| Slice and vector dot products | `lm.sliceops_simd.dotSIMD`, `lm.vecops_simd.dotVecSIMD`, `lm.vecops_simd.dotVecViewSIMD` |
| Matrix multiply and transpose | `lm.matops_simd.mulMatMatSIMD`, `lm.matops_simd.transposeMatSIMD` |
| Matrix row operations and small-matrix inverse | `lm.rowops_simd.addScaledRowMatViewSIMD`, `lm.smallmatops_simd.invMatCheckedSIMD` |
| Array arithmetic | `lm.ndarrayops_simd.addNDArraySIMD`, `lm.ndarrayops_simd.mulElemWiseNDArraySIMD` |
| Gaussian elimination, LU, and Cholesky | `lm.linsolve_simd.solveGaussMatSIMD`, `lm.linsolve_simd.solveLUMatSIMD`, `lm.linsolve_simd.solveCholeskyMatSIMD` |
| Sine and cosine approximations | `lm.maths_simd.sinApproxSIMD`, `lm.maths_simd.cosApproxSIMD`, `lm.maths_simd.sinCosApproxSIMD` |
