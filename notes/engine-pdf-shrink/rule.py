#!/usr/bin/env python3
"""압축하기 전에 무엇을 보면 줄어들지를 가릴 수 있는지 표로 낸다.
사용: python3 -I rule.py <measurements.csv> <결과 폴더>
measurements.csv는 measure.py와 kind.py의 결과를 파일 이름으로 합치고 「묶음」 열을 붙인 것이다."""
import csv, statistics as st, sys
from pathlib import Path
R = []
for r in csv.DictReader(open(sys.argv[1])):
    r = {k: (v if k in ('묶음', 'file', '종류') else float(v or 0)) for k, v in r.items()}
    r['쪽당KB'] = r['원본'] / r['쪽'] / 1024; r.update({n: 100 - 100 * r[c] / r['원본'] for n, c in (('300', 'printer'), ('150', 'ebook'), ('72', 'screen'))}); R.append(r)
O = Path(sys.argv[2])
def row(n, x):
    c = [n, len(x)]
    for k in ('300', '150', '72'): c += [round(st.median(r[k] for r in x)), sum(r[k] < 10 for r in x), sum(r[k] >= 40 for r in x), sum(r[k] >= 50 for r in x), sum(r[k] < 0 for r in x)]
    return c
HEAD = ['무엇', '파일'] + [f'{k}dpi 설정: {c}' for k in ('300', '150', '72') for c in ('감소율 중앙값(%)', '10%도 안 준 파일', '40% 넘게 준 파일', '절반 넘게 준 파일', '커진 파일')]
def out(name, rows):
    with open(O / name, 'w', newline='') as o: w = csv.writer(o); w.writerow(HEAD); w.writerows(rows)
BIN = ((0, 100, '쪽당 100KB 미만'), (100, 200, '쪽당 100~200KB'), (200, 1e9, '쪽당 200KB 이상'))
big = [r for r in R if r['묶음'] == '보도자료 1.5MB 이상']; small = [r for r in R if r['묶음'] in ('법령 서식', '보도자료 1.5MB 미만')]
im = [r for r in R if r['묶음'].startswith('인터넷') and r['그림해상도']]
out('text-pdf-by-size-per-page.csv', [row(n, [r for r in big if a <= r['쪽당KB'] < b]) for a, b, n in BIN] + [row('참고: 작은 문서 전체', small)])
out('image-pdf-by-resolution.csv', [row('전체', im), row('그림 225dpi 이하', [r for r in im if r['그림해상도'] <= 225]), row('그림 225dpi 초과', [r for r in im if r['그림해상도'] > 225])] + [row(n, [r for r in im if a <= r['쪽당KB'] < b]) for a, b, n in BIN])
x = [r for r in im if r['150'] < 10]; q = [100 - 100 * r['ebook에 화질까지 낮춤'] / r['원본'] for r in x]
with open(O / 'image-pdf-lower-quality.csv', 'w', newline='') as o:
    w = csv.writer(o); w.writerow(['150dpi 설정에서 10%도 안 준 그림 PDF', '화질까지 낮춘 뒤 감소율 중앙값(%)', '그래도 10%도 안 준 파일', '40% 넘게 준 파일']); w.writerow([len(x), round(st.median(q)), sum(v < 10 for v in q), sum(v >= 40 for v in q)])
with open(O / 'simulated-scans.csv', 'w', newline='') as o:
    w = csv.writer(o); w.writerow(['스캔 방식', '쪽', '쪽당 KB', '150dpi 설정 뒤', '72dpi 설정 뒤'])
    for k in ('컬러300', '컬러200', '회색300', '흑백300'):
        s = [r for r in R if r['file'].startswith(k + '_')]; p = sum(r['쪽'] for r in s); w.writerow([k + 'dpi', int(p)] + [round(sum(r[c] for r in s) / p / 1024) for c in ('원본', 'ebook', 'screen')])
A = [r for r in im if r['150'] < 10]; pc = lambda r, d: 100 - 100 * r[f'{d}dpi까지 무조건 낮춤'] / r['원본']
with open(O / 'image-pdf-forced-dpi.csv', 'w', newline='') as o:
    w = csv.writer(o); w.writerow(['그림 PDF 묶음', '파일'] + [f'{d}dpi까지 무조건 낮춤: {c}' for d in (144, 120, 100) for c in ('감소율 중앙값(%)', '10%도 안 준 파일', '40% 넘게 준 파일')])
    both = [r for r in A if pc(r, 144) < 10]
    for n, x in (('전체', im), ('그림 150dpi 이하', [r for r in im if r['그림해상도'] <= 150]), ('그림 151~225dpi', [r for r in im if 150 < r['그림해상도'] <= 225]), ('그림 225dpi 초과', [r for r in im if r['그림해상도'] > 225]), ('150dpi 설정과 144dpi 강제에서 모두 10%도 안 준 파일', both)):
        w.writerow([n, len(x)] + [v for d in (144, 120, 100) for v in (round(st.median(pc(r, d) for r in x)), sum(pc(r, d) < 10 for r in x), sum(pc(r, d) >= 40 for r in x))])
    w.writerow(['위 파일 가운데 그림 150dpi 이하', sum(r['그림해상도'] <= 150 for r in both)])
with open(O / 'simulated-scans.csv', 'w', newline='') as o:
    C = [('원본', '쪽당 KB'), ('ebook', '150dpi 설정 뒤'), ('144dpi까지 무조건 낮춤', '144dpi까지 무조건'), ('100dpi까지 무조건 낮춤', '100dpi까지 무조건'), ('screen', '72dpi 설정 뒤')]
    w = csv.writer(o); w.writerow(['스캔 방식', '쪽'] + [c for _, c in C])
    for k in ('컬러300', '컬러200', '회색300', '흑백300'):
        s = [r for r in R if r['file'].startswith(k + '_')]; p = sum(r['쪽'] for r in s); w.writerow([k + 'dpi', int(p)] + [round(sum(r[c] for r in s) / p / 1024) for c, _ in C])
# 첫 압축(150dpi 설정)에서 10%도 안 준 파일을 100dpi까지 낮췄을 때, 쪽당 용량으로 갈리는지
bg = [r for r in csv.DictReader(open(sys.argv[1])) if (r['묶음'] == '보도자료 1.5MB 이상' or (r['묶음'].startswith('인터넷') and r['그림해상도']))]
n = lambda r, c: 100 - 100 * int(r[c]) / int(r['원본']); k = lambda r: int(r['원본']) / float(r['쪽']) / 1024; t = lambda r: '글자가 골라짐' if r['묶음'].startswith('보도') else '글자가 안 골라짐'; c = '100dpi까지 무조건 낮춤'
with open(O / 'stuck-then-100dpi.csv', 'w', newline='') as o:
    w = csv.writer(o); w.writerow(['대상', '종류', '쪽당 용량', '파일', '100dpi에서 10% 이상 준 파일', '100dpi에서 40% 이상 준 파일'])
    for name, x in (('첫 압축에서 10%도 안 준 파일', [r for r in bg if n(r, 'ebook') < 10]), ('잰 파일 전체', bg)):
        for kind in ('글자가 안 골라짐', '글자가 골라짐', '합계'):
            y = [r for r in x if kind in ('합계', t(r))]
            for lab, a, b in (('200KB 미만', 0, 200), ('200KB 이상', 200, 1e9)):
                z = [r for r in y if a <= k(r) < b]; w.writerow([name, kind, lab, len(z), sum(n(r, c) >= 10 for r in z), sum(n(r, c) >= 40 for r in z)])
    for cut in (150, 200, 250, 300):
        x = [r for r in bg if n(r, 'ebook') < 10]; lo = [r for r in x if k(r) < cut]; hi = [r for r in x if k(r) >= cut]
        w.writerow([f'기준선을 {cut}KB로 옮기면', '합계', '미만 / 이상', f'{len(lo)} / {len(hi)}', f'{sum(n(r, c) >= 10 for r in lo)} / {sum(n(r, c) >= 10 for r in hi)}', f'{sum(n(r, c) >= 40 for r in lo)} / {sum(n(r, c) >= 40 for r in hi)}'])
