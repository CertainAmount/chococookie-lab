#!/usr/bin/env python3
"""정책브리핑 보도자료에서 한글 파일 1개와 PDF 1개가 함께 올라온 문서만 모은다.
사용: python3 -I collect.py <작업폴더> [목록쪽,목록쪽,...]   결과: <작업폴더>/{newsId}.hwpx|hwp|pdf, index.csv"""
import csv, html, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
B = 'https://www.korea.kr'
def get(u):
    for _ in range(2):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read()
        except Exception: time.sleep(1)
    return b''
def kind(d):
    if d[:4] == b'%PDF': return 'pdf'
    if d[:2] == b'PK' and b'Contents/' in d: return 'hwpx'
    if d[:4] == b'\xd0\xcf\x11\xe0': return 'hwp'
def one(out, i):
    v = get(f'{B}/briefing/pressReleaseView.do?newsId={i}').decode('utf-8', 'replace'); got = {}
    for l in list(dict.fromkeys(html.unescape(x) for x in re.findall(r'href="([^"]*download\.do[^"]*)"', v)))[:4]:
        d = get(urllib.parse.urljoin(B, l)); k = kind(d)
        if k: got.setdefault(k, []).append(d)
    src = [k for k in ('hwpx', 'hwp') if len(got.get(k, [])) == 1]
    if len(got.get('pdf', [])) != 1 or len(src) != 1: return None
    for k in ('pdf', src[0]): (out / f'{i}.{k}').write_bytes(got[k][0])
    t = re.search(r'<title>([^<]*)', v)
    return i, src[0], html.unescape(t.group(1)).split(' - 보도자료')[0].strip().strip('"') if t else ''
if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    pages = sys.argv[2].split(',') if len(sys.argv) > 2 else [1, 4, 8, 12, 16, 20, 24, 28, 32, 36]
    with ThreadPoolExecutor(3) as ex:
        ids = []
        for b in ex.map(lambda n: get(f'{B}/briefing/pressReleaseList.do?pageIndex={n}').decode('utf-8', 'replace'), pages):
            ids += [x for x in dict.fromkeys(re.findall(r'pressReleaseView\.do\?newsId=(\d+)', b)) if x not in ids][:12]
        rows = [r for r in ex.map(lambda i: one(out, i), ids) if r]
    with open(out / 'index.csv', 'w', newline='') as f: csv.writer(f).writerows([('newsId', '형식', '제목'), *rows])
    print('확인', len(ids), '짝', len(rows))
