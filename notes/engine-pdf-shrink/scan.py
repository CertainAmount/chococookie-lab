#!/usr/bin/env python3
"""글자 문서를 스캐너로 읽은 것처럼 그림 PDF로 바꾼다(모의 스캔). 실제 스캐너로 읽은 파일이 아니다.
사용: python3 -I scan.py <PDF 폴더> <결과 폴더> <문서 수>   도구: poppler, Pillow, numpy
종이 결과 센서 잡음을 흉내 내려고 약한 회색 잡음과 0.3도 기울기를 넣고, 스캐너가 흔히 쓰는 JPEG 품질 85로 저장한다."""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
KIND = {'컬러300': (300, 'RGB'), '컬러200': (200, 'RGB'), '회색300': (300, 'L'), '흑백300': (300, '1')}
def noisy(im, seed):
    a = np.asarray(im.rotate(.3, Image.BICUBIC, fillcolor=(255, 255, 255)), dtype=np.float32); g = np.random.default_rng(seed)
    return Image.fromarray(np.clip(a * .97 + 4 + g.normal(0, 2.5, a.shape), 0, 255).astype('uint8'))
if __name__ == '__main__':
    src, out, n = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]); F = sorted(src.glob('*.pdf')); F = F[::max(1, len(F) // n)][:n]
    for i, f in enumerate(F):
        with tempfile.TemporaryDirectory() as d:
            for name, (dpi, mode) in KIND.items():
                subprocess.run(['pdftoppm', '-r', str(dpi), '-l', '2', '-png', str(f), f'{d}/{name}'], check=True)
                P = [noisy(Image.open(p).convert('RGB'), i) for p in sorted(Path(d).glob(name + '*.png'))]
                P = [p.convert('L').point(lambda v: 255 * (v > 150)).convert('1') if mode == '1' else p.convert(mode) for p in P]
                P[0].save(out / f'{name}_{f.stem}.pdf', save_all=True, append_images=P[1:], resolution=dpi, **({} if mode == '1' else {'quality': 85}))
    print(len(F), '문서')
