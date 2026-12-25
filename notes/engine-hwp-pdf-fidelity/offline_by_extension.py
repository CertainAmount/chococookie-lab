#!/usr/bin/env python3
"""인터넷을 끊은 채 rhwp 확장에 한글 파일을 끌어다 놓고 PDF로 저장해, 공식 PDF와 쪽수를 견준다. 받지 못한 파일의 서버 이름도 적는다.
사용: python offline_by_extension.py <작업폴더> <확장 폴더> <크롬> 파일이름(확장자 없이)...   결과 PDF: <작업폴더>/offline/"""
import os,sys,time,re,base64,tempfile,subprocess
from playwright.sync_api import sync_playwright
W,EXT,CH=sys.argv[1:4]; os.makedirs(W+'/offline',exist_ok=True)
with sync_playwright() as p, tempfile.TemporaryDirectory() as prof:
    c=p.chromium.launch_persistent_context(prof,executable_path=CH,headless=False,ignore_default_args=['--disable-extensions'],viewport={'width':1200,'height':900},locale='ko-KR',args=['--headless=new','--no-sandbox',f'--load-extension={EXT}',f'--disable-extensions-except={EXT}'])
    c.set_default_timeout(9000); c.add_init_script("window.print=function(){(window.parent||window).__html=document.documentElement.innerHTML}")
    s=c.service_workers[0] if c.service_workers else c.wait_for_event('serviceworker',timeout=15000); base='chrome-extension://'+s.url.split('/')[2]
    c.set_offline(True)
    t=c.new_page()
    try: t.goto('https://www.law.go.kr',timeout=5000); print('인터넷 됨?!')
    except Exception as e: print('인터넷 끊김 확인:',str(e).split('\n')[0][:80])
    t.close()
    for f in sys.argv[4:]:
        g=c.new_page(); bad=[]; g.on('requestfailed',lambda r:bad.append(r.url[:70])); g.goto(base+'/viewer.html'); time.sleep(1.5)
        try:
            b64=base64.b64encode(open(f'{W}/{f}.hwp','rb').read()).decode()
            g.evaluate('''([b,n])=>{const u=Uint8Array.from(atob(b),c=>c.charCodeAt(0)),d=new DataTransfer();d.items.add(new File([u],n,{type:'application/x-hwp'}));const e=document.elementFromPoint(600,500)||document.body;for(const k of ['dragenter','dragover','drop'])e.dispatchEvent(new DragEvent(k,{bubbles:true,cancelable:true,dataTransfer:d,clientX:600,clientY:500}))}''',[b64,f+'.hwp'])
            for _ in range(50):
                time.sleep(.25)
                for nm in ('열기','대체 글꼴로 보기'):
                    b=g.get_by_role('button',name=nm,exact=True)
                    if b.count() and b.first.is_visible(): b.first.click()
                x=g.inner_text('body')
                if '페이지 (' in x and not g.get_by_text('대체 글꼴로 보기',exact=True).count(): break
            seen=re.search(r'\d+ */ *(\d+) *쪽',x).group(1)
            g.locator('#menu-bar, .menu-bar').first.get_by_text('파일',exact=True).first.click(); g.locator('[data-cmd="file:print-to-pdf"]').first.click(); g.get_by_role('button',name='인쇄 창 열기').click(); g.wait_for_function('()=>window.__html',timeout=20000); H=g.evaluate('()=>window.__html'); g.close()
            q=c.new_page(); q.goto(base+'/print.html'); q.evaluate('h=>{document.documentElement.innerHTML=h}',H); q.wait_for_timeout(500); r=c.new_cdp_session(q).send('Page.printToPDF',{'preferCSSPageSize':True,'printBackground':False}); q.close()
            open(f'{W}/offline/{f}.pdf','wb').write(base64.b64decode(r['data'])); n=lambda u:re.search(r'Pages: +(\d+)',subprocess.run(['pdfinfo',u],capture_output=True,text=True).stdout)[1]
            print(f,'화면',seen,'저장',n(f'{W}/offline/{f}.pdf'),'공식',n(f'{W}/{f}.pdf'),'실패한 요청',len(bad),sorted({re.sub(r"https?://([^/]+).*",r"\1",u) for u in bad}))
        except Exception as e: print(f,'실패',type(e).__name__,str(e)[:200]); g.screenshot(path=W+'/offline/fail.png'); g.close()
    c.close()
