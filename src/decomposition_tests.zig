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
const solve = @import("linsolve.zig");
const expect = std.testing.expect;
const near = std.testing.expectApproxEqAbs;
const fails = std.testing.expectError;

fn tolerance(comptime T: type) T {
    return if (T == f64) 1e-13 else 2e-5;
}

fn checkEigen(comptime N: usize, comptime T: type, a: Mat(N, N, T)) !void {
    const result = try solve.eigenSymStack(N, T, a);
    const q = result.vectors.mat;
    const d = result.values.vec;
    const only = try solve.eigenValuesSymStack(N, T, a);
    var scale: T = 0;
    for (a.mat) |row| for (row) |x| {
        scale = @max(scale, @abs(x));
    };
    if (scale == 0) scale = 1;
    for (0..N) |i| {
        try near(d[i], only.vec[i], scale * tolerance(T));
        if (i > 0) try expect(d[i] >= d[i - 1]);
        for (0..N) |j| {
            var dot: T = 0;
            var reconstructed: T = 0;
            var aq: T = 0;
            for (0..N) |k| {
                dot += q[k][i] * q[k][j];
                reconstructed += q[i][k] * d[k] * q[j][k];
                aq += a.mat[i][k] * q[k][j];
            }
            try near(@as(T, if (i == j) 1 else 0), dot, tolerance(T));
            try near(a.mat[i][j], reconstructed, scale * tolerance(T));
            try near(q[i][j] * d[j], aq, scale * tolerance(T));
        }
    }
}

test "DIC symmetric spectra and principal strains" {
    inline for (.{ f32, f64 }) |T| {
        const M = Mat(2, 2, T);
        const a = M.initRows(.{ .{ 1, 3 }, .{ 3, 1 } });
        try checkEigen(2, T, a);
        const d = try solve.eigenValuesSymStack(2, T, a);
        try near(@as(T, -2), d.vec[0], tolerance(T));
        try near(@as(T, 4), d.vec[1], tolerance(T));
        try checkEigen(2, T, M.initRows(.{ .{ 1, 0.01 }, .{ 0.01, 1 + std.math.floatEps(T) } }));
        inline for (.{ 1, 2, 3, 4, 6, 9 }) |n| {
            const S = Mat(n, n, T);
            const zero = try solve.eigenSymStack(n, T, S.initZeros());
            try std.testing.expectEqualDeep(S.initIdentity(), zero.vectors);
            try std.testing.expectEqualDeep(Vec(n, T).initZeros(), zero.values);
            var dense = S.initIdentity();
            try checkEigen(n, T, dense);
            for (0..n) |i| for (0..n) |j| {
                dense.mat[i][j] = 1 / @as(T, @floatFromInt(i + j + 1));
            };
            try checkEigen(n, T, dense);
        }
        for ([_]T{ 1e-30, 1e30 }) |s| try checkEigen(2, T, M.initRows(.{ .{ s, s }, .{ s, -s } }));
        for ([_]T{ std.math.nan(T), std.math.inf(T) }) |bad| try fails(error.NonFiniteInput, solve.eigenSymStack(2, T, M.initRows(.{ .{ 1, 0 }, .{ bad, 1 } })));
    }
}

test "DIC PCA plane normal and rotated Hencky and Biot strains" {
    const M = Mat(3, 3, f64);
    // Covariance of the four points +/- (1,0,1), +/- (0,1,1).
    const cov = M.initRows(.{ .{ 0.5, 0, 0.5 }, .{ 0, 0.5, 0.5 }, .{ 0.5, 0.5, 1 } });
    try checkEigen(3, f64, cov);
    const q = (try solve.eigenSymStack(3, f64, cov)).vectors.mat;
    try near(@as(f64, 1), @abs(q[0][0] + q[1][0] - q[2][0]) / @sqrt(@as(f64, 3)), 1e-13);
    const c = M.initRows(.{ .{ 2.5, 1.5, 0 }, .{ 1.5, 2.5, 0 }, .{ 0, 0, 9 } });
    try checkEigen(3, f64, c);
    const e = try solve.eigenSymStack(3, f64, c);
    for (0..3) |i| for (0..3) |j| {
        var h: f64 = 0;
        var b: f64 = 0;
        for (e.values.vec, 0..) |value, k| {
            const w = e.vectors.mat[i][k] * e.vectors.mat[j][k];
            h += 0.5 * @log(value) * w;
            b += (@sqrt(value) - 1) * w;
        }
        try near(@as(f64, if (i + j == 4) @log(3.0) else if (i == 2 or j == 2) 0 else @log(2.0) * 0.5), h, 1e-13);
        try near(@as(f64, if (i + j == 4) 2 else if (i == 2 or j == 2) 0 else 0.5), b, 1e-13);
    };
}

fn fit(comptime N: usize, comptime K: usize, comptime T: type) !void {
    var a: [225 * N]T = undefined;
    var b: [225 * K]T = undefined;
    var result: Mat(N, K, T) = undefined;
    for ([_]usize{ 2, 3, 5, 7, 15 }) |side| {
        if (side * side < N) continue;
        for ([_]bool{ false, true }) |partial| {
            if (partial and side < 5) continue;
            var m: usize = 0;
            for (0..side * side) |i| {
                if (partial and (i % 5 == 1 or i % 7 == 3)) continue;
                const step = 2 / @as(T, @floatFromInt(side - 1));
                const x = @as(T, @floatFromInt(i % side)) * step - 1;
                const y = @as(T, @floatFromInt(i / side)) * step - 1;
                const basis = if (N == 4) [_]T{ 1, x, y, x * y } else [_]T{ 1, x, y, x * x, x * y, y * y, x * x * y, x * y * y, x * x * y * y };
                @memcpy(a[m * N ..][0..N], &basis);
                for (0..K) |k| {
                    b[m * K + k] = 0;
                    for (basis, 0..) |term, j| b[m * K + k] += term * @as(T, @floatFromInt(j + 2 * k + 1));
                }
                m += 1;
            }
            try expect(try solve.solveLeastSquaresColPivQR(N, K, T, m, a[0 .. m * N], b[0 .. m * K], &result) == N);
            for (result.mat, 0..) |row, j| for (row, 0..) |x, k| {
                try near(@as(T, @floatFromInt(j + 2 * k + 1)), x, if (T == f64) 1e-12 else 5e-4);
            };
        }
    }
}

test "DIC Q4 and Q9 exact polynomial recovery with reused window storage" {
    inline for (.{ f32, f64 }) |T| inline for (.{ 1, 3 }) |k| {
        try fit(4, k, T);
        try fit(9, k, T);
    };
}

test "DIC QR rank, aliasing, shape and finite checks preserve output" {
    const qr = solve.solveLeastSquaresColPivQR;
    const M = Mat(2, 1, f64);
    var x = M.initOnes();
    var b = [_]f64{ 1, 2, 3 };
    for ([_]f64{ 0, 1, 1 + std.math.floatEps(f64) }) |v| {
        var a = [_]f64{ 1, v, 2, 2 * v, 3, if (v > 1) 3 else 3 * v };
        try expect(try qr(2, 1, f64, 3, &a, &b, &x) == 1);
    }
    var a = [_]f64{ 1, 2, 3, 4, 5, 6 };
    try expect(try qr(2, 1, f64, 1, a[0..2], b[0..1], &x) == 1);
    try fails(error.ShapeMismatch, qr(2, 1, f64, 2, &a, &b, &x));
    try fails(error.ShapeMismatch, qr(2, 1, f64, std.math.maxInt(usize), &a, &b, &x));
    try fails(error.InvalidAliasing, qr(2, 1, f64, 3, &a, a[1..4], &x));
    try fails(error.InvalidAliasing, qr(2, 1, f64, 3, &a, &b, @ptrCast(&a)));
    a[2] = std.math.inf(f64);
    try fails(error.NonFiniteInput, qr(2, 1, f64, 3, &a, &b, &x));
    a[2] = 1;
    b[0] = std.math.nan(f64);
    try fails(error.NonFiniteInput, qr(2, 1, f64, 3, &a, &b, &x));
    try std.testing.expectEqualDeep(M.initOnes(), x);
}

test "DIC noisy scaled least squares residual is orthogonal to both columns" {
    const design = [_]f64{ 1e-15, -2e15, 1e-15, -1e15, 1e-15, 0, 1e-15, 1e15, 1e-15, 2e15 };
    const rhs = [_]f64{ -2, 0.1, 2, 4.3, 6 };
    var a = design;
    var b = rhs;
    var x: Mat(2, 1, f64) = undefined;
    try expect(try solve.solveLeastSquaresColPivQR(2, 1, f64, 5, &a, &b, &x) == 2);
    var sum: f64 = 0;
    var moment: f64 = 0;
    for (rhs, 0..) |y, i| {
        const r = design[i * 2] * x.mat[0][0] + design[i * 2 + 1] * x.mat[1][0] - y;
        sum += r;
        moment += r * design[i * 2 + 1] / 1e15;
    }
    try near(@as(f64, 0), sum, 1e-13);
    try near(@as(f64, 0), moment, 1e-13);
}

fn checkNull(comptime M: usize, comptime N: usize, comptime T: type, a: Mat(M, N, T), expected: [N]T, tol: T) !void {
    const v = (try solve.smallestRightSingularVecStack(M, N, T, a)).vec;
    var norm: T = 0;
    var residual: T = 0;
    for (v, 0..) |x, i| {
        norm += x * x;
        try near(expected[i], x / v[N - 1], tol);
    }
    try near(@as(T, 1), norm, tolerance(T));
    for (a.mat) |row| {
        var dot: T = 0;
        for (row, v) |x, y| dot += x * y;
        residual += dot * dot;
    }
    try expect(@sqrt(residual) < tol);
}

test "DIC stereo triangulation and four point homography" {
    inline for (.{ f32, f64 }) |T| {
        // Unit baseline, focal length one, point (2,-1,4).
        const stereo = Mat(4, 4, T).initRows(.{ .{ 1, 0, -0.5, 0 }, .{ 0, 1, 0.25, 0 }, .{ 1, 0, -0.25, -1 }, .{ 0, 1, 0.25, 0 } });
        const tol: T = if (T == f64) 1e-12 else 2e-5;
        try checkNull(4, 4, T, stereo, .{ 2, -1, 4, 1 }, tol);
        const h = [_]T{ 2, 1, 3, -1, 2, 4, 0.25, 0.125, 1 };
        var a: Mat(8, 9, T) = undefined;
        for (0..4) |i| {
            const x: T = @floatFromInt(i % 2);
            const y: T = @floatFromInt(i / 2);
            const u = (2 * x + y + 3) / (0.25 * x + 0.125 * y + 1);
            const w = (-x + 2 * y + 4) / (0.25 * x + 0.125 * y + 1);
            a.mat[i * 2] = .{ x, y, 1, 0, 0, 0, -u * x, -u * y, -u };
            a.mat[i * 2 + 1] = .{ 0, 0, 0, x, y, 1, -w * x, -w * y, -w };
        }
        try checkNull(8, 9, T, a, h, if (T == f64) 1e-12 else 2e-4);
    }
}

test "DIC singular vector for full rank, zero, wide and nonfinite matrices" {
    const sv = solve.smallestRightSingularVecStack;
    const M = Mat(3, 2, f64);
    const a = M.initRows(.{ .{ 2, 1 }, .{ 1, 2 }, .{ 0.1, 0.1 } });
    const v = try sv(3, 2, f64, a);
    try near(@as(f64, 0), v.vec[0] + v.vec[1], 1e-13);
    try near(@as(f64, 1), @abs(v.vec[0]) * @sqrt(@as(f64, 2)), 1e-13);
    try std.testing.expectEqualDeep([_]f64{ 1, 0 }, (try sv(3, 2, f64, M.initZeros())).vec);
    try checkNull(1, 2, f64, .{ .mat = .{.{ 1, 2 }} }, .{ -2, 1 }, 1e-13);
    try fails(error.NonFiniteInput, sv(3, 2, f64, M.initFill(std.math.nan(f64))));
}

test "DIC QR rank threshold for tall windows and collinear Q4" {
    inline for (.{ f32, f64 }) |T| {
        var result = Mat(2, 1, T).initZeros();
        for ([_]T{ 4, 16 }, [_]usize{ 1, 2 }) |factor, rank| {
            var a: [16]T = @splat(0);
            a[0] = 1;
            a[1] = 1;
            a[3] = factor * std.math.floatEps(T);
            var b: [8]T = @splat(0);
            try expect(try solve.solveLeastSquaresColPivQR(2, 1, T, 8, &a, &b, &result) == rank);
        }
        var a: [36]T = undefined;
        for (0..9) |i| {
            const x: T = @floatFromInt(i);
            a[4 * i ..][0..4].* = .{ 1, x, x, x * x };
        }
        var b: [27]T = @splat(1);
        var x = Mat(4, 3, T).initOnes();
        try expect(try solve.solveLeastSquaresColPivQR(4, 3, T, 9, &a, &b, &x) == 3);
        try std.testing.expectEqualDeep(Mat(4, 3, T).initOnes(), x);
    }
}

test "DIC pixel coordinate homography preserves all four corners" {
    var a: Mat(8, 9, f64) = undefined;
    for (0..4) |i| {
        const x: f64 = if (i % 2 == 0) 0 else 4000;
        const y: f64 = if (i < 2) 0 else 3000;
        const u = 0.8 * x + 0.1 * y + 50;
        const v = 0.9 * y + 25;
        a.mat[i * 2] = .{ x, y, 1, 0, 0, 0, -u * x, -u * y, -u };
        a.mat[i * 2 + 1] = .{ 0, 0, 0, x, y, 1, -v * x, -v * y, -v };
    }
    const h = (try solve.smallestRightSingularVecStack(8, 9, f64, a)).vec;
    for (a.mat) |row| {
        var r: f64 = 0;
        for (row, h) |x, y| r += x * y;
        // Undo the homogeneous scale and measure reprojection in pixels.
        try expect(@abs(r / (row[0] * h[6] + row[1] * h[7] + row[3] * h[6] + row[4] * h[7] + h[8])) < 1e-9);
    }
}

test "DIC checked camera, rotation and deformation inverses agree with LU" {
    const ops = @import("mattype.zig").Mat33Ops;
    const M = Mat(3, 3, f64);
    const identity = M.initIdentity();
    for ([_]M{
        M.initRows(.{ .{ 1500, 2, 800 }, .{ 0, 1200, 600 }, .{ 0, 0, 1 } }),
        M.initRows(.{ .{ 0, -1, 0 }, .{ 1, 0, 0 }, .{ 0, 0, 1 } }),
        M.initRows(.{ .{ 1.2, 0.15, 0.2 }, .{ 0.01, 0.9, 0.1 }, .{ 0.05, 0, 1.1 } }),
    }) |a| {
        const inv = try ops.invChecked(f64, a, 1e-14);
        const left = a.mulMat(inv);
        const right = inv.mulMat(a);
        for (0..3) |j| {
            const col = try solve.solveLUStack(3, f64, a, identity.getColVec(j));
            for (0..3) |i| {
                try near(col.vec[i], inv.mat[i][j], 1e-14);
                try near(identity.mat[i][j], left.mat[i][j], 2e-13);
                try near(identity.mat[i][j], right.mat[i][j], 2e-13);
            }
        }
    }
    var a = identity;
    for ([_]f64{ 0, 1e-14, 1e-15, std.math.inf(f64), std.math.nan(f64) }) |x| {
        a.mat[0][0] = x;
        try fails(error.SingularMatrix, ops.invChecked(f64, a, 1e-14));
    }
}

test "DIC dense wide nullspaces with a known linear dependency" {
    inline for (.{ f64, f32 }) |T| {
        var random = std.Random.DefaultPrng.init(42);
        for (0..32) |_| {
            var a = Mat(8, 9, T).initZeros();
            for (&a.mat, 0..) |*row, i| {
                for (0..8) |j| {
                    row[j] = random.random().float(T) - 0.5;
                    if (i == j) row[j] += 3;
                    row[8] -= row[j];
                }
            }
            try checkNull(8, 9, T, a, @splat(1), if (T == f64) 1e-12 else 2e-5);
        }
    }
}

test "DIC diagonal spectra, repeated values and unrepresentable outputs" {
    inline for (.{ f32, f64 }) |T| {
        const M = Mat(3, 3, T);
        const max = std.math.floatMax(T);
        const min = std.math.floatMin(T);
        const a = M.initRows(.{ .{ max, 0, 0 }, .{ 0, min, 0 }, .{ 0, 0, -1 } });
        const d = try solve.eigenValuesSymStack(3, T, a);
        try std.testing.expectEqualDeep([_]T{ -1, min, max }, d.vec);
        const repeated = M.initRows(.{ .{ 2, 1, 1 }, .{ 1, 2, 1 }, .{ 1, 1, 2 } });
        try checkEigen(3, T, repeated);
        try fails(error.Overflow, solve.eigenSymStack(3, T, M.initFill(max)));
        var x = Mat(1, 1, T).initOnes();
        var design = [_]T{min};
        var rhs = [_]T{max};
        try fails(error.Overflow, solve.solveLeastSquaresColPivQR(1, 1, T, 1, &design, &rhs, &x));
        try expect(x.mat[0][0] == 1);
    }
}

test "DIC shifted QL dense indefinite and split spectra" {
    var random = std.Random.DefaultPrng.init(0x5117);
    inline for (.{ f32, f64 }) |T| inline for (.{ 3, 4, 6, 9, 12 }) |n| {
        const M = Mat(n, n, T);
        for (0..16) |sample| {
            var a = M.initZeros();
            for (0..n) |i| for (i..n) |j| {
                const x = if (sample == 0 and i < n / 2 and j >= n / 2) 0 else random.random().float(T) - 0.5;
                a.mat[i][j] = x;
                a.mat[j][i] = x;
            };
            try checkEigen(n, T, a);
        }
        var repeated = M.initFill(1);
        for (0..n) |i| repeated.mat[i][i] = 2;
        try checkEigen(n, T, repeated);
    };
}

test "DIC scaled pivoting, LU reuse and Cholesky fallback" {
    inline for (.{ f32, f64 }) |T| {
        const M = Mat(3, 3, T);
        const V = Vec(3, T);
        for ([_]T{ 1e-30, 1, 1e30 }) |s| {
            const a = M.initRows(.{ .{ 0, s, 0 }, .{ 0, 0, 2 * s }, .{ 3 * s, 0, 0 } });
            const b = V{ .vec = .{ 2 * s, -2 * s, 3 * s } };
            const f = try solve.factorLUStack(3, T, a);
            const spd = M.initRows(.{ .{ 3 * s, 0, 0 }, .{ 0, s, 0 }, .{ 0, 0, 2 * s } });
            for ([_]V{ try solve.solveLUStack(3, T, a, b), try solve.solveLUFactoredStack(3, T, f, b), try solve.solveGaussStack(3, T, a, b), try solve.solveCholeskyStack(3, T, spd, .{ .vec = .{ 3 * s, 2 * s, -2 * s } }) }) |v| {
                for (v.vec, [_]T{ 1, 2, -1 }) |actual, want| try near(want, actual, 8 * std.math.floatEps(T));
            }
            try fails(error.NotPositiveDefinite, solve.solveCholeskyStack(3, T, M.initFill(s), b));
        }
    }
}

test "DIC four by four cofactor inverse with nonsymmetric data" {
    const ops = @import("mattype.zig").Mat44Ops;
    inline for (.{ f32, f64 }) |T| {
        const M = Mat(4, 4, T);
        const a = M.initRows(.{ .{ -2, 3, 1, 2 }, .{ 1, 0, -1, 3 }, .{ 2, 1, 0, 3 }, .{ 0, 1, -2, -1 } });
        const inv = try ops.invChecked(T, a, 0);
        for ([_]M{ a.mulMat(inv), inv.mulMat(a) }) |product| {
            for (0..4) |i| for (0..4) |j| {
                try near(@as(T, if (i == j) 1 else 0), product.mat[i][j], 32 * std.math.floatEps(T));
            };
        }
    }
}

test "DIC wide null vectors with dependent rows and zero columns" {
    inline for (.{ f32, f64 }) |T| {
        const M = Mat(2, 4, T);
        for ([_]M{ M.initRows(.{ .{ 1, 2, -1, 3 }, .{ 2, 4, -2, 6 } }), M.initRows(.{ .{ 1, 0, 2, 3 }, .{ 3, 0, 1, -1 } }) }) |a| {
            const v = try solve.smallestRightSingularVecStack(2, 4, T, a);
            const residual = a.mulVec(v);
            for (residual.vec) |x| try near(@as(T, 0), x, tolerance(T));
            var norm: T = 0;
            for (v.vec) |x| norm += x * x;
            try near(@as(T, 1), norm, tolerance(T));
        }
    }
}

test "DIC pivoted solves keep large finite right hand sides in range" {
    const a = Mat(2, 2, f64).initRows(.{ .{ 2, 0 }, .{ -2, 4 } });
    const b = Vec(2, f64).initFill(1e308);
    const f = try solve.factorLUStack(2, f64, a);
    for ([_]Vec(2, f64){ try solve.solveLUStack(2, f64, a, b), try solve.solveLUFactoredStack(2, f64, f, b), try solve.solveGaussStack(2, f64, a, b) }) |v| {
        for (v.vec) |x| {
            try expect(std.math.isFinite(x));
            try std.testing.expectApproxEqRel(@as(f64, 5e307), x, 2 * std.math.floatEps(f64));
        }
    }
}

test "DIC integer determinant remains exact" {
    const ops = @import("mattype.zig").Mat44Ops;
    const m = Mat(4, 4, i32).initRows(.{ .{ 0, 3, 0, 0 }, .{ 2, 0, 0, 0 }, .{ 0, 0, 5, 0 }, .{ 0, 0, 0, 7 } });
    try std.testing.expectEqual(@as(i32, -210), ops.det(i32, m));
}
