#!/usr/bin/env python3
"""변환 PDF를 공식 PDF와 대조한다. 사용: python3 -I compare.py <작업폴더> <방법폴더이름>...   결과: compare-<방법>.csv
두 쪽을 한 장에 모아 찍은 공식 PDF는 쪽수 비교에서 뺀다. 판정: 공식 PDF에는 가로 쪽이 있는데 변환 결과에는 가로 쪽이 없을 때.
어긋난 줄: 같은 쪽에 똑같이 있는 줄인데 세로 위치가 쪽 높이의 2%(A4에서 약 6mm) 넘게 다른 것.
rhwp처럼 글자 위치 JSON이 있으면 그것을 쓰고, 쪽 밖으로 나간 글자는 빠진 것으로 센다.
줄: 같은 높이의 글자를 이어 붙인 것. '줄 유지'는 공식 PDF의 줄이 변환 PDF 같은 쪽에 똑같이 있는 비율."""
import csv, json, re, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
Z = lambda t: re.sub(r'[^가-힣A-Za-z0-9]', '', t)
def pages(f):
    x = subprocess.run(['pdftotext', '-bbox', str(f), '-'], capture_output=True, text=True).stdout; out = []
    for p in re.findall(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', x, re.S):
        w = sorted((((float(b) + float(d)) / 2, float(a), Z(re.sub(r'&\w+;', '', t))) for a, b, c, d, t in re.findall(r'xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>', p[2])))
        L, cur, y = [], [], None
        for m, a, t in w:
            if y is not None and m - y > 3.5: L.append((y0, cur)); cur = []
            if not cur: y0 = m
            cur.append((a, t)); y = m
        if cur: L.append((y0, cur))
        H = float(p[1]); L = [(round(v / H, 4), ''.join(t for _, t in sorted(l))) for v, l in L]
        out.append((float(p[0]) > H, [s for _, s in L if s], [v for v, s in L if s]))
    return out
def pages_json(f):
    out = []
    for p in json.loads(f.read_text()):
        w = sorted((y, x, Z(s)) for x, y, s in p['t'] if 0 <= y <= p['h'] and -5 <= x <= p['w']); L, cur, y0 = [], [], None
        for y, x, s in w:
            if y0 is not None and y - y0 > 4.5: L.append((v0, cur)); cur = []
            if not cur: v0 = y
            cur.append((x, s)); y0 = y
        if cur: L.append((v0, cur))
        L = [(round(v / p['h'], 4), ''.join(t for _, t in sorted(l, key=lambda q: q[0]))) for v, l in L]
        out.append((p['w'] > p['h'], [s for _, s in L if s], [v for v, s in L if s]))
    return out
def one(W, i, src, m):
    c = W / m / f'{i}.json'; c = c if c.exists() else W / m / f'{i}.pdf'
    if not c.exists(): return dict(newsId=i, 방법=m, 상태='변환 안 됨')
    a, b = pages(W / f'{i}.pdf'), (pages_json(c) if c.suffix == '.json' else pages(c)); two = any(x[0] for x in a) and not any(x[0] for x in b)
    A, B = Counter(''.join(s for _, l, _ in a for s in l)), Counter(''.join(s for _, l, _ in b for s in l)); n = sum(A.values())
    keep = sum(sum((Counter(x) & Counter(y)).values()) for (_, x, _), (_, y, _) in zip(a, b)); tot = sum(len(x) for _, x, _ in a)
    same = sum(sum((Counter(''.join(x)) & Counter(''.join(y))).values()) for (_, x, _), (_, y, _) in zip(a, b))
    off = []   # 같은 쪽에 똑같이 있는 줄(한 번만 나오는 줄)의 세로 위치 차이, 쪽 높이 대비 %
    for (_, x, u), (_, y, v) in zip(a, b):
        cx, cy = Counter(x), Counter(y); py = {s: q for s, q in zip(y, v)}
        off += [abs(q - py[s]) * 100 for s, q in zip(x, u) if len(s) > 3 and cx[s] == 1 and cy.get(s) == 1]
    last = sum(len(s) for s in b[-1][1]) if b else 0
    return dict(newsId=i, 방법=m, 상태='모아찍기 PDF' if two else '비교', 공식쪽=len(a), 변환쪽=len(b), 글자=n, 빠진글자=sum((A - B).values()), 더생긴글자=sum((B - A).values()),
                같은쪽글자비율=round(100 * same / n, 1) if n else '', 줄=tot, 줄유지비율=round(100 * keep / tot, 1) if tot else '',
                어긋난줄=sum(o > 2 for o in off), 가장큰어긋남=round(max(off), 1) if off else '', 마지막쪽글자=last)
if __name__ == '__main__':
    W = Path(sys.argv[1]); S = sorted(x for x in W.iterdir() if x.suffix in ('.hwp', '.hwpx')); R = []
    with ThreadPoolExecutor(4) as ex:
        for m in sys.argv[2:]: R += list(ex.map(lambda f: one(W, f.stem, f, m), S))
    K = ['newsId', '방법', '상태', '공식쪽', '변환쪽', '글자', '빠진글자', '더생긴글자', '같은쪽글자비율', '줄', '줄유지비율', '어긋난줄', '가장큰어긋남', '마지막쪽글자']
    for m in sys.argv[2:]:
        with open(W / f'compare-{m}.csv', 'w', newline='') as f: w = csv.DictWriter(f, K); w.writeheader(); w.writerows(x for x in R if x['방법'] == m)
    import statistics as st
    for m in sys.argv[2:]:
        r = [x for x in R if x['방법'] == m]; c = [x for x in r if x['상태'] == '비교' and x['글자'] > 200]
        if not c: print(m, '비교할 것 없음'); continue
        print(m, '| 전체', len(r), '변환 안 됨', sum(x['상태'] == '변환 안 됨' for x in r), '모아찍기', sum(x['상태'] == '모아찍기 PDF' for x in r), '비교', len(c), '| 쪽수 같음', sum(x['공식쪽'] == x['변환쪽'] for x in c),
              '늘어남', sum(x['공식쪽'] < x['변환쪽'] for x in c), '줄어듦', sum(x['공식쪽'] > x['변환쪽'] for x in c), '| 글자 1% 넘게 빠짐', sum(x['빠진글자'] > .01 * x['글자'] for x in c), '| 줄 유지 중앙', st.median(x['줄유지비율'] for x in c), '% 같은 쪽 글자 중앙', st.median(x['같은쪽글자비율'] for x in c), '%')
