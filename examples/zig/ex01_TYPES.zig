// --------------------------------------------------------------------------------------
// Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
//
// Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
// Licensed under the MIT License (see LICENSE file for details)
//
// Authors: scepticalrabbit (Lloyd Fletcher)
// --------------------------------------------------------------------------------------

// Inputs sourced from shared numerical fixtures.
const std = @import("std");
const lm = @import("lagomath");

pub fn main() !void {
    const v = lm.Vec(3, f64).initSlice(&.{ -0.75, -0.625, -0.5 });
    std.debug.print("L1={d}, L2={d}, squared L2={d}\n", .{ v.normL1(), v.normL2(), v.normL2Square() });
}
