#!/usr/bin/env python3
"""collect.py가 받은 월별 자료로 「순위는 그대로인데 클릭이 얼마나 줄었나」를 센다. 합계만 저장하고 검색어와 글 주소는 저장하지 않는다.
사용: python compare.py <자료 폴더> <결과 폴더> [--base 2026-06] [--last 2026-11] [--types 글주소<TAB>유형.tsv]
결과: device.csv 기기별 전체와 AI 답변 / pairs.csv 두 달 모두 1~3위인 짝 / where-lost.csv 기준 달 1~3위 검색어의 행방 / ai-share.csv 글의 AI 노출 비중별 / types.csv 유형별"""
import argparse, csv, json, random, re
from collections import defaultdict
from pathlib import Path
p = argparse.ArgumentParser(); p.add_argument('data'); p.add_argument('out'); p.add_argument('--base', default='2026-06'); p.add_argument('--last', default='2026-11'); p.add_argument('--types'); a = p.parse_args()
G, O = Path(a.data), Path(a.out); O.mkdir(parents=True, exist_ok=True); pct = lambda c, i: 100 * c / i if i else 0
J = lambda n: json.loads((G / f'{n}.json').read_text()); url = lambda u: re.sub(r'[?#].*$', '', u).replace('/m/', '/')  # 모바일 주소와 꼬리표를 한 글로 합친다
months = sorted(f.stem[4:] for f in G.glob('qpd-*.json')); ai_months = [m for m in months if (G / f'ai-page-{m}.json').exists()]
def merge(rows, n):
    o = defaultdict(lambda: [0, 0, 0.0])
    for x in rows:
        k = tuple(url(v) if v.startswith('http') else v for v in x[:n]); v = o[k]; v[0] += x[n]; v[1] += x[n + 1]; v[2] += (x[n + 2] if len(x) > n + 2 else 0) * x[n + 1]
    return {k: (c, i, r / i if i else 0) for k, (c, i, r) in o.items()}
Q = {m: merge(J('qpd-' + m), 3) for m in months}; P = {m: merge(J('page-' + m), 1) for m in months}; A = {m: merge(J('ai-page-' + m), 1) for m in ai_months}
for m in ai_months: assert all(k in P[m] and v[1] <= P[m][k][1] for k, v in A[m].items()), f'{m}: AI 노출이 전체보다 큰 글이 있다. 차원을 잘못 받았다'
def pairs(x, y, lo=0, hi=3.5): return [(k, Q[x][k], Q[y][k]) for k in Q[x] if k in Q[y] and lo < Q[x][k][2] <= hi and lo < Q[y][k][2] <= hi]
def tot(v): return [sum(x[j][i] for x in v) for j, i in ((1, 0), (1, 1), (2, 0), (2, 1))]
def rng(v, unit, n=400):
    """unit(글 또는 검색어) 단위로 다시 뽑은 남은 클릭·남은 클릭률의 95% 범위"""
    random.seed(1); g = defaultdict(list); [g[x[0][unit]].append(x) for x in v]; ks = list(g); r = []
    for _ in range(n):
        c0, i0, c1, i1 = tot([y for k in random.choices(ks, k=len(ks)) for y in g[k]]); r.append((pct(c1, c0), 100 * pct(c1, i1) / pct(c0, i0) if c0 else 0))
    f = lambda j: (lambda s: f'{s[int(.025 * n)]:.0f}~{s[int(.975 * n)]:.0f}')(sorted(x[j] for x in r)); return f(0), f(1)
H = ['짝', '앞 클릭', '앞 노출', '앞 클릭률', '뒤 클릭', '뒤 노출', '뒤 클릭률', '남은 클릭 %', '95% 범위', '남은 클릭률 %', '95% 범위']
def row(v, unit=1):
    if not v: return [0] + [''] * 10
    c0, i0, c1, i1 = tot(v); q, w = rng(v, unit); return [len(v), c0, i0, f'{pct(c0, i0):.1f}', c1, i1, f'{pct(c1, i1):.1f}', f'{pct(c1, c0):.0f}', q, f'{100 * pct(c1, i1) / pct(c0, i0):.0f}' if c0 else '', w]
def save(n, head, rows):
    with open(O / n, 'w', newline='') as f: csv.writer(f).writerows([head] + rows)
    print('##', n); [print(' ', *r) for r in rows]
R = []
for m in months:
    V, W = {x[0]: x[1:] for x in J('device-' + m)}, {x[0]: x[1:] for x in J('ai-device-' + m)} if m in ai_months else {}
    for d, n in (('DESKTOP', 'PC'), ('MOBILE', '모바일')):
        c, i = V[d][:2]; r = [m, n, c, i, f'{pct(c, i):.1f}']
        if W: x, y = W.get(d, [0, 0])[:2]; r += [x, y, f'{pct(y, i):.0f}', f'{pct(x, y):.1f}', f'{pct(c - x, i - y):.1f}']
        R.append(r + [''] * (10 - len(r)))
save('device.csv', ['달', '기기', '클릭', '노출', '클릭률', 'AI 클릭', 'AI 노출', 'AI 노출 비중', 'AI 클릭률', 'AI 뺀 클릭률'], R)
i = months.index(a.base); yb = f'{int(a.last[:4]) - 1}{a.last[4:]}'; D = {'DESKTOP': 'PC', 'MOBILE': '모바일'}; R = [[a.base, m, '전체'] + row(pairs(a.base, m)) for m in months[i + 1:]]
R += [[a.base, a.last, D[d]] + row([x for x in pairs(a.base, a.last) if x[0][2] == d]) for d in D] + [[a.base, a.last, n] + row(pairs(a.base, a.last, lo, hi)) for n, lo, hi in (('1위', 0, 1.5), ('2위', 1.5, 2.5), ('3위', 2.5, 3.5), ('4~10위', 3.5, 10.5))]
if yb in Q: R.append([yb, a.last, '전체'] + row(pairs(yb, a.last)))
save('pairs.csv', ['앞 달', '뒤 달', '범위'] + H, R)
g = defaultdict(lambda: [0, 0, 0])
for k, v in Q[a.base].items():
    if v[2] <= 3.5 and v[0]:
        w = Q[a.last].get(k); s = g['1~3위 유지' if w and w[2] <= 3.5 else '4위 아래로 밀림' if w else '뒤 달 자료에 없음']; s[0] += 1; s[1] += v[0]; s[2] += w[0] if w else 0
T = sum(v[1] - v[2] for v in g.values()); save('where-lost.csv', ['행방', '검색어·글·기기', f'{a.base} 클릭', f'{a.last} 클릭', '잃은 클릭', '잃은 클릭 중 몫 %'], [[k, *v, v[1] - v[2], f'{pct(v[1] - v[2], T):.0f}'] for k, v in g.items()])
g = defaultdict(list); B = a.last
for x in pairs(a.base, B): s = pct(A[B].get((x[0][1],), (0, 0))[1], P[B][(x[0][1],)][1]); g['0~10%' if s < 10 else '10~25%' if s < 25 else '25~50%' if s < 50 else '50% 이상'].append(x)
save('ai-share.csv', ['글의 AI 노출 비중', '글'] + H, [[n, len({x[0][1] for x in g[n]})] + row(g[n]) for n in ('0~10%', '10~25%', '25~50%', '50% 이상')])
if a.types:
    Y = {url(l.split('\t')[0]): l.split('\t')[1].strip() for l in open(a.types)}; R = []
    for t in dict.fromkeys(Y.values()):
        for m in months[i + 1:]: v = [x for x in pairs(a.base, m) if Y.get(x[0][1]) == t]; R.append([t, m, len({x[0][1] for x in v})] + row(v))
    save('types.csv', ['유형', '뒤 달', '글'] + H, R)
new = [k for k in P[a.last] if k not in P[a.base]]; t = sum(v[0] for v in P[a.last].values()); lost = sorted((v[0] - P[a.last].get(k, (0,))[0] for k, v in P[a.base].items()), reverse=True); L = sum(x for x in lost if x > 0)
save('site.csv', ['항목', '값'], [[f'{a.base} 글 합계 클릭', sum(v[0] for v in P[a.base].values())], [f'{a.last} 글 합계 클릭', t], [f'{a.base}에 없던 글의 {a.last} 클릭', sum(P[a.last][k][0] for k in new)], ['클릭을 잃은 글', sum(x > 0 for x in lost)], ['가장 많이 잃은 10편의 몫 %', f'{pct(sum(lost[:10]), L):.0f}'], ['가장 많이 잃은 20편의 몫 %', f'{pct(sum(lost[:20]), L):.0f}'], ['클릭이 가장 많은 글 하나의 몫 %', f'{pct(max(v[0] for v in P[a.last].values()), t):.0f}']])
