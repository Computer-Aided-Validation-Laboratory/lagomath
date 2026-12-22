# -----------------------------------------------------------------------------
# Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
#
# Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
# Licensed under the MIT License (see LICENSE file for details)
#
# Authors: scepticalrabbit (Lloyd Fletcher)
# -----------------------------------------------------------------------------

"""Reproducible Wilcoxon rank-sum analysis of native SIMD timing samples."""
import argparse
import collections
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics

import scipy
from scipy.stats import PermutationMethod, false_discovery_control, mannwhitneyu

ROOT = Path(__file__).resolve().parents[1]
OUTCOMES = ('Faster', 'Not significant', 'Slower')


def read_samples(path):
    groups = collections.defaultdict(list)
    for line in path.read_text().splitlines():
        if line.startswith('{'):
            r = json.loads(line)
            assert r['runs'] > 0 and r['ns'] >= 0
            groups[r['id']].append(r)
    for records in groups.values():
        assert len(records) == 10
        assert {r['sample'] for r in records} == set(range(10))
    return groups


def outcome(row, field='q_bh'):
    if row[field] >= .05:
        return 'Not significant'
    # Require median and rank directions to agree before calling a speed change.
    if row['speedup'] > 1 and row['probability_manual_faster'] > .5:
        return 'Faster'
    if row['speedup'] < 1 and row['probability_manual_faster'] < .5:
        return 'Slower'
    return 'Not significant'


def compare(manual, automatic, **metadata):
    m = [r['ns'] / r['runs'] for r in manual]
    a = [r['ns'] / r['runs'] for r in automatic]
    assert {r['runs'] for r in manual} == {r['runs'] for r in automatic}
    # Exact small-sample null distribution, with exhaustive permutations for ties.
    method = 'exact' if len(set(m + a)) == len(m + a) else 'exact-permutation-ties'
    test_method = 'exact' if method == 'exact' else PermutationMethod(n_resamples=math.comb(len(m)+len(a),len(m)), batch=2048)
    result = mannwhitneyu(m, a, alternative='two-sided', method=test_method)
    return dict(**metadata, automatic_median_ns=statistics.median(a),
                manual_median_ns=statistics.median(m),
                automatic_min_ns=min(a), automatic_max_ns=max(a),
                manual_min_ns=min(m), manual_max_ns=max(m),
                speedup=statistics.median(a) / statistics.median(m),
                U_manual=float(result.statistic), p=float(result.pvalue), method=method,
                probability_manual_faster=1-float(result.statistic)/(len(m)*len(a)),
                samples_per_variant=len(m), runs_per_sample=manual[0]['runs'])


def adjust(rows):
    for method in ('bh', 'by'):
        adjusted = false_discovery_control([r['p'] for r in rows], method=method)
        for r, q in zip(rows, adjusted):
            r['q_' + method] = float(q)
    for r in rows:
        r['outcome'] = outcome(r)


def count(rows, field='q_bh'):
    c = collections.Counter(outcome(r, field) for r in rows)
    return [str(c[o]) for o in OUTCOMES]


def timing(ns):
    return f'{ns/1e6:.3f} ms' if ns >= 1e6 else f'{ns/1e3:.3f} µs' if ns >= 1e3 else f'{ns:.3f} ns'


def bucket(shape):
    n = max(shape)
    for upper, label in [(4, '1–4'), (16, '5–16'), (64, '17–64'), (256, '65–256'), (4096, '257–4,096')]:
        if n <= upper:
            return label
    return '>4,096'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prefix', required=True)
    parser.add_argument('--bits', required=True, type=int, choices=(256, 512))
    args = parser.parse_args()
    base = ROOT / 'benchmarks/results'
    manifest = {c['id']: c for c in json.loads((ROOT/'benchmarks/cases/manifest.json').read_text())['cases']}
    rows, controls, sources, summaries = [], [], {}, []
    for backend in ('zig',):
        loaded = {}
        backend_summaries = {}
        for variant in ('auto', 'manual', 'locality'):
            path = base / f'{args.prefix}-{backend}-{variant}.jsonl'
            loaded[variant] = read_samples(path)
            sources[str(path.relative_to(ROOT))] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            summary = json.loads(path.with_suffix('.summary.json').read_text())
            assert (
                summary['suspended_seconds'] is not None
                and summary['suspended_seconds'] <= 0.5
            )
            assert summary.get('simd_bits', 256) == args.bits
            assert set(summary['results']) == set(loaded[variant])
            backend_summaries[variant] = summary
            summaries.append(summary)
        assert (
            backend_summaries['auto']['manifest_sha256']
            == backend_summaries['manual']['manifest_sha256']
        )
        source_field = (
            'evaluated_source_hashes'
            if 'evaluated_source_hashes' in backend_summaries['auto']
            else 'source_hashes'
        )
        assert (
            backend_summaries['auto'][source_field]
            == backend_summaries['manual'][source_field]
        )
        assert loaded['auto'].keys() == loaded['manual'].keys()
        for key, m in loaded['manual'].items():
            case = manifest[key]
            metadata = dict(
                backend=backend,
                id=key,
                operation=case['operation'],
                representation=case['representation'],
                dtype=case['dtype'],
                shape=case['shape'],
                size_bucket=bucket(case['shape']),
            )
            rows.append(compare(m, loaded['auto'][key], **metadata))
            if key in loaded['locality']:
                controls.append(
                    compare(m, loaded['locality'][key], **metadata)
                )
    assert len(rows) == 1114 and len(controls) == 58
    adjust(rows)
    adjust(controls)
    zig_ver = summaries[0].get('zig', 'unknown')
    cpu_name = summaries[0].get('cpu', 'unknown')
    result = dict(
        bits=args.bits,
        zig=zig_ver,
        cpu=cpu_name,
        scipy=scipy.__version__,
        alpha=0.05,
        started_utc=min(s['started_utc'] for s in summaries),
        finished_utc=max(s['finished_utc'] for s in summaries),
        correction=(
            f'Benjamini-Hochberg across {len(rows)} primary tests; '
            f'{len(controls)} control tests separately'
        ),
        source_sha256=sources,
        results=rows,
        locality_controls=controls,
    )
    report_path = base / f'{args.prefix}.ranksum.json'
    report_path.write_text(json.dumps(result, indent=2) + '\n')
    csv_path = report_path.with_suffix('.csv')
    with csv_path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    title_suffix = ' AVX-512' if args.bits == 512 else ''
    out = [
        f'# {args.bits}-bit{title_suffix} Zig SIMD Performance Report',
        '',
        (
            f'Dataset: `{args.prefix}`, {cpu_name}, Zig {zig_ver}; '
            f'{len(rows):,} workloads comparing scalar/auto-vectorised Zig '
            f'against explicit {args.bits}-bit manual SIMD in wall-clock '
            'time per call (10 samples each).'
        ),
        '',
        (
            'Measured window (UTC, including traversal controls): '
            f"{result['started_utc']} to {result['finished_utc']}. "
            f'SciPy {scipy.__version__}.'
        ),
        '',
        '## Methodology',
        '',
        (
            '- Wall-clock time per operation (`elapsed_ns / repetitions`) '
            'measured with a native monotonic clock in Zig `ReleaseFast` '
            '(native CPU target, FP contraction disabled, compiler '
            f'auto-vectorisation enabled). Manual width: {args.bits // 32} '
            f'f32 / {args.bits // 64} f64 lanes. Allocation/JSON/setup '
            'excluded; dispatch, barriers and case-specific resets/copies '
            'included. No suspend detected.'
        ),
        (
            '- Two-sided Wilcoxon rank-sum / Mann-Whitney U test '
            '(exact U distribution, or exact permutation test for ties) '
            'with Benjamini-Hochberg FDR adjustment (`q_bh < 0.05`) across '
            f'all {len(rows):,} primary comparisons ({len(controls)} '
            'matching-traversal controls adjusted separately).'
        ),
        (
            '- Significant cases are labelled `Faster` or `Slower` only when '
            'median wall-clock time and rank directions agree. '
            '`Speedup = auto median / manual median` (> 1 favours manual SIMD).'
        ),
        '',
        '## Summary counts',
        '',
        '| Significant faster | Not significant | Significant slower | '
        'Not faster |',
        '|---:|---:|---:|---:|',
    ]
    c = count(rows)
    out.append(
        f'| {c[0]} | {c[1]} | {c[2]} | {int(c[1]) + int(c[2])} |'
    )
    out += [
        '',
        'Sensitivity to multiple-testing correction:',
        '',
        '| Correction | Faster | Not significant | Slower |',
        '|---|---:|---:|---:|',
    ]
    for label, field in [
        ('Unadjusted p < 0.05', 'p'),
        ('BH q < 0.05 (primary)', 'q_bh'),
        ('BY q < 0.05', 'q_by'),
    ]:
        out.append('| ' + ' | '.join([label] + count(rows, field)) + ' |')
    out += ['', '## Key findings', '']
    small = [r for r in rows if max(r['shape']) <= 16]
    large = [r for r in rows if max(r['shape']) > 16]
    sf, sn, ss = count(small)
    lf, ln, ls = count(large)
    out.append(
        f'- **Size trend:** dimensions <= 16 have {sf}/{len(small)} '
        f'significant wins and {ss} slowdowns (median speedup '
        f"{statistics.median(r['speedup'] for r in small):.3f}x); "
        f'dimensions > 16 have {lf}/{len(large)} wins and {ls} slowdowns '
        f"(median speedup {statistics.median(r['speedup'] for r in large):.3f}x)."
    )
    for op in ('dotBatch3', 'lu', 'cholesky', 'luReuse'):
        group = [r for r in rows if r['operation'] == op]
        f_cnt, n_cnt, s_cnt = count(group)
        med_ratio = statistics.median(r['speedup'] for r in group)
        out.append(
            f'- **`{op}`:** {f_cnt} faster / {n_cnt} not significant / '
            f'{s_cnt} slower; median speedup {med_ratio:.3f}x.'
        )
    dots = [
        r
        for r in rows
        if r['operation'] == 'dot'
        and r['representation'] == 'VecView'
        and r['shape'] == [1048576]
    ]
    if dots:
        detail = ', '.join(
            f"{r['dtype']}: {timing(r['automatic_median_ns'])} auto vs "
            f"{timing(r['manual_median_ns'])} manual ({r['speedup']:.2f}x)"
            for r in sorted(dots, key=lambda r: r['dtype'])
        )
        out.append(f'- **Million-element dot:** {detail}.')
    out += [
        '',
        '## Wall-clock performance by operation',
        '',
        'Each row summarises all shapes and dtypes for that operation '
        '(median of per-case median wall-clock times, plus fastest/slowest '
        'manual case).',
        '',
        '| Operation | Cases | Faster / NS / Slower | Median auto | '
        'Median manual | Manual range | Median speedup |',
        '|---|---:|---:|---:|---:|---:|---:|',
    ]
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r['operation']].append(r)
    for op, rr in sorted(groups.items()):
        f_cnt, n_cnt, s_cnt = count(rr)
        med_auto = timing(
            statistics.median(r['automatic_median_ns'] for r in rr)
        )
        med_man = timing(
            statistics.median(r['manual_median_ns'] for r in rr)
        )
        min_man = timing(min(r['manual_median_ns'] for r in rr))
        max_man = timing(max(r['manual_median_ns'] for r in rr))
        med_spd = f"{statistics.median(r['speedup'] for r in rr):.3f}x"
        out.append(
            f'| `{op}` | {len(rr)} | {f_cnt} / {n_cnt} / {s_cnt} | '
            f'{med_auto} | {med_man} | {min_man} - {max_man} | {med_spd} |'
        )
    out += [
        '',
        '## Wall-clock performance by size, dtype and representation',
        '',
    ]
    buckets = [
        ('size_bucket', ['1–4', '5–16', '17–64', '65–256', '257–4,096', '>4,096']),
        ('dtype', ['f32', 'f64']),
        ('representation', sorted({r['representation'] for r in rows})),
    ]
    for field, levels in buckets:
        out += [
            f'### {field}',
            '',
            '| Group | Cases | Faster / NS / Slower | Median auto | '
            'Median manual | Median speedup |',
            '|---|---:|---:|---:|---:|---:|',
        ]
        for level in levels:
            rr = [r for r in rows if r[field] == level]
            if rr:
                f_cnt, n_cnt, s_cnt = count(rr)
                med_auto = timing(
                    statistics.median(r['automatic_median_ns'] for r in rr)
                )
                med_man = timing(
                    statistics.median(r['manual_median_ns'] for r in rr)
                )
                med_spd = (
                    f"{statistics.median(r['speedup'] for r in rr):.3f}x"
                )
                out.append(
                    f'| {level} | {len(rr)} | {f_cnt} / {n_cnt} / {s_cnt} | '
                    f'{med_auto} | {med_man} | {med_spd} |'
                )
        out.append('')
    out += [
        '## Matrix multiplication: traversal control',
        '',
        'Comparator is scalar Zig using the same microtile traversal with '
        'compiler auto-vectorisation enabled.',
        '',
        '| Faster than control | Not significant | Slower than control |',
        '|---:|---:|---:|',
        '| ' + ' | '.join(count(controls)) + ' |',
        '',
        '| f64 square side | Control median | Manual median | '
        'Speedup vs control | q (BH) | Outcome |',
        '|---:|---:|---:|---:|---:|---|',
    ]
    for side in (16, 64, 128, 256, 512):
        rr = [
            r
            for r in controls
            if r['id'] == f'bench.matmul.MatView.{side}.f64'
        ]
        if rr:
            r = rr[0]
            out.append(
                f"| {side} | {timing(r['automatic_median_ns'])} | "
                f"{timing(r['manual_median_ns'])} | {r['speedup']:.3f}x | "
                f"{r['q_bh']:.3g} | {r['outcome']} |"
            )
    out += [
        '',
        '## Representative wins, losses and inconclusive cases',
        '',
        '| Case | Auto median | Manual median | Speedup | q (BH) | Outcome |',
        '|---|---:|---:|---:|---:|---|',
    ]
    for label in OUTCOMES:
        rr = sorted(
            [r for r in rows if r['outcome'] == label],
            key=lambda r: abs(
                r['automatic_median_ns'] - r['manual_median_ns']
            ),
            reverse=True,
        )[:3]
        for r in rr:
            out.append(
                f"| `{r['id']}` | {timing(r['automatic_median_ns'])} | "
                f"{timing(r['manual_median_ns'])} | {r['speedup']:.3f}x | "
                f"{r['q_bh']:.3g} | {label} |"
            )
    out += [
        '',
        '## All Zig benchmark wall-clock timings',
        '',
        '| Case | Auto median | Manual median | Speedup | Outcome |',
        '|---|---:|---:|---:|---|',
    ]
    for r in sorted(rows, key=lambda r: r['id']):
        out.append(
            f"| `{r['id']}` | {timing(r['automatic_median_ns'])} | "
            f"{timing(r['manual_median_ns'])} | {r['speedup']:.3f}x | "
            f"{r['outcome']} |"
        )
    out += [
        '',
        '## Data and reproduction',
        '',
        (
            f'- Per-case CSV: `benchmarks/results/{csv_path.name}` '
            '(machine-local, gitignored).'
        ),
        (
            f'- Full statistical JSON: `benchmarks/results/{report_path.name}` '
            '(machine-local, gitignored).'
        ),
        (
            '- Run benchmarks: '
            '`.venv/bin/python tools/run_simd_benchmarks.py '
            f'--label-prefix {args.prefix} --simd-bits {args.bits} '
            '--samples 10 --target-ms 10 --include-slow`'
        ),
        (
            '- Generate report: '
            '`.venv/bin/python tools/analyze_simd_performance.py '
            f'--prefix {args.prefix} --bits {args.bits}`'
        ),
        '',
    ]
    (ROOT / f'dev/perf_simd_{args.bits}.md').write_text('\n'.join(out))
    print('zig', dict(zip(OUTCOMES, count(rows))))


if __name__ == '__main__':
    main()
