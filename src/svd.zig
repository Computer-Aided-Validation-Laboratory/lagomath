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
    if (scale == 0) {
        var axis = Vec(N, T).initZeros();
        axis.vec[0] = 1;
        return axis;
    }
    var a = input;
    for (&a.mat) |*row| for (row) |*x| {
        x.* /= scale;
    };

    if (M < N) {
        if (rightNull(M, N, T, &a)) |v_null| {
            return v_null;
        }
    }

    // Store columns of A and V contiguously so Jacobi dot products and
    // plane rotations stream unit-stride rows.
    var cols_a: [N][M]T = undefined;
    for (0..M) |rr| {
        for (0..N) |cc| {
            cols_a[cc][rr] = a.mat[rr][cc];
        }
    }
    var cols_v: [N][N]T = undefined;
    for (0..N) |cc| {
        for (0..N) |rr| {
            cols_v[cc][rr] = if (cc == rr) 1 else 0;
        }
    }

    const eps = std.math.floatEps(T);
    const eps_sq = eps * eps;
    const floor = eps_sq * eps_sq;
    const float_min = std.math.floatMin(T);

    for (0..50) |_| {
        var changed = false;
        for (0..N) |pp| {
            for (pp + 1..N) |qq| {
                var norm_pp: T = 0;
                var norm_qq: T = 0;
                var dot_pq: T = 0;
                for (0..M) |rr| {
                    const ap = cols_a[pp][rr];
                    const aq = cols_a[qq][rr];
                    norm_pp = @mulAdd(T, ap, ap, norm_pp);
                    norm_qq = @mulAdd(T, aq, aq, norm_qq);
                    dot_pq = @mulAdd(T, ap, aq, dot_pq);
                }
                if (@min(norm_pp, norm_qq) <= floor) {
                    continue;
                }
                const norm_prod = norm_pp * norm_qq;
                const converged = if (norm_prod >= float_min)
                    dot_pq * dot_pq <= eps_sq * norm_prod
                else
                    @abs(dot_pq) <= eps * @sqrt(norm_pp) * @sqrt(norm_qq);
                if (converged) {
                    continue;
                }
                const rot = Rotation(T).init((norm_qq - norm_pp) * 0.5, dot_pq);
                for (0..M) |rr| {
                    rot.apply(&cols_a[pp][rr], &cols_a[qq][rr]);
                }
                for (0..N) |rr| {
                    rot.apply(&cols_v[pp][rr], &cols_v[qq][rr]);
                }
                changed = true;
            }
        }
        if (!changed) {
            break;
        }
    } else {
        return error.NoConvergence;
    }

    var best_idx: usize = 0;
    var best_norm = std.math.inf(T);
    for (0..N) |cc| {
        var col_sq: T = 0;
        for (0..M) |rr| {
            const val = cols_a[cc][rr];
            col_sq = @mulAdd(T, val, val, col_sq);
        }
        const col_norm = if (col_sq >= float_min) blk: {
            break :blk @sqrt(col_sq);
        } else blk: {
            var hypot_len: T = 0;
            for (0..M) |rr| {
                hypot_len = std.math.hypot(hypot_len, cols_a[cc][rr]);
            }
            break :blk hypot_len;
        };
        if (col_norm < best_norm) {
            best_norm = col_norm;
            best_idx = cc;
        }
    }

    var result = Vec(N, T){ .vec = cols_v[best_idx] };
    var vec_norm_sq: T = 0;
    for (result.vec) |val| {
        vec_norm_sq = @mulAdd(T, val, val, vec_norm_sq);
    }
    const inv_norm = 1 / @sqrt(vec_norm_sq);
    for (&result.vec) |*val| {
        val.* *= inv_norm;
    }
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
