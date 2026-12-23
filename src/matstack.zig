// --------------------------------------------------------------------------------------
// Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
//
// Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
// Licensed under the MIT License (see LICENSE file for details)
//
// Authors: scepticalrabbit (Lloyd Fletcher)
// --------------------------------------------------------------------------------------

// Compatibility import; use mattype.zig for new code.
pub const MatStack = @import("mattype.zig").Mat;
pub const Mat22f = @import("mattype.zig").Mat22f;
pub const Mat33f = @import("mattype.zig").Mat33f;
pub const Mat44f = @import("mattype.zig").Mat44f;
pub const MatrixInversionError = @import("mattype.zig").MatrixInversionError;
pub const Mat22T = @import("mattype.zig").Mat22T;
pub const Mat33T = @import("mattype.zig").Mat33T;
pub const Mat44T = @import("mattype.zig").Mat44T;
pub const Mat22Ops = @import("mattype.zig").Mat22Ops;
pub const Mat33Ops = @import("mattype.zig").Mat33Ops;
pub const Mat44Ops = @import("mattype.zig").Mat44Ops;
