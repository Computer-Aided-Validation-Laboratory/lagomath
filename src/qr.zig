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
const SolveError = @import("linsolve.zig").SolveError;
const overlaps = @import("contracts.zig").overlaps;

fn scaleColumns(comptime N: usize, comptime T: type, m: usize, data: []T) [N]T {
    var scales: [N]T = @splat(0);
    for (0..m) |i| for (0..N) |j| {
        scales[j] = @max(scales[j], @abs(data[i * N + j]));
    };
    var divisors = scales;
    for (&divisors) |*x| if (x.* == 0) {
        x.* = 1;
    };
    for (0..m) |i| for (0..N) |j| {
        data[i * N + j] /= divisors[j];
    };
    return scales;
}

fn norm(comptime N: usize, comptime T: type, a: []const T, first: usize, col: usize) T {
    var sum: T = 0;
    var i = first * N + col;
    while (i < a.len) : (i += N) sum += a[i] * a[i];
    return @sqrt(sum);
}

// A row pass accumulates all trailing projections before updating the panel.
// The updated column norms feed the next pivot without a separate pass.
fn panel(comptime N: usize, comptime K: usize, comptime T: type, comptime p: usize, m: usize, a: []T, b: []T, tau: T, lengths: *[N]T) void {
    var dots: [N]T = undefined;
    var rhs = b[p * K ..][0..K].*;
    inline for (p + 1..N) |j| dots[j] = a[p * N + j];
    for (p + 1..m) |i| {
        const v = a[i * N + p];
        inline for (p + 1..N) |j| dots[j] += v * a[i * N + j];
        inline for (0..K) |k| rhs[k] += v * b[i * K + k];
    }
    inline for (p + 1..N) |j| {
        dots[j] *= tau;
        a[p * N + j] -= dots[j];
        lengths[j] = 0;
    }
    inline for (0..K) |k| {
        rhs[k] *= tau;
        b[p * K + k] -= rhs[k];
    }
    for (p + 1..m) |i| {
        const v = a[i * N + p];
        inline for (p + 1..N) |j| {
            const x = a[i * N + j] - v * dots[j];
            a[i * N + j] = x;
            lengths[j] += x * x;
        }
        inline for (0..K) |k| b[i * K + k] -= v * rhs[k];
    }
    inline for (p + 1..N) |j| lengths[j] = @sqrt(lengths[j]);
}

fn reflect(comptime N: usize, comptime K: usize, comptime T: type, m: usize, a: []const T, data: []T, p: usize, first: usize, tau: T) void {
    for (first..K) |j| {
        var dot = data[p * K + j];
        for (p + 1..m) |i| dot += a[i * N + p] * data[i * K + j];
        dot *= tau;
        data[p * K + j] -= dot;
        for (p + 1..m) |i| data[i * K + j] -= a[i * N + p] * dot;
    }
}

pub fn solveLeastSquaresColPivQR(comptime N: usize, comptime K: usize, comptime T: type, m: usize, a_work: []T, b_work: []T, x_out: *Mat(N, K, T)) SolveError!usize {
    if (N == 0 or K == 0 or (T != f32 and T != f64)) @compileError("Expected positive dimensions and f32 or f64");
    if (m == 0 or m > @as(usize, std.math.maxInt(usize)) / @max(N, K) or a_work.len != m * N or b_work.len != m * K) return error.ShapeMismatch;
    const out: []u8 = std.mem.asBytes(x_out);
    if (overlaps(a_work, b_work) or overlaps(a_work, out) or overlaps(b_work, out)) return error.InvalidAliasing;
    for (a_work) |x| if (!std.math.isFinite(x)) return error.NonFiniteInput;
    for (b_work) |x| if (!std.math.isFinite(x)) return error.NonFiniteInput;

    // Keep the two factors of each column norm separate to avoid overflow.
    const scales = scaleColumns(N, T, m, a_work);
    const rhs_scales = scaleColumns(K, T, m, b_work);
    var lengths: [N]T = undefined;
    var perm: [N]usize = undefined;
    for (0..N) |j| {
        perm[j] = j;
        lengths[j] = norm(N, T, a_work, 0, j);
        if (lengths[j] == 0) lengths[j] = 1;
    }
    for (0..m) |i| for (0..N) |j| {
        a_work[i * N + j] /= lengths[j];
    };
    const small = N <= 10 and K <= 4;
    var trailing: [N]T = undefined;
    if (small) for (0..N) |j| {
        trailing[j] = norm(N, T, a_work, 0, j);
    };
    var threshold: T = 0;
    for (0..@min(m, N)) |p| {
        var pivot = p;
        var best: T = 0;
        // Recompute trailing norms to avoid cancellation in norm downdates.
        for (p..N) |j| {
            const length = if (small) trailing[j] else norm(N, T, a_work, p, j);
            if (length > best) {
                best = length;
                pivot = j;
            }
        }
        if (p == 0) threshold = @as(T, @floatFromInt(@max(m, N))) * std.math.floatEps(T) * best;
        if (best <= threshold) return p;
        if (pivot != p) {
            std.mem.swap(usize, &perm[p], &perm[pivot]);
            for (0..m) |i| std.mem.swap(T, &a_work[i * N + p], &a_work[i * N + pivot]);
        }
        const head = a_work[p * N + p];
        const beta = -std.math.copysign(best, head);
        for (p + 1..m) |i| a_work[i * N + p] /= head - beta;
        a_work[p * N + p] = beta;
        const tau = 1 - head / beta;
        if (small) {
            switch (p) {
                inline 0...N - 1 => |column| panel(N, K, T, column, m, a_work, b_work, tau, &trailing),
                else => unreachable,
            }
        } else {
            reflect(N, N, T, m, a_work, a_work, p, p + 1, tau);
            reflect(N, K, T, m, a_work, b_work, p, 0, tau);
        }
    }
    if (m < N) return m;

    var result: Mat(N, K, T) = undefined;
    var i: usize = N;
    while (i != 0) {
        i -= 1;
        const col = perm[i];
        for (0..K) |k| {
            var value = b_work[i * K + k];
            for (i + 1..N) |j| value -= a_work[i * N + j] * b_work[j * K + k];
            value /= a_work[i * N + i];
            b_work[i * K + k] = value;
            const coefficient = value / lengths[col];
            const ratio = rhs_scales[k] / scales[col];
            const x = if (std.math.isNormal(ratio)) coefficient * ratio else (coefficient * rhs_scales[k]) / scales[col];
            if (!std.math.isFinite(x)) return error.Overflow;
            result.mat[col][k] = x;
        }
    }
    x_out.* = result;
    return N;
}
