# -----------------------------------------------------------------------------
# Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
#
# Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
# Licensed under the MIT License (see LICENSE file for details)
#
# Authors: scepticalrabbit (Lloyd Fletcher)
# -----------------------------------------------------------------------------

"""Verify explicit SIMD against the existing independent numerical fixtures."""
import argparse
import json
from pathlib import Path
import sys
from quiet import run
from simd_harness import ROOT, transform, supported_case, width_source


def prepare():
    dest=ROOT/'build/simd-cases'
    dest.mkdir(parents=True,exist_ok=True)
    cases=json.loads((ROOT/'tests/cases/all.json').read_text())
    cases['cases']=[c for c in cases['cases'] if supported_case(c)]
    (dest/'cases.json').write_text(json.dumps(cases))
    (dest/'data.zig').write_text('pub const data = @embedFile("cases.json");\n')
    zig = transform((ROOT / 'src/case_runner.zig').read_text(), 'zig')
    (dest / 'cases.zig').write_text(zig)
    return dest, cases['cases']


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--simd-bits',type=int,choices=[256,512],default=256)
    args=parser.parse_args()
    library=width_source(args.simd_bits)
    dest,cases=prepare()
    for mode in ('Debug','ReleaseFast'):
        library_arg = '-Dlibrary-source=' + str(
            (library / 'lagomath.zig').relative_to(ROOT)
        )
        run(
            [
                'zig',
                'build',
                'cases',
                f'-Doptimize={mode}',
                '-Dcpu=native',
                library_arg,
                '-Dcases-source=build/simd-cases/cases.zig',
                '-Dcases-data=build/simd-cases/data.zig',
                '--',
                '--quiet',
            ],
            label='simd-cases-zig-' + mode,
        )
        print(f'{len(cases)} SIMD Zig cases passed ({mode})', flush=True)


if __name__ == '__main__':
    main()
