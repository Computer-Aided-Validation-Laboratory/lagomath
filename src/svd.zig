// --------------------------------------------------------------------------------------
// Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
//
// Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
// Licensed under the MIT License (see LICENSE file for details)
//
// Authors: scepticalrabbit (Lloyd Fletcher)
// --------------------------------------------------------------------------------------

const std = @import("std");
const Mat = @import("mattype.zig").Mat;
const Vec = @import("vectype.zig").Vec;
const Rotation = @import("jacobi.zig").Rotation;
const SolveError = @import("linsolve.zig").SolveError;

pub fn smallestRightSingularVecStack(comptime M: usize, comptime N: usize, comptime T: type, input: Mat(M, N, T)) SolveError!Vec(N, T) {
    if (M == 0 or N == 0 or (T != f32 and T != f64)) @compileError("Expected positive dimensions and f32 or f64");
    var scale: T = 0;
    for (input.mat) |row| for (row) |x| {
        if (!std.math.isFinite(x)) return error.NonFiniteInput;
        scale = @max(scale, @abs(x));
    };
    var v = Mat(N, N, T).initIdentity();
    if (scale == 0) return .{ .vec = v.mat[0] };
    var a = input;
    for (&a.mat) |*row| for (row) |*x| {
        x.* /= scale;
    };

    if (M < N) {
        if (rightNull(M, N, T, &a)) |v_null| return v_null;
    }
    const eps = std.math.floatEps(T);
    const floor = eps * eps * eps * eps;
    for (0..50) |_| {
        var changed = false;
        for (0..N) |p| for (p + 1..N) |q| {
            var pp: T = 0;
            var qq: T = 0;
            var pq: T = 0;
            for (a.mat) |row| {
                pp += row[p] * row[p];
                qq += row[q] * row[q];
                pq += row[p] * row[q];
            }
            if (@min(pp, qq) <= floor or @abs(pq) <= eps * @sqrt(pp) * @sqrt(qq)) continue;
            const r = Rotation(T).init((qq - pp) * 0.5, pq);
            for (&a.mat) |*row| r.apply(&row[p], &row[q]);
            for (&v.mat) |*row| r.apply(&row[p], &row[q]);
            changed = true;
        };
        if (!changed) break;
    } else return error.NoConvergence;

    var index: usize = 0;
    var best = std.math.inf(T);
    for (0..N) |j| {
        var length: T = 0;
        for (a.mat) |row| length = std.math.hypot(length, row[j]);
        if (length < best) {
            best = length;
            index = j;
        }
    }
    var result: Vec(N, T) = undefined;
    var norm: T = 0;
    for (v.mat, 0..) |row, i| {
        result.vec[i] = row[index];
        norm += row[index] * row[index];
    }
    for (&result.vec) |*x| x.* /= @sqrt(norm);
    return result;
}

// For M < N the minimum is exactly zero. Factor A = L Q by reflecting
// rows, then recover just the last column of Q^T in reverse order.
fn rightNull(comptime M: usize, comptime N: usize, comptime T: type, a: *Mat(M, N, T)) ?Vec(N, T) {
    // Equilibrate columns before factoring DLT matrices with mixed units.
    // Unscale the null vector before normalising it.
    var scales: [N]T = @splat(0);
    for (a.mat) |row| for (row, 0..) |x, j| {
        scales[j] = @max(scales[j], @abs(x));
    };
    var min_scale: T = 1;
    for (scales, 0..) |scale, j| {
        if (scale == 0) {
            var axis = Vec(N, T).initZeros();
            axis.vec[j] = 1;
            return axis;
        }
        min_scale = @min(min_scale, scale);
    }
    // Fall back to Jacobi when unscaling would need a subnormal divisor.
    if (min_scale < std.math.floatMin(T)) return null;
    for (&a.mat) |*row| for (row, 0..) |*x, j| {
        x.* /= scales[j];
    };
    var tau: [M]T = undefined;
    for (0..M) |i| {
        const row = &a.mat[i];
        var square: T = 0;
        for (i..N) |j| square += row[j] * row[j];
        if (square == 0) {
            tau[i] = 0;
            continue;
        }
        const beta = -std.math.copysign(@sqrt(square), row[i]);
        tau[i] = 1 - row[i] / beta;
        const divisor = row[i] - beta;
        row[i] = 1;
        for (i + 1..N) |j| row[j] /= divisor;
        for (i + 1..M) |r| {
            var dot: T = 0;
            for (i..N) |j| dot += row[j] * a.mat[r][j];
            for (i..N) |j| a.mat[r][j] -= tau[i] * dot * row[j];
        }
    }
    var v = Vec(N, T).initZeros();
    v.vec[N - 1] = 1;
    var i: usize = M;
    while (i > 0) {
        i -= 1;
        var dot: T = 0;
        for (i..N) |j| dot += a.mat[i][j] * v.vec[j];
        for (i..N) |j| v.vec[j] -= tau[i] * dot * a.mat[i][j];
    }
    var largest: T = 0;
    for (&v.vec, scales) |*x, scale| {
        x.* *= min_scale / scale;
        largest = @max(largest, @abs(x.*));
    }
    for (&v.vec) |*x| x.* /= largest;
    var square: T = 0;
    for (v.vec) |x| square += x * x;
    for (&v.vec) |*x| x.* /= @sqrt(square);
    return v;
}
