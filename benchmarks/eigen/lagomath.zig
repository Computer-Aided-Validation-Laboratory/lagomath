const std = @import("std");
const lm = @import("lagomath");
const solve = lm.linsolve;
const Op = enum { gauss, lu, chol, lu_reuse, chol_reuse, matmul, matvec, outer, frobenius, inverse, det, eigen, values, svd, qr };
const Timespec = extern struct { sec: isize, nsec: isize };
extern "c" fn clock_gettime(c_int, *Timespec) c_int;
extern "c" fn read(c_int, [*]u8, usize) isize;
extern "c" fn write(c_int, [*]const u8, usize) isize;

fn now() u64 {
    var t: Timespec = undefined;
    if (clock_gettime(1, &t) != 0) @panic("CLOCK_MONOTONIC failed");
    return @as(u64, @intCast(t.sec)) * 1000000000 + @as(u64, @intCast(t.nsec));
}

// Return the same address through a tied register. The compiler cannot
// assume successive iterations see identical input, even for const locals.
inline fn input(ptr: anytype) @TypeOf(ptr) {
    return asm volatile (""
        : [result] "=r" (-> @TypeOf(ptr)),
        : [address] "0" (ptr),
        : .{ .memory = true });
}

inline fn flatten(comptime T: type, comptime count: usize, matrix: anytype) [count]T {
    const flat: *const [count]T = @ptrCast(&matrix.mat);
    return flat.*;
}

fn supported(comptime op: Op, comptime n: usize) bool {
    return switch (op) {
        .qr, .svd => n == 4 or n == 9,
        .eigen, .values => n == 2 or n == 3 or n == 6 or n == 9,
        .inverse, .det => n <= 4,
        else => n != 9,
    };
}

fn run(comptime T: type, comptime n: usize, comptime op: Op, m: usize, count: usize, samples: usize, raw: *const [2700]f64) !void {
    @setEvalBranchQuota(100000);
    const rows = if (n == 9) 8 else n;
    const Mat = lm.Mat(n, n, T);
    const Vec = lm.Vec(n, T);
    const Ops = switch (n) {
        2 => lm.Mat22Ops,
        3 => lm.Mat33Ops,
        else => lm.Mat44Ops,
    };
    var data: [2700]T = undefined;
    for (raw, 0..) |x, i| data[i] = @floatCast(x);
    const a = Mat.initSlice(&data);
    const b = Mat.initSlice(data[2025..]);
    const v = Vec.initSlice(data[2025..][0..n]);
    const design = lm.Mat(rows, n, T).initSlice(&data);
    const length = switch (op) {
        .matmul, .outer, .inverse => n * n,
        .det, .frobenius => 1,
        .eigen => n + n * n,
        .qr => 1 + 3 * n,
        else => n,
    };
    var out: [length]T = @splat(0);
    if (op == .qr and (count > 64 or m > 225)) return error.InvalidSize;
    const work = if (op == .qr) try std.heap.page_allocator.alloc(T, count * m * (n + 3)) else {};
    defer if (op == .qr) std.heap.page_allocator.free(work);
    for (0..samples) |_| {
        const lu = if (op == .lu_reuse) try solve.factorLUStack(n, T, a) else {};
        const chol = if (op == .chol_reuse) try solve.factorCholeskyStack(n, T, a) else {};
        if (op == .qr) for (0..count) |i| {
            const buf = work[i * m * (n + 3) ..];
            @memcpy(buf[0 .. m * n], data[0 .. m * n]);
            @memcpy(buf[m * n ..][0 .. m * 3], data[2025..][0 .. m * 3]);
        };
        const start = now();
        for (0..count) |i| {
            switch (op) {
                .gauss => out = (try solve.solveGaussStack(n, T, input(&a).*, input(&v).*)).vec,
                .lu => out = (try solve.solveLUStack(n, T, input(&a).*, input(&v).*)).vec,
                .chol => out = (try solve.solveCholeskyStack(n, T, input(&a).*, input(&v).*)).vec,
                .lu_reuse => out = (try solve.solveLUFactoredStack(n, T, input(&lu).*, input(&v).*)).vec,
                .chol_reuse => out = (try solve.solveCholeskyFactoredStack(n, T, input(&chol).*, input(&v).*)).vec,
                .matmul => out = flatten(T, n * n, lm.matops.mulMatStack(n, n, n, T, input(&a).*, input(&b).*)),
                .matvec => out = lm.matops.mulVecStack(n, n, T, input(&a).*, input(&v).*).vec,
                .outer => out = flatten(T, n * n, lm.matops.outerStack(n, n, T, input(&a).*.getColVec(0), input(&v).*)),
                .frobenius => out[0] = lm.matops.frobeniusNormStack(n, n, T, input(&a).*),
                .det => out[0] = Ops.det(T, input(&a).*),
                .inverse => out = flatten(T, n * n, Ops.inv(T, input(&a).*)),
                .values => out = (try solve.eigenValuesSymStack(n, T, input(&a).*)).vec,
                .eigen => {
                    const e = try solve.eigenSymStack(n, T, input(&a).*);
                    out[0..n].* = e.values.vec;
                    out[n..].* = flatten(T, n * n, e.vectors);
                },
                .svd => out = (try solve.smallestRightSingularVecStack(rows, n, T, input(&design).*)).vec,
                .qr => {
                    const buf = work[i * m * (n + 3) ..];
                    var x: lm.Mat(n, 3, T) = undefined;
                    const rank = try solve.solveLeastSquaresColPivQR(n, 3, T, m, buf[0 .. m * n], buf[m * n ..][0 .. m * 3], &x);
                    out[0] = @floatFromInt(rank);
                    if (rank == n) out[1..].* = flatten(T, n * 3, x);
                },
            }
            asm volatile (""
                :
                : [result] "r" (&out),
                : .{ .memory = true });
        }
        const elapsed = now() - start;
        var response: [length + 1]f64 = undefined;
        response[0] = @as(f64, @floatFromInt(elapsed)) / @as(f64, @floatFromInt(count));
        for (out, 0..) |x, j| response[1 + j] = x;
        const bytes = std.mem.asBytes(&response);
        if (write(1, bytes, bytes.len) != bytes.len) return error.WriteFailed;
    }
}

pub fn main(init: std.process.Init) !void {
    const args = try init.minimal.args.toSlice(init.arena.allocator());
    if (args.len != 7) return error.InvalidArgument;
    var raw: [2700]f64 = undefined;
    var buf: []u8 = std.mem.asBytes(&raw);
    while (buf.len != 0) {
        const amount = read(0, buf.ptr, buf.len);
        if (amount <= 0) return error.ReadFailed;
        buf = buf[@intCast(amount)..];
    }
    const parse = std.fmt.parseUnsigned;
    const size = try parse(usize, args[2], 10);
    const m = try parse(usize, args[4], 10);
    const count = try parse(usize, args[5], 10);
    const samples = try parse(usize, args[6], 10);
    inline for (.{ f32, f64 }) |T| if (std.mem.eql(u8, args[1], @typeName(T))) {
        inline for (.{ 2, 3, 4, 6, 9, 12 }) |n| if (size == n) {
            inline for (@typeInfo(Op).@"enum".field_names) |name| {
                const op: Op = @field(Op, name);
                if (comptime supported(op, n)) {
                    if (std.mem.eql(u8, name, args[3])) return run(T, n, op, m, count, samples, &raw);
                }
            }
        };
    };
    return error.InvalidCase;
}
