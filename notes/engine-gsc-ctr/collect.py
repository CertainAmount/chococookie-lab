#!/usr/bin/env python3
"""서치콘솔 월별 자료를 받는다. 읽기만 한다. 결과는 --out 폴더에 두고 공개하지 않는다(검색어 원본이 들어 있다).
  qpd-YYYY-MM.json  검색어·글·기기별 [클릭, 노출, 평균 순위]
  page-, device-, total-YYYY-MM.json       글별, 기기별, 날짜별 전체 [클릭, 노출, 평균 순위]
  ai-page-, ai-device-YYYY-MM.json         AI 답변(AI 개요·AI 모드)만 [클릭, 노출]. 2026-05-18부터 있다
주의: 차원에 검색어가 들어가거나 글과 기기를 함께 쓰면(기기를 조건으로 걸어도) 개인정보 보호로 가려진 검색어가 빠져
      합계가 전체의 3분의 1쯤으로 준다. 전체와 AI 답변은 글만, 또는 기기만 차원으로 받아 견준다.
사용: .venv-gsc/bin/python collect.py --out <폴더> --from 2025-09 --to 2026-11"""
import argparse, calendar, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import fetch_site_metrics as F
from google.oauth2 import service_account
from googleapiclient.discovery import build

def service(cred):
    return build('searchconsole', 'v1', credentials=service_account.Credentials.from_service_account_file(cred, scopes=['https://www.googleapis.com/auth/webmasters.readonly']), cache_discovery=False)

def rows(cred, site, a, b, dims, scope=None):
    s, out, st = service(cred), [], 0
    while True:
        body = dict(startDate=a, endDate=b, dimensions=dims, type='web', rowLimit=25000, startRow=st, dataState='final')
        if scope: body['scope'] = scope
        r = s.searchanalytics().query(siteUrl=site, body=body).execute().get('rows', [])
        out += [x['keys'] + [x['clicks'], x['impressions']] + ([round(x['position'], 2)] if 'position' in x else []) for x in r]
        if len(r) < 25000: return out
        st += 25000

def main():
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--from', dest='a', required=True); p.add_argument('--to', dest='b', required=True); q = p.parse_args()
    _, site, cred = F.load_env()
    o = Path(q.out); o.mkdir(parents=True, exist_ok=True); y, m = map(int, q.a.split('-')); jobs = []
    while f'{y}-{m:02}' <= q.b:
        k, a, b = f'{y}-{m:02}', f'{y}-{m:02}-01', f'{y}-{m:02}-{calendar.monthrange(y, m)[1]}'
        jobs += [(f'qpd-{k}', a, b, ['query', 'page', 'device'], None), (f'page-{k}', a, b, ['page'], None), (f'device-{k}', a, b, ['device'], None), (f'total-{k}', a, b, ['date'], None)]
        if k >= '2026-05': jobs += [(f'ai-page-{k}', max(a, '2026-05-18'), b, ['page'], 'generativeAi'), (f'ai-device-{k}', max(a, '2026-05-18'), b, ['device'], 'generativeAi')]
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    def run(j):
        f = o / (j[0] + '.json')
        if not f.exists(): f.write_text(json.dumps(rows(cred, site, *j[1:]), ensure_ascii=False))
        d = json.loads(f.read_text()); return j[0], len(d), sum(x[len(j[3])] for x in d), sum(x[len(j[3]) + 1] for x in d)
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(run, jobs): print(*r)
if __name__ == '__main__': main()
