#!/usr/bin/env python3
"""rhwp 크롬 확장에서 「파일 → PDF로 저장… → 인쇄 창 열기」까지 눌러, 인쇄 창에 넘어간 문서를 PDF로 저장하고 공식 PDF와 쪽수·용지를 견준다.
사용: python save_by_extension.py <작업폴더> <확장 폴더> <크롬> <결과.csv> 파일...   결과 PDF: <작업폴더>/ext/{이름}.pdf
크롬은 최신이어야 한다. 크로미움 129는 확장이 쓰는 쪽별 용지 규칙을 못 따라 레터 용지로 쪽을 늘린다."""
import base64, csv, functools, http.server, os, re, subprocess, sys, tempfile, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright
W, EXT, CH, OUT = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]; F = sys.argv[5:]; (W / 'ext').mkdir(exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
h = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=str(W))); threading.Thread(target=h.serve_forever, daemon=True).start()
def info(p):
    t = subprocess.run(['pdfinfo', str(p)], capture_output=True, text=True).stdout
    g = re.search(r'Page size: +([\d.]+) x ([\d.]+)', t); return int(re.search(r'Pages: +(\d+)', t).group(1)), f'{float(g[1]):.0f}x{float(g[2]):.0f}'
new = not os.path.exists(OUT)
with sync_playwright() as p, tempfile.TemporaryDirectory() as prof, open(OUT, 'a', newline='') as o:
    w = csv.writer(o)
    if new: w.writerow(['파일', '확장쪽', '저장쪽', '저장용지', '공식쪽', '공식용지', '밖으로보낸요청'])
    c = p.chromium.launch_persistent_context(prof, executable_path=CH, headless=False, ignore_default_args=['--disable-extensions'], viewport={'width': 1200, 'height': 900},
        args=['--headless=new', '--no-sandbox', f'--load-extension={EXT}', f'--disable-extensions-except={EXT}'])
    c.set_default_timeout(9000); c.add_init_script("window.print=function(){(window.parent||window).__html=document.documentElement.innerHTML}")
    s = c.service_workers[0] if c.service_workers else c.wait_for_event('serviceworker', timeout=15000); base = 'chrome-extension://' + s.url.split('/')[2]
    sent = []; c.on('request', lambda r: sent.append(r.url) if r.method != 'GET' else None)
    for f in F:
        assert (W / f).is_file(), f'파일 없음: {f}'   # 없는 파일도 빈 1쪽 문서로 열려 통과한 것처럼 보인다
        n = Path(f).stem; sent.clear(); g = c.new_page()
        try:
            g.goto(f'{base}/viewer.html?url=http://127.0.0.1:{h.server_port}/{f}'); t = ''
            for _ in range(40):
                time.sleep(.25); b = g.get_by_text('대체 글꼴로 보기', exact=True)
                if b.count() and b.first.is_visible(): b.first.click()
                t = g.inner_text('body')
                if '페이지 (' in t and not (b.count() and b.first.is_visible()): break
            seen = re.search(r'\d+ */ *(\d+) *쪽', t).group(1)
            g.locator('#menu-bar, .menu-bar').first.get_by_text('파일', exact=True).first.click(); g.locator('[data-cmd="file:print-to-pdf"]').first.click()
            g.get_by_role('button', name='인쇄 창 열기').click(); g.wait_for_function('()=>window.__html', timeout=20000); H = g.evaluate('()=>window.__html'); g.close()
            q = c.new_page(); q.goto(base + '/print.html'); q.evaluate('h=>{document.documentElement.innerHTML=h}', H); q.evaluate('()=>document.fonts.ready.then(()=>1)'); q.wait_for_timeout(300)
            r = c.new_cdp_session(q).send('Page.printToPDF', {'preferCSSPageSize': True, 'printBackground': False}); q.close()
            O = W / 'ext' / f'{n}.pdf'; O.write_bytes(base64.b64decode(r['data'])); a, b = info(O), info(W / f'{n}.pdf'); w.writerow([f, seen, *a, *b, len(sent)])
        except Exception as e: w.writerow([f, '실패', type(e).__name__, str(e)[:120].replace('\n', ' ')]); g.close()
        o.flush()
    c.close()
