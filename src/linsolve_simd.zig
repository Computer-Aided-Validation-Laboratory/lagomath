// --------------------------------------------------------------------------------------
// Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
//
// Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
// Licensed under the MIT License (see LICENSE file for details)
//
// Authors: scepticalrabbit (Lloyd Fletcher)
// --------------------------------------------------------------------------------------

const scalar = @import("linsolve.zig");
pub const SolveError = scalar.SolveError;
pub const gauss = @import("gauss_simd.zig");
pub const lu = @import("lu_simd.zig");
pub const cholesky = @import("cholesky_simd.zig");
pub const solveGaussStackSIMD = gauss.solveStackSIMD;
pub const solveGaussSliceSIMD = gauss.solveSliceSIMD;
pub const LUStackSIMD = lu.LUStackSIMD;
pub const factorLUStackSIMD = lu.factorLUStackSIMD;
pub const factorLUSliceSIMD = lu.factorLUSliceSIMD;
pub const solveLUFactoredStackSIMD = lu.solveLUFactoredStackSIMD;
pub const solveLUFactoredSliceSIMD = lu.solveLUFactoredSliceSIMD;
pub const solveLUStackSIMD = lu.solveLUStackSIMD;
pub const solveLUSliceSIMD = lu.solveLUSliceSIMD;
pub const CholeskyStackSIMD = cholesky.CholeskyStackSIMD;
pub const factorCholeskyStackSIMD = cholesky.factorCholeskyStackSIMD;
pub const factorCholeskySliceSIMD = cholesky.factorCholeskySliceSIMD;
pub const solveCholeskyFactoredStackSIMD = cholesky.solveCholeskyFactoredStackSIMD;
pub const solveCholeskyFactoredSliceSIMD = cholesky.solveCholeskyFactoredSliceSIMD;
pub const solveCholeskyStackSIMD = cholesky.solveCholeskyStackSIMD;
pub const solveCholeskySliceSIMD = cholesky.solveCholeskySliceSIMD;
pub const solveGaussMatSIMD = gauss.solveMatSIMD;
pub const solveGaussMatViewSIMD = gauss.solveMatViewSIMD;
pub const solveGaussStackCheckedSIMD = gauss.solveStackCheckedSIMD;
pub const solveGaussSliceCheckedSIMD = gauss.solveSliceCheckedSIMD;
pub const solveGaussMatCheckedSIMD = gauss.solveMatCheckedSIMD;
pub const solveGaussMatViewCheckedSIMD = gauss.solveMatViewCheckedSIMD;
pub const factorLUMatSIMD = lu.factorLUMatSIMD;
pub const solveLUFactoredMatSIMD = lu.solveLUFactoredMatSIMD;
pub const solveLUMatSIMD = lu.solveLUMatSIMD;
pub const factorLUMatViewSIMD = lu.factorLUMatViewSIMD;
pub const solveLUFactoredMatViewSIMD = lu.solveLUFactoredMatViewSIMD;
pub const solveLUMatViewSIMD = lu.solveLUMatViewSIMD;
pub const solveLUFactoredStackCheckedSIMD = lu.solveLUFactoredStackCheckedSIMD;
pub const solveLUStackCheckedSIMD = lu.solveLUStackCheckedSIMD;
pub const factorLUSliceCheckedSIMD = lu.factorLUSliceCheckedSIMD;
pub const solveLUFactoredSliceCheckedSIMD = lu.solveLUFactoredSliceCheckedSIMD;
pub const solveLUSliceCheckedSIMD = lu.solveLUSliceCheckedSIMD;
pub const solveLUFactoredMatCheckedSIMD = lu.solveLUFactoredMatCheckedSIMD;
pub const solveLUMatCheckedSIMD = lu.solveLUMatCheckedSIMD;
pub const factorLUMatViewCheckedSIMD = lu.factorLUMatViewCheckedSIMD;
pub const solveLUFactoredMatViewCheckedSIMD = lu.solveLUFactoredMatViewCheckedSIMD;
pub const solveLUMatViewCheckedSIMD = lu.solveLUMatViewCheckedSIMD;
pub const factorCholeskyMatSIMD = cholesky.factorCholeskyMatSIMD;
pub const solveCholeskyFactoredMatSIMD = cholesky.solveCholeskyFactoredMatSIMD;
pub const solveCholeskyMatSIMD = cholesky.solveCholeskyMatSIMD;
pub const factorCholeskyMatViewSIMD = cholesky.factorCholeskyMatViewSIMD;
pub const solveCholeskyFactoredMatViewSIMD = cholesky.solveCholeskyFactoredMatViewSIMD;
pub const solveCholeskyMatViewSIMD = cholesky.solveCholeskyMatViewSIMD;
pub const solveCholeskyFactoredStackCheckedSIMD = cholesky.solveCholeskyFactoredStackCheckedSIMD;
pub const solveCholeskyStackCheckedSIMD = cholesky.solveCholeskyStackCheckedSIMD;
pub const factorCholeskySliceCheckedSIMD = cholesky.factorCholeskySliceCheckedSIMD;
pub const solveCholeskyFactoredSliceCheckedSIMD = cholesky.solveCholeskyFactoredSliceCheckedSIMD;
pub const solveCholeskySliceCheckedSIMD = cholesky.solveCholeskySliceCheckedSIMD;
pub const solveCholeskyFactoredMatCheckedSIMD = cholesky.solveCholeskyFactoredMatCheckedSIMD;
pub const solveCholeskyMatCheckedSIMD = cholesky.solveCholeskyMatCheckedSIMD;
pub const factorCholeskyMatViewCheckedSIMD = cholesky.factorCholeskyMatViewCheckedSIMD;
pub const solveCholeskyFactoredMatViewCheckedSIMD = cholesky.solveCholeskyFactoredMatViewCheckedSIMD;
pub const solveCholeskyMatViewCheckedSIMD = cholesky.solveCholeskyMatViewCheckedSIMD;
pub const factorLUMatCheckedSIMD = lu.factorLUMatCheckedSIMD;
pub const factorCholeskyMatCheckedSIMD = cholesky.factorCholeskyMatCheckedSIMD;
pub const LUSIMD = lu.LUStackSIMD;
pub const CholeskySIMD = cholesky.CholeskyStackSIMD;
