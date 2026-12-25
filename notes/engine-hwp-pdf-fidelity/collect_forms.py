#!/usr/bin/env python3
"""국가법령정보센터 별표·서식을 다운로드가 많은 순서로 받아 한글 파일과 PDF 짝을 모은다.
사용: python3 -I collect_forms.py <작업폴더> [건수]   결과: <작업폴더>/{한글 flSeq}.hwp|hwpx|pdf, index.csv"""
import csv, html, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
B = 'https://www.law.go.kr/LSW/'
def get(u):
    for _ in range(2):
        try: return urllib.request.urlopen(urllib.request.Request(B + u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=25).read()
        except Exception: time.sleep(1)
    return b''
def rows(pg):
    t = get(f'lsBylSc.do?menuId=9&subMenuId=53&tabMenuId=265&tabMenuIdx=1&section=bylNm&outmax=50&pg={pg}&selSort=10desc').decode('utf-8', 'replace'); out = []
    for r in re.findall(r'<tr class="dt">(.*?)</tr>', t, re.S):
        c = lambda x: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()
        h, p = re.search(r'btnHwp"[^>]*flSeq=(\d+)', r), re.search(r'btnPdf"[^>]*flSeq=(\d+)', r)
        td = re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)
        if h and p: out.append((h.group(1), p.group(1), c(td[1]).split(' [시행')[0], c(td[2]), re.sub(r'\D', '', c(td[-1]))))
    return out
def one(W, r):
    a, b = get('flDownload.do?flSeq=' + r[0]), get('flDownload.do?flSeq=' + r[1])
    k = 'hwpx' if a[:2] == b'PK' else 'hwp' if a[:4] == b'\xd0\xcf\x11\xe0' else None
    if not k or b[:4] != b'%PDF': return None
    (W / f'{r[0]}.{k}').write_bytes(a); (W / f'{r[0]}.pdf').write_bytes(b); return (r[0], k, *r[2:])
if __name__ == '__main__':
    W = Path(sys.argv[1]); W.mkdir(parents=True, exist_ok=True); n = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    L = []
    for pg in range(1, n // 50 + 2): L += rows(pg)
    L = [r for r in dict.fromkeys(L)][:n]
    with ThreadPoolExecutor(3) as ex: R = [r for r in ex.map(lambda r: one(W, r), L) if r]
    with open(W / 'index.csv', 'w', newline='') as f: csv.writer(f).writerows([('flSeq', '형식', '법령', '서식', '조회수'), *R])
    print('목록', len(L), '짝', len(R), {k: sum(r[1] == k for r in R) for k in ('hwp', 'hwpx')}); [print(' ', r[2][:22], r[3][:50], r[4]) for r in R[:12]]
