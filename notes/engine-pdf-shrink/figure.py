#!/usr/bin/env python3
"""첫 압축에서 10%도 안 준 파일을 쪽당 용량(가로, 로그)과 100dpi 뒤 남은 크기(세로)로 찍는다.
사용: python3 -I figure.py <measurements.csv> <결과.svg>"""
import csv, math, sys
R = [r for r in csv.DictReader(open(sys.argv[1])) if r['묶음'] == '보도자료 1.5MB 이상' or (r['묶음'].startswith('인터넷') and r['그림해상도'])]
P = [(int(r['원본']) / float(r['쪽']) / 1024, 100 * int(r['100dpi까지 무조건 낮춤']) / int(r['원본'])) for r in R if int(r['ebook']) > .9 * int(r['원본'])]
X = lambda k: 120 + 640 * (math.log10(k) - math.log10(20)) / (math.log10(9000) - math.log10(20)); Y = lambda v: 680 - 420 * v / 160
hi = [p for p in P if p[0] >= 200]; lo = [p for p in P if p[0] < 200]; n = lambda s: sum(v <= 90 for _, v in s)
F = 'font-family="\'Noto Sans CJK KR\',\'Noto Sans KR\',sans-serif"'
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 830" width="800" height="830" role="img" aria-labelledby="t d" {F}>',
     '<title id="t">한 쪽에 200KB가 넘던 파일은 100dpi에서 대부분 줄었다</title>',
     f'<desc id="d">첫 압축에서 그대로였던 {len(P)}개를 100dpi로 다시 압축한 결과. 한 쪽 200KB 이상은 {len(hi)}개 중 {n(hi)}개, 미만은 {len(lo)}개 중 {n(lo)}개가 10% 이상 줄었다.</desc>',
     '<rect width="800" height="830" fill="#F7F8FA"/>',
     '<text x="32" y="66" font-size="36" font-weight="700" fill="#1F2933">한 쪽에 200KB가 넘던 파일은</text>', '<text x="32" y="114" font-size="36" font-weight="700" fill="#1F2933">100dpi에서 대부분 줄었다</text>',
     '<text x="32" y="158" font-size="25" fill="#1F2933">점 하나가 파일 하나, 원본 크기를 100으로 놓은 값</text>']
c = X(200)
o += [f'<rect x="{c:.1f}" y="196" width="{760 - c:.1f}" height="484" fill="#E3ECF5"/>']
for v in (0, 50, 100, 150):
    o += [f'<line x1="120" y1="{Y(v):.1f}" x2="760" y2="{Y(v):.1f}" stroke="{"#5B6773" if v == 100 else "#D5DAE0"}" stroke-width="{3 if v == 100 else 2}"/>', f'<text x="106" y="{Y(v) + 9:.1f}" font-size="25" fill="#1F2933" text-anchor="end">{v}</text>']
o += [f'<line x1="{c:.1f}" y1="196" x2="{c:.1f}" y2="680" stroke="#1F2933" stroke-width="3" stroke-dasharray="8 7"/>',
      f'<text x="{(120 + c) / 2:.1f}" y="230" font-size="26" font-weight="700" fill="#1F2933" text-anchor="middle">{len(lo)}개 중 {n(lo)}개</text>', f'<text x="{(c + 760) / 2:.1f}" y="230" font-size="26" font-weight="700" fill="#1F2933" text-anchor="middle">{len(hi)}개 중 {n(hi)}개가 줄었다</text>']
for k, v in sorted(P):
    o.append(f'<circle cx="{X(k):.1f}" cy="{Y(v):.1f}" r="10" fill="{"#1F6FB2" if v <= 90 else "#C0392B"}" fill-opacity="0.8" stroke="#FFFFFF" stroke-width="2"/>')
for k, s in ((50, '50KB'), (200, '200KB'), (1000, '1MB'), (5000, '5MB')):
    o.append(f'<text x="{X(k):.1f}" y="716" font-size="25" fill="#1F2933" text-anchor="middle">{s}</text>')
o += ['<text x="440" y="756" font-size="25" fill="#1F2933" text-anchor="middle">원본의 한 쪽 평균 용량</text>',
      '<circle cx="190" cy="796" r="10" fill="#1F6FB2"/><text x="210" y="805" font-size="25" fill="#1F2933">10% 이상 줄었다</text>', '<circle cx="450" cy="796" r="10" fill="#C0392B"/><text x="470" y="805" font-size="25" fill="#1F2933">그대로거나 커졌다</text>', '</svg>']
open(sys.argv[2], 'w').write('\n'.join(o)); print(len(P), len(hi), n(hi), len(lo), n(lo), max(v for _, v in P), min(k for k, _ in P), max(k for k, _ in P))
