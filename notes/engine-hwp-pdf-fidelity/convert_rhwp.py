#!/usr/bin/env python3
"""rhwp(@rhwp/core)로 연 한글 문서를 쪽마다 글자 위치로 재고, --pdf를 붙이면 브라우저 인쇄로 PDF도 저장한다. 파일은 PC 밖으로 나가지 않는다.
글자 위치를 쓰는 까닭: 인쇄한 PDF는 눈에 보이는 글자도 추출 도구가 못 읽을 때가 있고, 문서 안 글자 수만 세면 쪽 밖으로 잘린 글자를 놓친다.
사용: convert_rhwp.py <작업폴더> <node_modules가 있는 폴더> <크롬 실행 파일> [나눔수 번호]   이미 만든 PDF는 건너뛴다. 결과: <작업폴더>/rhwp/{이름}.json(쪽별 [x, y, 글자]), {이름}.pdf, errors-{번호}.json"""
import functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
W, N, X = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
PDF = '--pdf' in sys.argv and (sys.argv.remove('--pdf') or True)
PARTS, PART = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, 0)
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.wasm': 'application/wasm', '.js': 'text/javascript'}
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == '/':
            self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(PAGE.encode()); return
        super().do_GET()
    def translate_path(self, p): return str((N if p.startswith('/node_modules/') else W) / p.lstrip('/'))
PAGE = '''<!doctype html><meta charset=utf-8><style id=s></style><body></body><script type=module>
const x=document.createElement('canvas').getContext('2d');let lf='';globalThis.measureTextWidth=(f,t)=>{if(f!==lf){x.font=f;lf=f}return x.measureText(t).width};
const m=await import('/node_modules/@rhwp/core/rhwp.js');await m.default({module_or_path:'/node_modules/@rhwp/core/rhwp_bg.wasm'});
window.show=async(u,pdf)=>{const d=new m.HwpDocument(new Uint8Array(await(await fetch(u)).arrayBuffer()));const n=d.pageCount();let h='',W=0,T=0,c='*{margin:0;padding:0}svg{display:block}';
for(let i=0;i<n;i++){let v=d.renderPageSvg(i);if(!pdf)v=v.replace(/<image[^>]*?(\\/>|>)/g,'');const g=new DOMParser().parseFromString(v,'image/svg+xml').documentElement;const b=(g.getAttribute('viewBox')||'').split(/[ ,]+/).map(Number);const w=b[2]||parseFloat(g.getAttribute('width')),t=b[3]||parseFloat(g.getAttribute('height'));
W=Math.max(W,w);T=Math.max(T,t);c+=`#p${i}{width:${w}px;height:${t-1}px;overflow:hidden;break-after:page}`;h+=`<div id=p${i}>${v}</div>`}
document.getElementById('s').textContent=c;document.body.innerHTML=h;d.free();await document.fonts.ready;const o=[];for(let i=0;i<n;i++){const e=document.getElementById('p'+i),r=e.getBoundingClientRect();o.push({w:r.width,h:r.height,t:[...e.querySelectorAll('text')].map(q=>{const b=q.getBoundingClientRect();return [Math.round(b.left-r.left),Math.round((b.top+b.bottom)/2-r.top),q.textContent]})})}return [n,W,T,o]};window.ready=1</script>'''
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(W))); threading.Thread(target=srv.serve_forever, daemon=True).start()
(W / 'rhwp').mkdir(exist_ok=True); err = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=X, headless=False, args=['--headless=new', '--no-sandbox'])
    def fresh():
        g = b.new_page(); g.goto(f'http://127.0.0.1:{srv.server_port}/'); g.wait_for_function('window.ready'); return g
    g = fresh()
    for f in sorted(x for x in W.iterdir() if x.suffix in ('.hwp', '.hwpx'))[PART::PARTS]:
        if (W / 'rhwp' / (f.stem + '.json')).exists() and (not PDF or (W / 'rhwp' / (f.stem + '.pdf')).exists()): continue
        try:
            n, w, h, o = g.evaluate('([u, p]) => show(u, p)', ['/' + f.name, PDF])
            (W / 'rhwp' / (f.stem + '.json')).write_text(json.dumps(o, ensure_ascii=False))
            if PDF: g.pdf(path=str(W / 'rhwp' / (f.stem + '.pdf')), width=f'{w}px', height=f'{h}px', print_background=True)
        except Exception as e: err[f.stem] = str(e)[:200]; g.close(); g = fresh()
    b.close()
(W / 'rhwp' / f'errors-{PART}.json').write_text(json.dumps(err, ensure_ascii=False, indent=1)); print('실패', len(err))
