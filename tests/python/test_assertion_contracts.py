# -----------------------------------------------------------------------------
# Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
#
# Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
# Licensed under the MIT License (see LICENSE file for details)
#
# Authors: scepticalrabbit (Lloyd Fletcher)
# -----------------------------------------------------------------------------

"""Shared precondition contracts exercised in isolated native processes."""
import json
import subprocess
from pathlib import Path
import pytest
from validate_cases import ROOT

CONTRACTS=json.loads((ROOT/'tests/cases/contracts.json').read_text())['cases'] if (ROOT/'tests/cases/contracts.json').exists() else []

@pytest.mark.parametrize('case', CONTRACTS, ids=lambda c: c['id'])
def test_ndarray_preconditions(case, tmp_path):
    dims = case['inputs']['shape']
    assert case['expected_error'] == 'AssertionFailed'
    exe = tmp_path / 'contract'
    operation = case['operation']
    count = len(case['inputs']['a'])
    indices = case['inputs'].get('index', [])
    source = tmp_path / 'contract.zig'
    literal = '&.{' + ','.join(map(str, dims)) + '}'
    index_literal = '&.{' + ','.join(map(str, indices)) + '}'
    setup = f'var data:[{count}]f64=@splat(0);'
    if operation == 'matrixInit':
        action = (
            f'const array=lm.MatView(f64).init('
            f'&data,{dims[0]},{dims[1] + 1});'
            f'std.mem.doNotOptimizeAway(array);'
        )
    else:
        action = (
            'var array=try lm.NDArray(f64).init('
            'std.heap.page_allocator,&data,' + literal + ');'
            'defer array.deinit(std.heap.page_allocator);'
        )
        if operation == 'get':
            action += (
                'std.mem.doNotOptimizeAway('
                'array.get(' + index_literal + '));'
            )
        elif operation == 'offset3':
            action += (
                'std.mem.doNotOptimizeAway('
                'array.offset3(' + ','.join(map(str, indices)) + '));'
            )
    source.write_text(
        'const std=@import("std");'
        'const lm=@import("lagomath");'
        'pub fn main() !void {' + setup + action + '}'
    )
    subprocess.run(
        [
            'zig',
            'build-exe',
            '-ODebug',
            '--dep',
            'lagomath',
            f'-Mroot={source}',
            f'-Mlagomath={ROOT}/src/lagomath.zig',
            f'-femit-bin={exe}',
        ],
        check=True,
        capture_output=True,
    )
    result = subprocess.run([exe], capture_output=True, text=True)
    assert result.returncode != 0, (case['id'], result.stdout)
    combined = (result.stdout + result.stderr).lower()
    assert any(s in combined for s in ['assert', 'unreachable']), result.stderr
