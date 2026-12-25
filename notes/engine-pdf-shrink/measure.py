#!/usr/bin/env python3
"""PDF가 무엇으로 용량을 차지하는지(그림·글꼴·나머지) 나누고, 압축 설정별로 얼마나 줄어드는지 잰다.
사용: python3 -I measure.py <PDF 폴더> <결과.csv> [동시 실행 수]   도구: Ghostscript, poppler"""
import csv, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
SET = ('printer', 'ebook', 'screen')
def run(*a): return subprocess.run(a, capture_output=True, text=True, errors='replace').stdout
def size(v):
    m = re.match(r'([\d.]+)([BKMG])', v); return float(m.group(1)) * {'B': 1, 'K': 1024, 'M': 1024**2, 'G': 1024**3}[m.group(2)] if m else 0
def fonts(f):
    """글꼴 파일 스트림의 저장된 크기 합. FontFile 참조를 따라 Length를 읽는다(간접 Length와 객체 스트림 안은 빠질 수 있다)."""
    b = f.read_bytes(); n = 0
    for r in set(re.findall(rb'/FontFile[23]?\s+(\d+)\s+0\s+R', b)):
        m = re.search(rb'(?<!\d)' + r + rb'\s+0\s+obj(.{0,300}?)stream', b, re.S)
        if m:
            l = re.search(rb'/Length\s+(\d+)(\s+0\s+R)?', m.group(1))
            if l and not l.group(2): n += int(l.group(1))
            elif l:
                q = re.search(rb'(?<!\d)' + l.group(1) + rb'\s+0\s+obj\s*(\d+)', b); n += int(q.group(1)) if q else 0
    return n
def one(f):
    img, ids, ppi = 0, set(), []
    for l in run('pdfimages', '-list', str(f)).split('\n')[2:]:
        c = l.split()
        if len(c) >= 16:
            ppi.append(int(c[12]) if c[12].isdigit() else 0)
            if c[10] not in ids: ids.add(c[10]); img += size(c[14])
    a = f.stat().st_size; r = dict(file=f.stem, 쪽=re.search(r'Pages: +(\d+)', run('pdfinfo', str(f))).group(1), 원본=a, 그림=round(img), 글꼴=fonts(f), 그림수=len(ids), 최고해상도=max(ppi or [0]))
    for s in SET:
        with tempfile.TemporaryDirectory() as d:
            o = Path(d) / 'o.pdf'; subprocess.run(['nice', 'gs', '-q', '-dNOPAUSE', '-dBATCH', '-sDEVICE=pdfwrite', f'-dPDFSETTINGS=/{s}', f'-sOutputFile={o}', str(f)], capture_output=True)
            r[s] = o.stat().st_size if o.exists() else ''
    return r
if __name__ == '__main__':
    F = sorted(Path(sys.argv[1]).glob('*.pdf')); n = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    with open(sys.argv[2], 'w', newline='') as o:
        w = None
        with ThreadPoolExecutor(n) as ex:
            for r in ex.map(one, F):
                if not w: w = csv.DictWriter(o, r.keys()); w.writeheader()
                w.writerow(r); o.flush()
    print(len(F), '개')
