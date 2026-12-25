#!/usr/bin/env python3
"""PDF가 글자 문서인지 그림으로만 된 파일인지, 그림의 해상도가 얼마인지 적는다. 같은 파일은 한 번만 센다.
사용: python3 -I kind.py <PDF 폴더> <결과.csv>   도구: poppler
글자문서: 앞 10쪽에서 고를 수 있는 글자가 쪽당 20자 이상. 그림해상도: 40만 화소가 넘는 그림의 가운데값(ppi)."""
import csv, hashlib, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
def run(*a): return subprocess.run(a, capture_output=True, text=True, errors='replace').stdout
def one(f):
    n = int(next(l.split()[1] for l in run('pdfinfo', str(f)).split('\n') if l.startswith('Pages')))
    t = len(''.join(run('pdftotext', '-l', '10', str(f), '-').split())) / min(n, 10)
    c = [l.split() for l in run('pdfimages', '-list', str(f)).split('\n')[2:]]
    d = [int(x[12]) for x in c if len(x) > 14 and x[12].isdigit() and int(x[3]) * int(x[4]) > 4e5]
    return [f.stem, hashlib.md5(f.read_bytes()).hexdigest(), '글자문서' if t >= 20 else '그림뿐', round(t), round(st.median(d)) if d else '']
F = sorted(Path(sys.argv[1]).glob('*.pdf')); seen = set()
with ThreadPoolExecutor(3) as ex, open(sys.argv[2], 'w', newline='') as o:
    w = csv.writer(o); w.writerow(['file', '종류', '쪽당 글자', '그림해상도'])
    for r in ex.map(one, F):
        if r[1] not in seen: seen.add(r[1]); w.writerow([r[0]] + r[2:])
