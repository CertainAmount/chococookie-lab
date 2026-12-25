#!/usr/bin/env python3
"""그림을 정한 해상도까지 무조건 낮추고 JPEG 품질 75쯤으로 다시 저장했을 때의 용량을 잰다(문턱 1.0배).
DPI와 품질을 직접 적는 압축 도구를 흉내 낸 설정이고, 특정 도구의 결과가 아니다.
사용: python3 -I force.py <PDF 폴더> <결과.csv> <결과 PDF 폴더> 144 120 100   도구: Ghostscript"""
import csv, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
src, out, keep, D = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), sys.argv[4:]
Q = '<< /ColorImageDict << /QFactor 0.5 /Blend 1 /HSamples [2 1 1 2] /VSamples [2 1 1 2] >> /GrayImageDict << /QFactor 0.5 /Blend 1 /HSamples [2 1 1 2] /VSamples [2 1 1 2] >> >> setdistillerparams'
def one(f):
    r = [f.stem, f.stat().st_size]
    for d in D:
        o = keep / f'{f.stem}-{d}.pdf'
        subprocess.run(['nice', 'gs', '-q', '-dNOPAUSE', '-dBATCH', '-sDEVICE=pdfwrite', '-dPDFSETTINGS=/ebook', '-dPassThroughJPEGImages=false', '-dAutoFilterColorImages=false', '-dAutoFilterGrayImages=false', '-dColorImageFilter=/DCTEncode', '-dGrayImageFilter=/DCTEncode',
                        f'-dColorImageResolution={d}', f'-dGrayImageResolution={d}', '-dColorImageDownsampleThreshold=1.0', '-dGrayImageDownsampleThreshold=1.0', f'-sOutputFile={o}', '-c', Q, '-f', str(f)], capture_output=True)
        r.append(o.stat().st_size if o.exists() else '')
    return r
with ThreadPoolExecutor(3) as ex, open(out, 'w', newline='') as o:
    w = csv.writer(o); w.writerow(['file', '원본'] + [f'{d}dpi 강제' for d in D]); w.writerows(ex.map(one, sorted(src.glob('*.pdf'))))
