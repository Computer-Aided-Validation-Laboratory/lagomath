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
    var data = [_]f64{ 1, 2, 3, 4 };
    const matrix = lm.MatView(f64).init(&data, 2, 2);
    lm.rowops.swapRowsMatView(f64, 0, 1, matrix);
    std.debug.print("swapped={any}\n", .{data});
}
