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

fn decompose(comptime N: usize, comptime T: type, input: Mat(N, N, T), output: anytype) SolveError!Vec(N, T) {
    const vectors: ?*Mat(N, N, T) = output;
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
    if (N >= 3 and !diagonal) try diagonalize(N, T, &a, output);
    if (N == 2 and !diagonal) {
        const b = a.mat[0][1];
        const r = Rotation(T).init((a.mat[1][1] - a.mat[0][0]) * 0.5, b);
        a.mat[0][0] -= r.t * b;
        a.mat[1][1] += r.t * b;
        if (vectors) |v| for (&v.mat) |*row| {
            r.apply(&row[0], &row[1]);
        };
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

// Reduce the scaled symmetric matrix to tridiagonal form. Each reflector
// acts on the trailing block via a symmetric rank-two update.
fn tridiagonal(comptime N: usize, comptime T: type, a: *Mat(N, N, T), e: *[N]T, output: anytype) void {
    const vectors: ?*Mat(N, N, T) = output;
    if (N == 3) {
        // A single plane rotation removes the corner entry.
        const x = a.mat[0][1];
        const y = a.mat[0][2];
        const r = planeNorm(T, x, y);
        e.* = .{ r, a.mat[1][2], 0 };
        if (y == 0 or r < std.math.floatMin(T)) {
            e[0] = x;
            return;
        }
        const c = x / r;
        const s = y / r;
        const d = a.mat[2][2] - a.mat[1][1];
        const off = a.mat[1][2];
        const step = s * (s * d + 2 * c * off);
        a.mat[1][1] += step;
        a.mat[2][2] -= step;
        e[1] = (c * c - s * s) * off + c * s * d;
        if (vectors) |v| {
            v.mat[1][1] = c;
            v.mat[1][2] = -s;
            v.mat[2][1] = s;
            v.mat[2][2] = c;
        }
        return;
    }
    for (0..N - 2) |k| {
        const start = k + 1;
        const u = &a.mat[k];
        var tail: T = 0;
        for (start + 1..N) |j| tail += u[j] * u[j];
        if (tail <= std.math.floatMin(T)) {
            e[k] = u[start];
            continue;
        }
        const beta = -std.math.copysign(@sqrt(u[start] * u[start] + tail), u[start]);
        const tau = 1 - u[start] / beta;
        const inv = 1 / (u[start] - beta);
        e[k] = beta;
        u[start] = 1;
        for (start + 1..N) |j| u[j] *= inv;

        var w: [N]T = undefined;
        var dot: T = 0;
        for (start..N) |i| {
            var sum: T = 0;
            for (start..N) |j| sum += a.mat[i][j] * u[j];
            w[i] = tau * sum;
            dot += u[i] * w[i];
        }
        const alpha = 0.5 * tau * dot;
        for (start..N) |i| w[i] -= alpha * u[i];
        for (start..N) |i| for (i..N) |j| {
            a.mat[i][j] -= u[i] * w[j] + w[i] * u[j];
            a.mat[j][i] = a.mat[i][j];
        };
        if (vectors) |v| for (&v.mat) |*row| {
            var projection: T = 0;
            for (start..N) |j| projection += row[j] * u[j];
            for (start..N) |j| row[j] -= tau * projection * u[j];
        };
    }
    e[N - 2] = a.mat[N - 2][N - 1];
    e[N - 1] = 0;
}

// The input is already scaled. The hypot fallback handles tiny rotations
// whose squared norm would be subnormal or zero.
fn planeNorm(comptime T: type, x: T, y: T) T {
    const square = x * x + y * y;
    return if (square >= std.math.floatMin(T)) @sqrt(square) else std.math.hypot(x, y);
}

// Shifted implicit QL. Keep Q transposed while applying adjacent rotations
// so the innermost loop streams two contiguous rows.
fn diagonalize(comptime N: usize, comptime T: type, a: *Mat(N, N, T), output: anytype) SolveError!void {
    const vectors: ?*Mat(N, N, T) = output;
    var e: [N]T = undefined;
    tridiagonal(N, T, a, &e, output);
    var d: [N]T = undefined;
    for (0..N) |i| d[i] = a.mat[i][i];
    if (vectors) |v| v.* = v.transpose();
    for (0..N - 1) |left| {
        var iterations: usize = 0;
        while (true) {
            var right = left;
            while (right + 1 < N and @abs(e[right]) > std.math.floatEps(T) * (@abs(d[right]) + @abs(d[right + 1]))) right += 1;
            if (right == left) break;
            if (iterations == 50) return error.NoConvergence;
            iterations += 1;
            const delta = (d[left + 1] - d[left]) * 0.5;
            const radius = planeNorm(T, delta, e[left]);
            if (right == left + 1) {
                // The final two by two block needs just one rotation.
                const t = e[left] / (delta + std.math.copysign(radius, delta));
                d[left] -= t * e[left];
                d[right] += t * e[left];
                if (vectors) |v| {
                    const c = 1 / @sqrt(1 + t * t);
                    const rot = Rotation(T){ .t = t, .c = c, .s = t * c };
                    for (0..N) |k| rot.apply(&v.mat[left][k], &v.mat[right][k]);
                }
                e[left] = 0;
                break;
            }
            const shift = e[left] * (e[left] / (delta + std.math.copysign(radius, delta)));
            var g = (d[right] - d[left]) + shift;
            var c: T = 1;
            var s: T = 1;
            var correction: T = 0;
            var j = right;
            while (j > left) {
                const i = j - 1;
                const f = s * e[i];
                const b = c * e[i];
                const r = planeNorm(T, f, g);
                e[j] = r;
                if (r == 0) {
                    d[j] -= correction;
                    break;
                }
                if (r >= std.math.floatMin(T)) {
                    const inv = 1 / r;
                    c = g * inv;
                    s = f * inv;
                } else {
                    c = g / r;
                    s = f / r;
                }
                g = d[j] - correction;
                const step = (d[i] - g) * s + 2 * c * b;
                correction = s * step;
                d[j] = g + correction;
                g = c * step - b;
                if (vectors) |v| for (0..N) |k| {
                    const x = v.mat[i][k];
                    const y = v.mat[j][k];
                    v.mat[i][k] = c * x - s * y;
                    v.mat[j][k] = s * x + c * y;
                };
                j = i;
            } else {
                d[left] -= correction;
                e[left] = g;
            }
            e[right] = 0;
        }
    }
    if (vectors) |v| v.* = v.transpose();
    for (0..N) |i| a.mat[i][i] = d[i];
}
