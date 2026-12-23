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
            const t = cross / (delta + std.math.copysign(std.math.hypot(delta, cross), delta));
            const c = 1 / @sqrt(1 + t * t);
            return .{ .t = t, .c = c, .s = t * c };
        }

        pub fn apply(self: @This(), x: *T, y: *T) void {
            const tmp = self.c * x.* - self.s * y.*;
            y.* = self.s * x.* + self.c * y.*;
            x.* = tmp;
        }
    };
}
