#!/usr/bin/env python3
"""서식의 빈칸을 글자로 채운 뒤 쪽수가 유지되는지 잰다(rhwp로 채우고 rhwp로 센다. 공식 PDF는 빈 양식이라 쪽수만 견준다).
사용: python fill_rhwp.py <작업폴더> <node_modules가 있는 폴더> <크롬> <결과.csv> <채울 글자,...> 파일..."""
import csv, functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
W, N, X, OUT, FILL = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3], sys.argv[4], sys.argv[5].split(',')
PAGE = '''<!doctype html><meta charset=utf-8><script type=module>
const x=document.createElement('canvas').getContext('2d');let lf='';globalThis.measureTextWidth=(f,t)=>{if(f!==lf){x.font=f;lf=f}return x.measureText(t).width};
const m=await import('/node_modules/@rhwp/core/rhwp.js');await m.default({module_or_path:'/node_modules/@rhwp/core/rhwp_bg.wasm'});
// 사람이 쓰지 않는 칸은 채우지 않는다: 높이 3mm·폭 5mm 미만, 표를 가로지르는 6mm 미만 구분 줄, 위아래 테두리가 없는 칸(절차도의 여백), 접수처가 쓰는 회색 칸
const U=283.46,own=(d,cols,...a)=>{const q=JSON.parse(d.getCellProperties(...a)),i=JSON.parse(d.getCellInfo(...a));return q.height>=3*U&&q.width>=5*U&&!(i.colSpan>=cols&&q.height<6*U)&&q.borderTop.type!==0&&q.borderBottom.type!==0&&(q.fillType==='none'||/^#fff(fff)?$/i.test(q.fillColor))};
window.fill=async(u,text)=>{const d=new m.HwpDocument(new Uint8Array(await(await fetch(u)).arrayBuffer()));const a=d.pageCount();let n=0,e=0,sk=0;
for(let c=0;c<d.getSectionCount();c++)for(let p=0;p<d.getParagraphCount(c);p++)for(let k=0;k<12;k++){let t;try{t=JSON.parse(d.getTableDimensions(c,p,k))}catch(_){continue}
const q=t.cellCount??t.cells??0;for(let i=0;i<q;i++){try{if(text&&d.getCellParagraphCount(c,p,k,i)===1&&d.getCellParagraphLength(c,p,k,i,0)===0){if(own(d,t.colCount??t.cols,c,p,k,i)){d.insertTextInCell(c,p,k,i,0,0,text);n++}else sk++}}catch(_){e++}}}
const b=d.pageCount();let out=0,tail='',mark=0;for(let i=0;i<b;i++){document.body.innerHTML=d.renderPageSvg(i);const g=document.querySelector('svg'),r=g.getBoundingClientRect(),v=g.viewBox.baseVal,H=r.top+(v&&v.height?r.height:r.height);let vis='';
for(const q of g.querySelectorAll('text')){const z=q.textContent.trim();if(!z)continue;const k=q.getBoundingClientRect();if(k.top+k.height/2>H-2){out+=z.length;tail+=z}else vis+=z}if(/2\d\d(mm|㎜)[×x]\d\d\d(mm|㎜)/.test(vis))mark++}
d.free();return [a,b,n,sk,e,out,mark,tail.slice(0,40)]};window.ready=1</script>'''
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.wasm': 'application/wasm', '.js': 'text/javascript'}
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == '/': self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(PAGE.encode()); return
        super().do_GET()
    def translate_path(self, p): return str((N if p.startswith('/node_modules/') else W) / p.lstrip('/'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(W))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p, open(OUT, 'w', newline='') as o:
    w = csv.writer(o); w.writerow(['파일', '채운 글자', '빈 양식 쪽수', '채운 뒤 쪽수', '채운 칸', '건너뛴 칸', '오류', '쪽 아래로 밀려 안 보이는 글자', '용지 규격 줄이 보이는 쪽', '밀린 글자 앞부분'])
    b = p.chromium.launch(executable_path=X, headless=False, args=['--headless=new', '--no-sandbox']); g = b.new_page(); g.goto(f'http://127.0.0.1:{srv.server_port}/'); g.wait_for_function('window.ready')
    for f in sys.argv[6:]:
        assert (W / f).is_file(), f
        for t in FILL: w.writerow([f, t, *g.evaluate('([u,t])=>fill(u,t)', ['/' + f, t])]); o.flush()
    b.close()
