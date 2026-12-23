# -----------------------------------------------------------------------------
# Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
#
# Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
# Licensed under the MIT License (see LICENSE file for details)
#
# Authors: scepticalrabbit (Lloyd Fletcher)
# -----------------------------------------------------------------------------

"""Check direction, ties and multiple-test decisions on known timing ranks."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('simd_statistics', Path(__file__).resolve().parents[2] / 'tools/analyze_simd_performance.py')
stats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stats)


def records(values):
    return [dict(ns=value, runs=1, sample=i) for i, value in enumerate(values)]


def test_separated_samples_have_correct_direction_and_exact_p():
    faster = stats.compare(records(range(1, 11)), records(range(21, 31)))
    slower = stats.compare(records(range(21, 31)), records(range(1, 11)))
    stats.adjust([faster, slower])
    assert faster['p'] == slower['p']
    assert abs(faster['p'] - 2 / 184756) < 1e-12
    assert faster['probability_manual_faster'] == 1
    assert slower['probability_manual_faster'] == 0
    assert faster['outcome'] == 'Faster'
    assert slower['outcome'] == 'Slower'


def test_identical_tied_samples_are_inconclusive():
    row = stats.compare(records([100] * 10), records([100] * 10))
    stats.adjust([row])
    assert row['method'] == 'exact-permutation-ties'
    assert row['p'] == 1
    assert row['probability_manual_faster'] == .5
    assert row['outcome'] == 'Not significant'


def test_adjustment_rejects_marginal_isolated_signal():
    rows = [dict(p=.03, speedup=2, probability_manual_faster=.9)]
    rows += [dict(p=.9, speedup=1, probability_manual_faster=.5) for _ in range(99)]
    stats.adjust(rows)
    assert stats.outcome(rows[0], 'p') == 'Faster'
    assert rows[0]['outcome'] == 'Not significant'
