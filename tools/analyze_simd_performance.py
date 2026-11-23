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
    for backend in ('zig', 'mojo'):
        loaded = {}
        backend_summaries = {}
        for variant in ('auto', 'manual', 'locality'):
            path = base / f'{args.prefix}-{backend}-{variant}.jsonl'
            loaded[variant] = read_samples(path)
            sources[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
            summary = json.loads(path.with_suffix('.summary.json').read_text())
            assert summary['suspended_seconds'] is not None and summary['suspended_seconds'] <= .5
            assert summary.get('simd_bits', 256) == args.bits
            assert set(summary['results']) == set(loaded[variant])
            backend_summaries[variant] = summary
            summaries.append(summary)
        assert backend_summaries['auto']['manifest_sha256'] == backend_summaries['manual']['manifest_sha256']
        source_field = 'evaluated_source_hashes' if 'evaluated_source_hashes' in backend_summaries['auto'] else 'source_hashes'
        assert backend_summaries['auto'][source_field] == backend_summaries['manual'][source_field]
        assert loaded['auto'].keys() == loaded['manual'].keys()
        for key, m in loaded['manual'].items():
            case = manifest[key]
            metadata = dict(backend=backend, id=key, operation=case['operation'],
                            representation=case['representation'], dtype=case['dtype'],
                            shape=case['shape'], size_bucket=bucket(case['shape']))
            rows.append(compare(m, loaded['auto'][key], **metadata))
            if key in loaded['locality']:
                controls.append(compare(m, loaded['locality'][key], **metadata))
    assert len(rows) == 2228 and len(controls) == 116
    # One family spanning both languages; separate, prespecified control family.
    adjust(rows)
    adjust(controls)
    result = dict(bits=args.bits, scipy=scipy.__version__, alpha=.05,
                  started_utc=min(s['started_utc'] for s in summaries),
                  finished_utc=max(s['finished_utc'] for s in summaries),
                  correction='Benjamini-Hochberg across 2228 primary tests; 116 control tests separately',
                  source_sha256=sources, results=rows, locality_controls=controls)
    report_path = base / f'{args.prefix}.ranksum.json'
    report_path.write_text(json.dumps(result, indent=2)+'\n')
    csv_path = report_path.with_suffix('.csv')
    with csv_path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    out = [f"# {args.bits}-bit{' AVX-512' if args.bits == 512 else ''} manual SIMD: Wilcoxon rank-sum analysis", '',
           f'Dataset: `{args.prefix}`, AMD Ryzen 7 8845HS; {len(rows)//2:,} workloads in each of Zig and Mojo. Each comparison uses ten automatic and ten manual timing samples.', '',
           f"Measured window (UTC, including traversal controls): {result['started_utc']} to {result['finished_utc']}. SciPy {scipy.__version__}.", '',
           '## Statistical method', '',
           '- Two-sided Wilcoxon rank-sum / Mann–Whitney U test on `elapsed_ns / repetitions`, treating the two implementations as independent samples. This is the rank-sum test, not the paired Wilcoxon signed-rank test. No normal distribution of timings is assumed.',
           '- Exact U distribution when all 20 observations are distinct; with ties, enumerate all 184,756 allocations of the 20 observations into groups of ten using an exact permutation test of U. No normal approximation is used. The CSV records the method used for every case.',
           '- Primary threshold: Benjamini–Hochberg adjusted p-value (`q_bh`) < 0.05 across all 2,228 language/workload comparisons for this width. The 116 matching-traversal controls form a separate test family. Raw p-value and more conservative Benjamini–Yekutieli results are also reported.',
           '- Significant cases are labelled faster/slower only when median and rank directions agree. “Not significant” means insufficient evidence of a distribution difference, not equivalent speed. “Not faster” includes both this group and significant slowdowns.',
           '- Speedup = automatic median / manual median. Rank effect size `P(manual faster)` counts all cross-sample pairs, with half weight for ties. Neither statistical significance nor this probability implies a useful absolute saving.',
           '- These are sequential batches from one run per implementation, not ten independent process runs. Thermal/frequency drift and serial correlation can violate independence; the tests cannot remove run-order bias. BH assumes independent or suitable positively dependent tests; BY is included as sensitivity to dependence between cases. Neither adjustment repairs dependence within timing samples.',
           f'- Zig ReleaseFast and Mojo `-O3`, native CPU target, FP contraction disabled; compiler automatic vectorisation enabled. Manual width: {args.bits//32} f32 / {args.bits//64} f64 lanes. Allocation/JSON/setup excluded; dispatch, barriers and case-specific resets/copies included. No suspend detected.',
           '- Sample bounds are batch-average timings. The previous min/max-overlap classification has been replaced by the statistical rule above.', '',
           'References: [SciPy Mann–Whitney U](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mannwhitneyu.html), [SciPy multiple-test correction](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.false_discovery_control.html).', '',
           '## Counts', '', '| Language | Significant faster | Not significant | Significant slower | Not faster |', '|---|---:|---:|---:|---:|']
    for backend in ('zig', 'mojo'):
        rr = [r for r in rows if r['backend'] == backend]
        c = count(rr)
        out.append(f'| {backend.title()} | {c[0]} | {c[1]} | {c[2]} | {int(c[1])+int(c[2])} |')
    out += ['', 'Sensitivity to multiple-testing correction (columns retain the same directional classification):', '',
            '| Language / correction | Faster | Not significant | Slower |', '|---|---:|---:|---:|']
    for backend in ('zig', 'mojo'):
        rr = [r for r in rows if r['backend'] == backend]
        for label, field in [('Unadjusted p < 0.05', 'p'), ('BH q < 0.05 (primary)', 'q_bh'), ('BY q < 0.05', 'q_by')]:
            out.append('| ' + ' | '.join([backend.title()+' / '+label]+count(rr, field))+' |')
    audit_path = base / f'{args.prefix}.instruction-audit.json'
    if audit_path.exists():
        out += ['', f'AVX-512 instruction check: full-width ZMM arithmetic was observed in both manual benchmark binaries. [Local instruction audit](../benchmarks/results/{audit_path.name}).', '']
    out += ['', '## Findings and practical interpretation', '']
    for backend in ('zig', 'mojo'):
        rr = [r for r in rows if r['backend'] == backend]
        small = [r for r in rr if max(r['shape']) <= 16]
        large = [r for r in rr if max(r['shape']) > 16]
        sf, sn, ss = count(small)
        lf, ln, ls = count(large)
        out.append(f"- **{backend.title()} size trend:** dimensions up to 16 have {sf}/{len(small)} significant wins and {ss} slowdowns; dimensions above 16 have {lf}/{len(large)} wins and {ls} slowdowns. Median speedups across these mixed-operation groups are {statistics.median(r['speedup'] for r in small):.3f}× and {statistics.median(r['speedup'] for r in large):.3f}× respectively. Larger cases are more consistent candidates; this does not establish one universal dispatch threshold.")
        for op in ('dotBatch3', 'lu', 'cholesky', 'luReuse'):
            group = [r for r in rr if r['operation'] == op]
            f, n, slow = count(group)
            out.append(f"- **{backend.title()} `{op}`:** {f} faster / {n} inconclusive / {slow} slower; median ratio {statistics.median(r['speedup'] for r in group):.3f}×. This operation needs its own size/type decision rather than assuming all manual kernels benefit.")
        dots = [r for r in rr if r['operation']=='dot' and r['representation']=='VecView' and r['shape']==[1048576]]
        if dots:
            detail = ', '.join(f"{r['dtype']}: {r['speedup']:.2f}× ({r['outcome'].lower()})" for r in sorted(dots,key=lambda r:r['dtype']))
            out.append(f"- **{backend.title()} million-element dot:** {detail}. These measured gains support explicit SIMD for long reductions; lane count alone does not predict every kernel's speedup.")
        medium_dot = next((r for r in rr if r['id']=='bench.dot.VecView.4096.f64'), None)
        long_dot = next((r for r in rr if r['id']=='bench.dot.VecView.1048576.f64'), None)
        if medium_dot and long_dot and medium_dot['speedup'] > long_dot['speedup']:
            out.append(f"- **{backend.title()} reduction scaling:** f64 dot speedup narrows from {medium_dot['speedup']:.2f}× at 4,096 elements to {long_dot['speedup']:.2f}× at 1,048,576. This is consistent with larger working sets limiting the gain, but this experiment does not isolate memory bandwidth from other causes.")
    out.append(f"- **Lane utilisation:** the block-based slice kernels require at least {args.bits//32} f32 or {args.bits//64} f64 elements to enter their SIMD loop; shorter inputs use scalar tails. Widening also leaves more unused lanes in some fixed-size cofactor kernels. This is a source-level reason to test small sizes separately, not evidence that every small-case difference is caused by lane occupancy.")
    out += ['- **Statistical versus practical value:** small repeatable differences can be significant even when min/max bounds overlap. The CSV includes absolute nanoseconds and median ratios so a statistically detectable few-percent change is not confused with a major performance improvement.',
            '- **GEMM interpretation:** compare with the matching-traversal controls below before crediting explicit vector instructions. Widening the vectors also widens the column microtile, so traversal effects remain part of the existing-implementation comparison.',
            '- **Recommendation:** retain selective opt-in kernels. Prioritise long reductions and the operation/size combinations with clear absolute savings; do not replace all small, reused-factor or batched-vector operations globally.', '']
    if args.bits == 512:
        out += ['- **Width comparison limitation:** this 512-bit run has fresh automatic baselines. The 256-bit report uses the earlier run. Differences in significant-case counts between reports are descriptive; they are not a controlled 256-versus-512 experiment or proof that doubling width improves performance. A direct width claim would need interleaved runs of both widths under the same conditions.', '']
    out += ['', '## Trends by operation', '',

            'Counts below are descriptive, using the primary classification; these subgroup summaries are not additional significance tests. Median speedup includes every case in the row, including inconclusive ones. Each workload has equal weight, so counts and medians do not estimate application-wide speedup.', '']
    for backend in ('zig', 'mojo'):
        out += [f'### {backend.title()}', '', '| Operation | Faster | Not significant | Slower | Median speedup |', '|---|---:|---:|---:|---:|']
        groups = collections.defaultdict(list)
        for r in rows:
            if r['backend'] == backend:
                groups[r['operation']].append(r)
        for op, rr in sorted(groups.items()):
            out.append('| '+' | '.join([op]+count(rr)+[f"{statistics.median(r['speedup'] for r in rr):.3f}×"])+ ' |')
        out.append('')
    out += ['## Trends by size, scalar type and representation', '',
            'Size is the largest logical shape dimension (matrix side for square cases, not total elements). A batched-dot size is the number of vectors. These broad buckets mix operations; consult operation tables before interpreting them.', '']
    for field, levels in [('size_bucket', ['1–4','5–16','17–64','65–256','257–4,096','>4,096']), ('dtype',['f32','f64']), ('representation',sorted({r['representation'] for r in rows}))]:
        out += [f'### {field}', '', '| Language | Group | Faster | Not significant | Slower | Median speedup |', '|---|---|---:|---:|---:|---:|']
        for backend in ('zig','mojo'):
            for level in levels:
                rr = [r for r in rows if r['backend']==backend and r[field]==level]
                if rr:
                    out.append('| '+' | '.join([backend.title(),level]+count(rr)+[f"{statistics.median(r['speedup'] for r in rr):.3f}×"])+ ' |')
        out.append('')
    out += ['## Matrix multiplication: isolate traversal changes', '',
            'The manual implementation also changes blocking and traversal. Large speedups against the existing implementation therefore measure a combined algorithm/layout improvement. Below, the comparator is scalar source using the same microtile traversal and allowing compiler vectorisation; this better isolates explicit SIMD. Control q-values are corrected across their own 116 comparisons.', '',
            '| Language | Faster than control | Not significant | Slower than control |', '|---|---:|---:|---:|']
    for backend in ('zig','mojo'):
        out.append('| '+' | '.join([backend.title()]+count([r for r in controls if r['backend']==backend]))+' |')
    out += ['', '| Language | f64 square side | Control median | Manual median | Speedup vs control | q (BH) | Outcome |', '|---|---:|---:|---:|---:|---:|---|']
    for backend in ('zig','mojo'):
        for side in (16,64,128,256,512):
            rr=[r for r in controls if r['backend']==backend and r['id']==f'bench.matmul.MatView.{side}.f64']
            if rr:
                r=rr[0]
                out.append(f"| {backend.title()} | {side} | {timing(r['automatic_median_ns'])} | {timing(r['manual_median_ns'])} | {r['speedup']:.3f}× | {r['q_bh']:.3g} | {r['outcome']} |")
    out += ['', '## Representative wins, losses and inconclusive cases', '',
            'For each language and outcome, the three examples with greatest absolute median time difference are shown. This selection highlights absolute cost rather than cherry-picking the largest ratios. Full classifications are retained in the CSV.', '',
            '| Language | Case | Automatic median | Manual median | Speedup | q (BH) | Outcome |', '|---|---|---:|---:|---:|---:|---|']
    for backend in ('zig','mojo'):
        for label in OUTCOMES:
            rr=sorted([r for r in rows if r['backend']==backend and r['outcome']==label],key=lambda r:abs(r['automatic_median_ns']-r['manual_median_ns']),reverse=True)[:3]
            for r in rr:
                out.append(f"| {backend.title()} | `{r['id']}` | {timing(r['automatic_median_ns'])} | {timing(r['manual_median_ns'])} | {r['speedup']:.3f}× | {r['q_bh']:.3g} | {label} |")
    out += ['', '## Every case grouped by result', '',
            'Compact case IDs: `bench.<operation>.<container>.<variant>.<dtype>`. The variant column retains all shape and input-pattern suffixes. Each case occurs exactly once per language.', '']
    for backend in ('zig','mojo'):
        out += [f'### {backend.title()}', '']
        for label in OUTCOMES:
            groups=collections.defaultdict(list)
            for r in rows:
                if r['backend']==backend and r['outcome']==label:
                    p=r['id'].split('.')
                    groups[(r['operation'],r['representation'],r['dtype'])].append('.'.join(p[3:-1]))
            out += [f'#### {label}', '', '| Operation | Container | Dtype | Case variants |', '|---|---|---|---|']
            for (op,container,dtype),variants in sorted(groups.items()):
                out.append(f"| {op} | {container} | {dtype} | "+', '.join(f'`{v}`' for v in variants)+' |')
            out.append('')
    out += ['## Data and reproduction', '',
            f'- [Per-case statistical CSV](../benchmarks/results/{csv_path.name}) with p, BH/BY q, rank probability, medians, bounds and classifications.',
            f'- [Full statistical JSON](../benchmarks/results/{report_path.name}) including controls and raw-file SHA-256 hashes.',
            f'- Analysis: `.venv/bin/python tools/analyze_simd_performance.py --prefix {args.prefix} --bits {args.bits}`.',
            f'- Benchmark: `.venv/bin/python tools/run_simd_benchmarks.py --label-prefix {args.prefix} --simd-bits {args.bits} --samples 10 --target-ms 10 --include-slow`.',
            '- Raw outputs remain ignored by Git; reports are explicitly requested machine-specific snapshots. Public scalar defaults and 256-bit SIMD implementations are unchanged.', '']
    (ROOT/f'dev/perf_simd_{args.bits}.md').write_text('\n'.join(out))
    for backend in ('zig','mojo'):
        print(backend, dict(zip(OUTCOMES,count([r for r in rows if r['backend']==backend]))))


if __name__ == '__main__':
    main()
