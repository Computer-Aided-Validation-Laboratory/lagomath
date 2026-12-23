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
    var data = [_]f64{ 1, 2, 3 };
    const view = lm.VecView(f64).init(&data);
    view.set(1, 7);
    std.debug.print("borrowed mutation={d}\n", .{data[1]});
}
