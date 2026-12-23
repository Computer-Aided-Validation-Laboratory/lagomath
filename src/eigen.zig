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
const SolveError = @import("linsolve.zig").SolveError;
const Rotation = @import("jacobi.zig").Rotation;

pub fn SymEigenStack(comptime N: usize, comptime T: type) type {
    return struct { values: Vec(N, T), vectors: Mat(N, N, T) };
}

pub fn eigenSymStack(comptime N: usize, comptime T: type, a: Mat(N, N, T)) SolveError!SymEigenStack(N, T) {
    var q = Mat(N, N, T).initIdentity();
    const values = try decompose(N, T, a, &q);
    return .{ .values = values, .vectors = q };
}

pub fn eigenValuesSymStack(comptime N: usize, comptime T: type, a: Mat(N, N, T)) SolveError!Vec(N, T) {
    return decompose(N, T, a, null);
}

fn decompose(comptime N: usize, comptime T: type, input: Mat(N, N, T), vectors: ?*Mat(N, N, T)) SolveError!Vec(N, T) {
    if (N == 0 or (T != f32 and T != f64)) @compileError("Expected positive dimension and f32 or f64");
    var scale: T = 0;
    var diagonal = true;
    for (input.mat, 0..) |row, i| {
        for (row, 0..) |x, j| {
            if (!std.math.isFinite(x)) return error.NonFiniteInput;
            if (j > i and x != 0) diagonal = false;
            if (j >= i) scale = @max(scale, @abs(x));
        }
    }
    // Preserve even the smallest diagonal entries across extreme exponent ranges.
    if (diagonal) scale = 1;
    var a: Mat(N, N, T) = undefined;
    for (0..N) |i| for (i..N) |j| {
        a.mat[i][j] = input.mat[i][j] / scale;
        a.mat[j][i] = a.mat[i][j];
    };
    const tol = std.math.floatEps(T) * N;
    var sweeps: usize = 0;
    while (!diagonal) {
        if (N >= 3) {
            var off: T = 0;
            for (0..N) |i| for (i + 1..N) |j| {
                off += a.mat[i][j] * a.mat[i][j];
            };
            if (2 * off <= tol * tol) break;
            if (sweeps == 50) return error.NoConvergence;
            sweeps += 1;
        }
        for (0..N) |p| for (p + 1..N) |q| {
            const b = a.mat[p][q];
            if (b == 0) continue;
            // A single analytical rotation diagonalises the 2x2 case.
            const r = Rotation(T).init((a.mat[q][q] - a.mat[p][p]) * 0.5, b);
            a.mat[p][p] -= r.t * b;
            a.mat[q][q] += r.t * b;
            a.mat[p][q] = 0;
            a.mat[q][p] = 0;
            for (0..N) |k| {
                if (vectors) |v| r.apply(&v.mat[k][p], &v.mat[k][q]);
                if (k == p or k == q) continue;
                r.apply(&a.mat[k][p], &a.mat[k][q]);
                a.mat[p][k] = a.mat[k][p];
                a.mat[q][k] = a.mat[k][q];
            }
        };
        if (N <= 2) break;
    }
    var values: Vec(N, T) = undefined;
    for (0..N) |i| {
        values.vec[i] = a.mat[i][i] * scale;
        if (!std.math.isFinite(values.vec[i])) return error.Overflow;
        var j = i;
        while (j > 0 and values.vec[j] < values.vec[j - 1]) : (j -= 1) {
            std.mem.swap(T, &values.vec[j], &values.vec[j - 1]);
            if (vectors) |v| for (&v.mat) |*row| {
                std.mem.swap(T, &row[j], &row[j - 1]);
            };
        }
    }
    return values;
}
