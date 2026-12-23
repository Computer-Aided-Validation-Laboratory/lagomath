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

    // Rotating all N columns keeps the full right basis for wide matrices.
    // Implicit zero rows would contribute nothing to the dot products.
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
