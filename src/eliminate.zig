// --------------------------------------------------------------------------------------
// Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
//
// Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
// Licensed under the MIT License (see LICENSE file for details)
//
// Authors: scepticalrabbit (Lloyd Fletcher)
// --------------------------------------------------------------------------------------

const std = @import("std");

// Gaussian elimination updates the RHS directly. LU saves the multipliers
// below the diagonal and applies row swaps to the permutation instead.
const Method = enum { gauss, lu };

// Partial pivoting bounds the growth of each elimination step by two.
// Leave headroom for all steps, including on large finite right-hand sides.
pub fn needsScaling(comptime N: usize, comptime T: type, magnitude: T, rhs: [N]T) bool {
    if (N > 16) return true;
    const limit = std.math.floatMax(T) / @as(T, 1 << N);
    var rhs_max: T = 0;
    inline for (rhs) |elem| {
        rhs_max = @max(rhs_max, @abs(elem));
    }
    return rhs_max > limit or
        magnitude < @sqrt(std.math.floatMin(T)) or
        magnitude > @sqrt(std.math.floatMax(T));
}

pub fn run(comptime N: usize, comptime T: type, a: *[N][N]T, side: anytype, tol: T, comptime method: Method) error{SingularMatrix}!void {
    if (N <= 16) {
        @setEvalBranchQuota(10000);
        inline for (0..N) |k| try step(N, T, a, side, tol, method, k);
    } else {
        for (0..N) |k| try step(N, T, a, side, tol, method, k);
    }
}

inline fn step(comptime N: usize, comptime T: type, a: *[N][N]T, side: anytype, tol: T, comptime method: Method, k: usize) error{SingularMatrix}!void {
    var pivot = k;
    var best = @abs(a[k][k]);
    for (k + 1..N) |r| {
        const x = @abs(a[r][k]);
        if (x > best) {
            best = x;
            pivot = r;
        }
    }
    if (best <= tol) return error.SingularMatrix;
    if (N <= 12) {
        inline for (k + 1..N) |rr| {
            if (pivot == rr) {
                std.mem.swap([N]T, &a[k], &a[rr]);
                std.mem.swap(@TypeOf(side[k]), &side[k], &side[rr]);
            }
        }
    } else if (pivot != k) {
        std.mem.swap([N]T, &a[k], &a[pivot]);
        std.mem.swap(@TypeOf(side[k]), &side[k], &side[pivot]);
    }
    const diag = a[k][k];
    const inverse = 1 / diag;
    for (k + 1..N) |r| {
        const mult = if (N <= 4) a[r][k] / diag else a[r][k] * inverse;
        for (k + 1..N) |c| a[r][c] = @mulAdd(T, -mult, a[k][c], a[r][c]);
        if (method == .gauss) {
            side[r] = @mulAdd(T, -mult, side[k], side[r]);
        } else {
            a[r][k] = mult;
        }
    }
}

pub fn backward(comptime N: usize, comptime T: type, a: *const [N][N]T, b: *[N]T) void {
    if (N <= 16) {
        inline for (0..N) |offset| {
            const k = N - 1 - offset;
            b[k] /= a[k][k];
            inline for (0..k) |r| b[r] = @mulAdd(T, -a[r][k], b[k], b[r]);
        }
    } else {
        var i: usize = N;
        while (i > 0) {
            i -= 1;
            for (i + 1..N) |j| b[i] -= a[i][j] * b[j];
            b[i] /= a[i][i];
        }
    }
}
