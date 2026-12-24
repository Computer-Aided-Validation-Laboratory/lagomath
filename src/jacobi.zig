// --------------------------------------------------------------------------------------
// Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
//
// Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
// Licensed under the MIT License (see LICENSE file for details)
//
// Authors: scepticalrabbit (Lloyd Fletcher)
// --------------------------------------------------------------------------------------

const std = @import("std");
pub fn Rotation(comptime T: type) type {
    return struct {
        t: T,
        c: T,
        s: T,

        pub fn init(delta: T, cross: T) @This() {
            // delta = (a_qq - a_pp)/2. Choose the smaller rotation.
            const square = @mulAdd(T, delta, delta, cross * cross);
            const radius = if (square >= std.math.floatMin(T) and std.math.isFinite(square))
                @sqrt(square)
            else
                std.math.hypot(delta, cross);
            const tan_val = cross / (delta + std.math.copysign(radius, delta));
            const cos_val = 1 / @sqrt(@mulAdd(T, tan_val, tan_val, 1));
            return .{
                .t = tan_val,
                .c = cos_val,
                .s = tan_val * cos_val,
            };
        }

        pub fn apply(self: @This(), x: *T, y: *T) void {
            const x_val = x.*;
            const y_val = y.*;
            x.* = @mulAdd(T, self.c, x_val, -self.s * y_val);
            y.* = @mulAdd(T, self.s, x_val, self.c * y_val);
        }
    };
}
