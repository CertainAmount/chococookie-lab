"""고친 글과 안 고친 글의 클릭을 견준다. 사용: python3 fixed.py <collect.py 자료 폴더> <결과 폴더> --fixed fixed.tsv [--pre 2026-06 --slip 2026-08 --post 2026-11]
fixed.tsv 한 줄: 글번호<TAB>고친 날짜(YYYY-MM-DD)<TAB>종류. 고친 달은 앞뒤 달 사이에 있어야 한다. 기간 밖에 고친 글은 두 묶음 모두에서 뺀다."""
import argparse, csv, json, math, os, random, re, statistics as st
from collections import defaultdict
ap = argparse.ArgumentParser(); ap.add_argument('data'); ap.add_argument('out'); ap.add_argument('--fixed', required=True)
ap.add_argument('--pre', default='2026-06'); ap.add_argument('--slip', default='2026-08'); ap.add_argument('--post', default='2026-11'); a = ap.parse_args()
J = lambda n: json.load(open(os.path.join(a.data, n + '.json')))
def pid(u): m = re.search(r'/(?:m/)?(\d+)(?:[?#].*)?$', u); return m[1] if m else None
def group(rows, key, o):
    d = defaultdict(lambda: [0, 0, 0.0])
    for x in rows:
        k = key(x)
        if k: v = d[k]; v[0] += x[o]; v[1] += x[o + 1]; v[2] += x[o + 2] * x[o + 1]
    return {k: (c, i, r / i if i else 0) for k, (c, i, r) in d.items()}
y = int(a.pre[:4]); months = [f'{y}-{m:02}' for m in range(int(a.pre[5:]), int(a.post[5:]) + 1)]
P = {m: group(J('page-' + m), lambda x: pid(x[0]), 1) for m in months}; Q = {m: group(J('qpd-' + m), lambda x: (pid(x[1]), x[0]) if pid(x[1]) else None, 3) for m in months}
z = (0, 0, 0.0); F = lambda m, p: P[m].get(p, z); fx = defaultdict(list)
for l in open(a.fixed): p, d, k = (l.rstrip('\n').split('\t') + [''])[:3]; fx[p].append((d, k))
A = {p for p, v in fx.items() if all(a.slip < d[:7] < a.post for d, _ in v)}; pre, sl, po = a.pre, a.slip, a.post
def save(n, h, rows):
    os.makedirs(a.out, exist_ok=True); csv.writer(open(os.path.join(a.out, n), 'w')).writerows([h] + rows); print('##', n)
    for r in rows: print('  ', *r)
lg = lambda v: math.log(v + 1)
rows = []; mid = [m for m in months if m > sl]
for d in (3, 5):
    for w, inn in (('고친 글', lambda p: p in A), ('안 고친 글', lambda p: p not in fx)):
        T = [p for p in P[pre] if inn(p) and F(pre, p)[0] >= 8 and all(p in P[m] for m in (sl, po)) and F(sl, p)[2] - F(pre, p)[2] >= d]
        mq = [];
        for p in T:
            k = max((k for k in Q[pre] if k[0] == p), key=lambda k: Q[pre][k][0], default=None)
            if k and Q[pre][k][0] >= 3 and k in Q[sl]: mq.append(Q[sl][k][2] - Q[pre][k][2])
        rows.append([f'{d}칸 넘게', w, len(T), *[sum(p in P[m] and F(m, p)[2] <= F(pre, p)[2] + 1.5 for p in T) for m in mid], *[sum(F(m, p)[0] for p in T) for m in (pre, sl, po)], len(mq), sum(x < 1 for x in mq)])
save('rank-return.csv', ['글 평균 순위가 밀린 폭', '묶음', '글', *[f'{m}까지 돌아옴' for m in mid], *[f'클릭 {m}' for m in (pre, sl, po)], '주된 검색어를 아는 글', '그중 주된 검색어는 한 칸도 안 밀린 글'], rows)

# 전체 효과와, 효과가 없을 때의 값(안 고친 글을 고친 글인 척 넣어 같은 셈을 되풀이한다)
key = lambda p: (lg(F(sl, p)[0]), 2 * (lg(F(sl, p)[0]) - lg(F(pre, p)[0])), .5 * lg(F(sl, p)[1]))
T = [p for p in P[pre] if p in A and p in P[sl]]; O = [p for p in P[pre] if p not in fx and p in P[sl]]; K = {q: key(q) for q in O}
def near(p, k): x = key(p); return sorted((q for q in O if q != p), key=lambda q: sum((u - v) ** 2 for u, v in zip(K[q], x)))[:k]
N = {p: near(p, 6) for p in T}; avg = lambda L: sum(F(po, q)[0] for q in L) / len(L)
def res(L, nb): d = [F(po, p)[0] - avg(nb[p]) for p in L]; return sum(d) / len(d), sum(x > 0 for x in d)
random.seed(2); null = []; U = {q for v in N.values() for q in v}; NU = {q: near(q, 5) for q in U}
for _ in range(3000): null.append(res([random.choice(N[p][:5]) for p in T], NU))
NN = {p: N[p][:5] for p in T}
def line(nm, L):
    if len(L) < 8: return
    d = [F(po, p)[0] - avg(NN[p]) for p in L]; b = sorted(sum(random.choices(d, k=len(d))) / len(d) for _ in range(4000)); top = sorted(d)[-3:]
    return [nm, len(L), sum(F(pre, p)[0] for p in L), sum(F(sl, p)[0] for p in L), sum(F(po, p)[0] for p in L), round(sum(sum(F(sl, q)[0] for q in NN[p]) / 5 for p in L)), round(sum(avg(NN[p]) for p in L)), sum(x > 0 for x in d), round(sum(d) / len(d), 1), round(b[100], 1), round(b[3899], 1), round((sum(d) - sum(top)) / (len(d) - 3), 1)]
mo = lambda p: max(d for d, _ in fx[p])[:7]
rows = [line('전체', T)] + [line(f'{m}에 고침', [p for p in T if mo(p) == m]) for m in mid] + [line(n, [p for p in T if f(p)]) for n, f in ((f'{sl} 클릭 10회 이상', lambda p: F(sl, p)[0] >= 10), (f'{sl} 클릭 10회 미만, 노출 100회 이상', lambda p: F(sl, p)[0] < 10 and F(sl, p)[1] >= 100), (f'{sl} 클릭 10회 미만, 노출 100회 미만', lambda p: F(sl, p)[0] < 10 and F(sl, p)[1] < 100), ('전면 재작성', lambda p: any('재작성' in k for _, k in fx[p])), ('부분 갱신', lambda p: not any('재작성' in k for _, k in fx[p])))]
e = sorted(x[0] for x in null); w = sorted(x[1] for x in null); obs = res(T, NN)
rows.append(['효과가 없을 때(3,000번)', len(T), '', '', '', '', '', f'{w[75]}~{w[2924]}', round(sum(e) / len(e), 1), round(e[75], 1), round(e[2924], 1), f'관찰값 이상 {sum(x >= obs[0] for x in e) / 30:.1f}%'])
save('fix-effect.csv', ['묶음', '글', pre, sl, po, f'비슷한 글 {sl}', f'비슷한 글 {po}', '비슷한 글보다 나은 글', '한 편당 차이', '95% 아래', '95% 위', '가장 큰 셋을 뺀 차이'], [r for r in rows if r])
mx = max(int(p) for p in P[pre]); first = {}
for m in months:
    for p in P[m]: first.setdefault(p, m)
save('new-posts.csv', ['처음 노출된 달', '새 글', f'{po} 클릭', '평균', '중앙값', '10회 이상'], [[m, len(L), sum(L), round(sum(L) / len(L), 1), st.median(L), sum(x >= 10 for x in L)] for m in months[1:] for L in [[F(po, p)[0] for p in first if first[p] == m and int(p) > mx]] if L])
Z = [p for p in P[pre] if p not in fx and F(pre, p)[0] >= 8 and p in P[sl] and p in P[po] and F(sl, p)[2] - F(pre, p)[2] >= 5]; ok = lambda p, m: p in P[m] and F(m, p)[2] <= F(pre, p)[2] + 1.5
late = [p for p in Z if not ok(p, mid[0])]; save('wait.csv', ['항목', '글'], [[f'{mid[0]}까지 안 돌아온 글', len(late)], *[[f'그중 {m}에 돌아옴', sum(ok(p, m) for p in late)] for m in mid[1:]]])
# 클릭이 많던 글과 적던 글 둘로만 나눈 표, 많이 잃은 글의 AI 답변 몫, 두 달 모두 1~3위였던 검색어를 고정하고 달마다 다시 센 값
g2 = [line(n, [p for p in T if f(p)]) for n, f in ((f'{sl} 클릭 10회 이상', lambda p: F(sl, p)[0] >= 10), (f'{sl} 클릭 10회 미만', lambda p: F(sl, p)[0] < 10))]
save('fix-two.csv', ['묶음', '글', pre, sl, po, f'비슷한 글 {sl}', f'비슷한 글 {po}', '비슷한 글보다 나은 글', '한 편당 차이', '95% 아래', '95% 위', '가장 큰 셋을 뺀 차이'], g2)
ai = {}
for m in (pre, po):
    ai[m] = defaultdict(int)
    for x in J('ai-page-' + m): ai[m][pid(x[0])] += x[2]
lost = [p for p in P[pre] if F(pre, p)[0] - F(po, p)[0] >= 20]; held = []; kinds = defaultdict(int)
for p in lost:
    k = max((k for k in Q[pre] if k[0] == p), key=lambda k: Q[pre][k][0], default=None)
    if not k or Q[pre][k][0] < 3: kinds['알 수 없음'] += 1; continue
    if k not in Q[po]: kinds['뒤 달 자료에 없음'] += 1; continue
    d = Q[po][k][2] - Q[pre][k][2]; kinds['나아졌거나 0.5 안' if d <= .5 else '0.5~1' if d <= 1 else '1~2' if d < 2 else '2 이상'] += 1
    if d <= .5: held.append(p)
save('lost-main-query.csv', ['20회 이상 잃은 글의 주된 검색어 순위 변화', '글'], [[k, v] for k, v in sorted(kinds.items(), key=lambda z: -z[1])])
other = [p for p in P[pre] if p in P[po] and F(pre, p)[1] >= 200 and p not in lost]
save('ai-by-group.csv', ['묶음', '글', f'{pre} AI 답변 노출 몫 %', f'{po} AI 답변 노출 몫 %', f'{pre} 클릭', f'{po} 클릭'], [[n, len(L), *[f"{100 * sum(ai[m][p] for p in L) / sum(F(m, p)[1] for p in L):.0f}" for m in (pre, po)], *[sum(F(m, p)[0] for p in L) for m in (pre, po)]] for n, L in (('20회 이상 잃었는데 주된 검색어 순위는 그대로인 글', held), (f'그만큼 잃지 않은 글({pre} 노출 200회 이상)', other))])
D = {m: {} for m in months}
for m in months:
    d = defaultdict(lambda: [0, 0, 0.0])
    for q, u, dv, c, i, r in J('qpd-' + m):
        p = pid(u)
        if p: v = d[(q, p, dv)]; v[0] += c; v[1] += i; v[2] += r * i
    D[m] = {k: (c, i, r / i) for k, (c, i, r) in d.items()}
fix = [k for k, v in D[pre].items() if v[2] <= 3.5 and k in D[po] and D[po][k][2] <= 3.5]; b = sum(D[pre][k][0] for k in fix)
save('same-queries-by-month.csv', ['달', '검색어·글·기기', '클릭', f'{pre}을 100으로'], [[m, len(fix), c, f'{100 * c / b:.0f}'] for m in months for c in [sum(D[m].get(k, (0,))[0] for k in fix)]])
