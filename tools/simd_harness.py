# -----------------------------------------------------------------------------
# Lagomath: Lightweight Matrix and Vector Mathematics for Rabbits
#
# Copyright (c) 2025-2026 scepticalrabbit (Lloyd Fletcher)
# Licensed under the MIT License (see LICENSE file for details)
#
# Authors: scepticalrabbit (Lloyd Fletcher)
# -----------------------------------------------------------------------------

"""Generate static SIMD test/benchmark adapters without changing scalar APIs.

Only dispatch glue is generated. All numerical implementations live in the
reviewable *_simd source modules. Shared oracle fixtures are never rewritten.
"""
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MODULES=('sliceops','vecops','matops','rowops','linsolve')
BENCH_OPERATIONS={'dot','normL2','axpy','sum','max','add','mul','matmul','matvec',
                  'outer','outerAdd','transpose','rowops','gauss','lu','cholesky',
                  'factorLU','factorCholesky','luReuse','choleskyReuse','luBatch16',
                  'choleskyBatch16','det','inv','matmulRect','matvecRect',
                  'transposeRect','rowopsRect','addMatrix','stream','normL1','normL2Square','min','mean','maxAbs','allFinite','sub','div','scale','fill','permute','dotBatch3','subMatrix','mulMatrix','divMatrix','scaleMatrix','fillMatrix','matrixNorm','matrixMaxAbs','matrixAllFinite','trace','scaleRow','addScaledRow'}


def supported_benchmark(case):
    return case['operation'] in BENCH_OPERATIONS


def supported_case(case):
    return case['suite'] in ('vecops','matops','rowops','linsolve')


def transform(source,language,*,benchmark=False,locality=False):
    if language=='zig':
        source = source.replace(
            '@import("lagomath.zig")',
            '@import("lagomath")',
        )
        # Extended/metadata fixtures are outside this numerical adapter.
        source=source.replace('@import("extended_cases.zig").run(T, c, a, b)','error.UnsupportedSIMDCase')
    # Statically bind the canonical dispatch calls to explicit SIMD symbols.
    for module in MODULES:
        source=re.sub(r'lm\.'+module+r'\.(\w+)',lambda m:f'lm.{module}_simd.{m[1]}SIMD',source)
    if language=='zig':
        # Fixed and borrowed vector methods in the shared fixture adapter.
        if not benchmark:
            start=source.index('fn vectorFixed(');end=source.index('fn matrixFixed(')
            part=source[start:end]
            for op in ('normL1','normL2','normL2Square','sum','mean','min','max'):
                part=part.replace(f'v.{op}()',f'lm.vecops_simd.{op}VecSIMD(N,T,v)')
            for op in ('add','sub'):part=part.replace(f'v.{op}(w)',f'lm.vecops_simd.{op}VecSIMD(N,T,v,w)')
            source=source[:start]+part+source[end:]
            start=source.index('fn run(')
            part=source[start:]
            for op in ('normL1','normL2','normL2Square','sum','mean','min','max'):
                part=part.replace(f'v.{op}()',f'lm.vecops_simd.{op}VecViewSIMD(T,v)')
            for op in ('add','sub','mul','div'):
                part=part.replace(f'destination.{op}InPlace(&w)',f'lm.vecops_simd.{op}VecViewSIMD(T,destination,w,destination)')
            source=source[:start]+part
        source=source.replace('matrix.trace()','lm.matops_simd.traceMatViewSIMD(T,matrix)')
        # The fixed matrix section has compile-time dimensions.
        if not benchmark:
            start=source.index('fn matrixFixed(');end=source.index('fn solveFixed(')
            part=source[start:end].replace('lm.matops_simd.traceMatViewSIMD(T,matrix)','lm.matops_simd.traceMatSIMD(R,C,T,matrix)')
            part=part.replace('matrix.transpose()','lm.matops_simd.transposeMatSIMD(R,C,T,matrix)')
            part=part.replace('ops.det(T, matrix)','lm.smallmatops_simd.detMatSIMD(R,T,matrix)').replace('ops.invChecked(T, matrix, 0)','lm.smallmatops_simd.invMatCheckedSIMD(R,T,matrix,0)')
            part=re.sub(r'            const ops = [^\n]+;\n','',part)
            source=source[:start]+part+source[end:]
            source=source.replace('matrix.transpose(&dest)','lm.matops_simd.transposeMatViewSIMD(T,matrix,dest)')
        else:
            source=source.replace('a.transpose()','lm.matops_simd.transposeMatSIMD(N,N,T,a.*)')
            source=source.replace('matrix.transpose(&dest)','lm.matops_simd.transposeMatViewSIMD(T,matrix,dest)')
            source=source.replace('a.transpose()','lm.matops_simd.transposeMatSIMD(R,C,T,a)')
            # The rectangular fixed branch uses a value, not the kernel pointer.
            source=source.replace('lm.matops_simd.transposeMatSIMD(N,N,T,a.*) else av.transpose(&tv)','lm.matops_simd.transposeMatSIMD(R,C,T,a) else lm.matops_simd.transposeMatViewSIMD(T,av,tv)')
            source=source.replace('ops.det(T, a.*)','lm.smallmatops_simd.detMatSIMD(N,T,a.*)').replace('ops.inv(T, a.*)','lm.smallmatops_simd.invMatSIMD(N,T,a.*)')
            source=re.sub(r'        const ops = [^\n]+;\n','',source)
            source=source.replace('lm.MatViewOps(T).add(&matrix, &matrix2, &dest)','lm.matops_simd.addMatViewSIMD(T,matrix,matrix2,dest)')
            source=source.replace('''                for (array.slice) |v| checksum += v;''','''                checksum = lm.sliceops_simd.sumSIMD(T,array.slice);''')
        if benchmark:
            source=source.replace('batchDotScalar(T,a,b,out[0..c.shape[0]])','lm.vecops_simd.dotBatchSIMD(3,T,a,b,out[0..c.shape[0]])').replace('batchDotScalar(T, a, b, out[0..c.shape[0]])','lm.vecops_simd.dotBatchSIMD(3,T,a,b,out[0..c.shape[0]])')
            source=source.replace('@memset(out, 2)','lm.sliceops_simd.fillSIMD(T,out,2)')
            source=source.replace('dest.fill(2)','lm.matops_simd.fillMatViewSIMD(T,dest,2)')
            for method,name in [('sub','sub'),('mulElemWise','mulElemWise'),('divElemWise','divElemWise')]:
                source=source.replace(f'lm.MatViewOps(T).{method}(&matrix, &matrix2, &dest)',f'lm.matops_simd.{name}MatViewSIMD(T,matrix,matrix2,dest)')
            source=source.replace('lm.MatViewOps(T).mulScal(&matrix, 0.5, &dest)','lm.matops_simd.mulScalMatViewSIMD(T,matrix,0.5,dest)')
        if locality:
            source=source.replace('lm.matops_simd.mulMatMatViewSIMD(T, matrix, matrix2, dest)','matmulLocal(T,matrix,matrix2,dest)').replace('lm.matops_simd.mulMatMatViewSIMD(T, av, bv, ov)','matmulLocal(T,av,bv,ov)')
            source+='''
fn matmulLocal(comptime T:type,a:lm.MatView(T),b:lm.MatView(T),out:lm.MatView(T)) void {
    const W=32/@sizeOf(T);
    var row:usize=0;
    while(row<a.rows_num) : (row+=4) {
        var col:usize=0;
        while(b.cols_num-col>=W) : (col+=W) {
            var acc:[4][W]T=@splat(@splat(0));
            for(0..a.cols_num) |k| {
                inline for(0..4) |r| if(row+r<a.rows_num) {
                    inline for(0..W) |j| acc[r][j]+=a.get(row+r,k)*b.get(k,col+j);
                };
            }
            inline for(0..4) |r| if(row+r<a.rows_num) {
                inline for(0..W) |j| out.set(row+r,col+j,acc[r][j]);
            };
        }
        while(col<b.cols_num) : (col+=1) {
            for(row..@min(row+4,a.rows_num)) |r| {var v:T=0;for(0..a.cols_num) |k| v+=a.get(r,k)*b.get(k,col);out.set(r,col,v);}
        }
    }
}
'''
    if language != 'zig':
        raise ValueError(f'Unsupported language: {language}')
    for name in ('matrix', 'dest', 'tv'):
        source = source.replace(
            f'var {name} = lm.MatView', f'const {name} = lm.MatView'
        )
    return source


def width_source(bits):
    """Isolated benchmark/test snapshot; public 256-bit sources stay unchanged."""
    if bits not in (256, 512):
        raise ValueError('SIMD width must be 256 or 512')
    if bits == 256:
        return ROOT / 'src'
    dest = ROOT / 'build' / 'simd-width-512' / 'src'
    for source in (ROOT / 'src').rglob('*'):
        if source.suffix != '.zig':
            continue
        text = source.read_text()
        if source.stem.endswith('_simd'):
            text = re.sub(r'32\s*/\s*@sizeOf\(T\)', '64 / @sizeOf(T)', text)
        target = dest / source.relative_to(ROOT / 'src')
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_text() != text:
            target.write_text(text)
    return dest


def width_adapter(text, language, bits):
    """Match locality-control microtile width to the manual kernels."""
    if bits == 512 and language == 'zig':
        text = text.replace('const W=32/@sizeOf(T);', 'const W=64/@sizeOf(T);')
    return text
