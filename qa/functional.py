"""Functional regressions for the shipping offline entrypoint and arbitrary hosts."""
import json,os,time,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
from matrix import browser,new,ROOT,URL
OUT=ROOT/'proof'/'functional'
OUT.mkdir(exist_ok=True,parents=True)
tests=[]
errors=[]
def record(key,value,detail=None):
    tests.append({'check':key,'pass':bool(value),'detail':detail})
    print(('PASS ' if value else 'FAIL ')+key,str(detail)[:550],flush=True)
    (OUT/'result.json').write_text(json.dumps({'tests':tests,'errors':errors},ensure_ascii=False,indent=2))
def status(page):
    return page.evaluate('()=>playground.metrics.status')
def click(page,selector):
    page.locator(selector).first.click(timeout=8000)
def verify(page,key,test):
    result=page.evaluate('()=>('+test+')')
    record(key,result)
def shot(p,name):
    p.screenshot(path=OUT/(name+'.png'))
def wait(p):
    p.wait_for_timeout(470)
def goto(p):
    p.goto(URL)
    p.wait_for_function('Boolean(window.playground)')
    wait(p)
def css(p):
    return p.evaluate("document.body.dataset.matEngine==='css' && !document.querySelector('[data-mat-render]')")
def nav(page,name):
    click(page,'[data-target='+name+']')
def check_keyboard(p):
    click(p,'#name')
    p.keyboard.press('Tab')
    verify(p,'Tab advances to actual editable textarea',"document.activeElement.id==='note'")
    p.keyboard.press('Tab')
    p.keyboard.press('ArrowRight')
    verify(p,'Arrow shifts focus, not committed state',"""document.activeElement.dataset.value==='both' && document.querySelector('#format button').getAttribute('aria-pressed')==='true'""")
    p.keyboard.press('Enter')
    verify(p,'Enter updates caption immediately',"""document.querySelector('#caption').textContent.includes('The Last Ferry')""")
    p.keyboard.press('Tab')
    verify(p,'Keyboard focus uses visible ring',"""getComputedStyle(document.activeElement).outlineWidth==='3px'""")
    shot(p,'keyboard')
def check_export(p,tag):
    click(p,'#export');wait(p)
    verify(p,tag+' sheet owns native focus',"""document.querySelector('#export-sheet').open && document.activeElement.closest('dialog').id==='export-sheet'""")
    if tag=='gpu':
        verify(p,'Top sheet exclusively owns one canvas',"""document.querySelectorAll('[data-mat-render]').length===1 && !!document.querySelector('#export-sheet [data-mat-render]') && !document.querySelector('.shell [data-mat-painted]')""")
        shot(p,'bottom-sheet')
    click(p,'#filetype [data-value=txt]');click(p,'#review');wait(p)
    verify(p,tag+' stacked dialog isolates focus',"""document.activeElement.closest('dialog').id==='confirm' && document.querySelector('#filename').textContent.endsWith('.txt') && document.querySelectorAll('dialog[open]').length===2""")
    if tag=='gpu':
        verify(p,'Second layer suspends both lower layers',"""!!document.querySelector('#confirm [data-mat-render]') && !document.querySelector('#export-sheet [data-mat-painted],.shell [data-mat-painted]')""")
        shot(p,'nested-dialog')
    p.keyboard.press('Escape');wait(p)
    verify(p,tag+' Escape restores parent control',"""document.activeElement.id==='review' && document.querySelectorAll('dialog[open]').length===1""")
    p.keyboard.press('Escape');wait(p)
    verify(p,tag+' Escape restores original control',"""document.activeElement.id==='export' && !document.querySelector('dialog[open]')""")
    if tag=='gpu':
        verify(p,'Canvas returns to workbench',"""document.querySelectorAll('body > canvas[data-mat-render]').length===1""")
        click(p,'#export');click(p,'#review')
        with p.expect_download(timeout=5000) as event:click(p,'#download')
        data=event.value.path().read_text()
        record('Downloaded text uses exact preview',data==p.evaluate("document.querySelector('#caption').textContent+'\\n\\n'+document.querySelector('#note').value+'\\n'"),len(data))
        click(p,'#export');click(p,'#filetype [data-value=svg]');click(p,'#review')
        with p.expect_download(timeout=5000) as event:click(p,'#download')
        blob=event.value.path().read_bytes()
        record('Original vector export is a self-contained file',blob.startswith(b'<svg ') and blob.endswith(b'</svg>') and b'<script' not in blob,hashlib.sha256(blob).hexdigest())
def check_gestures(p):
    p.evaluate("window.routeClicks=0;document.querySelector('.dock').addEventListener('click',()=>routeClicks++)")
    def center(name):
        r=p.locator('[data-target='+name+']').bounding_box()
        return [r['x']+r['width']/2,r['y']+r['height']/2]
    a,b=center('edit'),center('list')
    p.mouse.move(*a);p.mouse.down();p.mouse.move(*b,steps=4)
    verify(p,'Drag previews without early page change',"""!document.querySelector('[data-page=edit]').hidden && routeClicks===0""")
    p.keyboard.press('Escape');p.mouse.up()
    verify(p,'Escape cancels dragged selection',"""!document.querySelector('[data-page=edit]').hidden && routeClicks===0""")
    p.mouse.move(*a);p.mouse.down();p.mouse.move(*b,steps=3);p.mouse.up()
    verify(p,'Drag end commits once to actual native button',"""!document.querySelector('[data-page=list]').hidden && routeClicks===1""")
    p.mouse.move(*b);p.mouse.down();p.mouse.move(*a,steps=4);p.mouse.move(a[0],a[1]-130);p.mouse.up()
    verify(p,'Outside drop does not change route',"""!document.querySelector('[data-page=list]').hidden && routeClicks===1""")
    p.evaluate("for(const n of ['edit','guide','states','list'])document.querySelector('[data-target='+n+']').click()")
    wait(p)
    verify(p,'Rapid reversal ends at latest route',"""!document.querySelector('[data-page=list]').hidden && document.querySelectorAll('.dock [aria-current]').length===1""")
    before=p.evaluate('playground.metrics.count')
    p.evaluate("document.querySelector('#rows').scrollTop=1750")
    p.wait_for_function('''before=>{
      const m=playground.metrics;
      return m.status.engine==='css'||(m.count>before && m.last && !m.last.moving && document.querySelector('#rows [data-mat-painted]') && !document.querySelector('#rows .dense-row').hasAttribute('data-mat-painted'))
    }''',arg=before,timeout=10000)
    detail=p.evaluate('''()=>({status:playground.metrics.status,last:playground.metrics.last,rows:[...document.querySelectorAll('#rows [data-mat-painted]')].map(el=>el.querySelector('.num').textContent)})''')
    record('Only visible list rows consume the budget',bool(detail['rows']) and len(detail['rows'])<16,detail)
    verify(p,'Offscreen rows are culled',"""document.querySelectorAll('#rows .dense-row').length===50 && !!document.querySelector('#rows [data-mat-painted]') && !document.querySelector('#rows .dense-row').hasAttribute('data-mat-painted') && document.querySelectorAll('[data-mat-painted]').length<=16""")
    shot(p,'rows')
    p.evaluate("document.querySelector('#rows').scrollTop=0")
    nav(p,'edit')
def all_modes(p):
    palette=p.evaluate("""() => {
        const rgb=s=>s.match(/\\d+/g).slice(0,3).map(Number);
        const lum=c=>c.map(x=>x/255).reduce((a,v,i)=>a+[.2126,.7152,.0722][i]*(v<=.04045?v/12.92:((v+.055)/1.055)**2.4),0);
        const cr=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
        const colors=Array.from(document.querySelectorAll('#swatches button'),e=>e.dataset.value);
        colors.push('#000000','#ffffff','#ffff00','#00ffff','#ff00ff','#ffea00','#f7f3ee','#010104','#bba994','#00ff00');
        const result=[];
        for(const mode of ['light','dark'])for(const color of colors){
          document.body.dataset.mode=mode;document.body.style.setProperty('--mat-accent',color);
          playground.api.refresh();
          const style=getComputedStyle(document.body),get=key=>rgb(style.getPropertyValue('--mat-'+key));
          const surfaces=['face','rail','base','wash'].map(get);
          const min=key=>Math.min(...surfaces.map(bg=>cr(get(key),bg)));
          result.push({mode,color,ink:min('ink'),muted:min('muted'),active:min('active'),focus:min('focus'),primary:cr(get('on'),get('active'))});
        }
        document.querySelector('#reset-config').click();return result;
    }""")
    (OUT/'contrast.json').write_text(json.dumps(palette,indent=2))
    minima={k:min(v[k] for v in palette) for k in ['ink','muted','active','focus','primary']}
    record('Six presets plus ten custom colors in both modes',len(palette)==32 and min(minima.values())>=4.5,minima)
    p.evaluate("document.querySelector('#swatches button:nth-child(4)').click();document.querySelector('#mode [data-value=dark]').click();document.querySelector('#material [data-value=solid]').click()")
    p.reload();wait(p)
    record('Material, color and mode survive reload',css(p) and p.evaluate("document.body.dataset.mode==='dark' && document.getElementById('custom').value==='#c7407b'"))
    p.evaluate("document.querySelector('#reset-config').click()")
    wait(p)
def touch(p):
    goto(p)
    p.tap('[data-target=gallery]')
    p.wait_for_timeout(400)
    verify(p,'Touch: gallery destination',"""!document.querySelector('[data-page=gallery]').hidden""")
    shot(p,'gallery')
    p.tap('#gallery [data-view="0"]')
    wait(p)
    verify(p,'Touch: unfiltered viewer',"""document.getElementById('viewer').open && getComputedStyle(document.querySelector('#photo')).filter==='none'""")
    shot(p,'viewer')
    p.tap('#viewer [data-close]')
    p.tap('#appearance');wait(p);shot(p,'phone-settings')
    p.tap('#mode [data-value=dark]');p.tap('#swatches button:nth-child(4)')
    p.tap('#appearance')
    p.tap('[data-target=states]');wait(p)
    p.tap('#loading');p.tap('#switch');wait(p)
    verify(p,'Touch: busy semantics and real switch state',"""document.querySelector('#loading').getAttribute('aria-busy')==='true' && document.querySelector('#size-row').hidden""")
    shot(p,'states')
    p.tap('#loading');p.tap('#more');wait(p);shot(p,'popover')
    verify(p,'Anchored menu stays visible and next to its trigger',"""(()=>{const r=document.querySelector('#popover').getBoundingClientRect(),a=document.querySelector('#more').getBoundingClientRect();return r.top>=10 && r.bottom<=innerHeight-10 && Math.min(Math.abs(r.top-a.bottom),Math.abs(r.bottom-a.top))<=10})()""")
    p.keyboard.press('Escape')
    # Touch gesture generated through Chromium's input domain, not DOM-dispatched events.
    c=p.context.new_cdp_session(p)
    def center(target):
        box=p.locator('[data-target='+target+']').bounding_box()
        return {'x':box['x']+box['width']/2,'y':box['y']+box['height']/2}
    def gesture(end):
        a,b=center('states'),center('list')
        c.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[a]})
        for i in range(1,5):
            pt={key:a[key]+(b[key]-a[key])*i/4 for key in ['x','y']}
            c.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[pt]})
        c.send('Input.dispatchTouchEvent',{'type':end,'touchPoints':[]})
    gesture('touchCancel')
    verify(p,'Touch cancel keeps current page',"""!document.querySelector('[data-page=states]').hidden""")
    gesture('touchEnd')
    verify(p,'Touch drag commits on release',"""!document.querySelector('[data-page=list]').hidden""")
    wait(p)
    p.tap('#column [data-value=size]')
    verify(p,'Touch: 50 physical card metadata values update',"""Array.from(document.querySelectorAll('#rows .type')).filter(e=>e.textContent.endsWith('cm')).length===50""")
    shot(p,'phone-rows')
    p.tap('[data-target=guide]');wait(p);shot(p,'guide')
def restoration(p):
    goto(p)
    p.evaluate("""()=>{const c=document.querySelector('[data-mat-render]');window.ext=c.getContext('webgl2').getExtension('WEBGL_lose_context');ext.loseContext()}""")
    p.wait_for_function("playground.metrics.status.reason==='context-lost'")
    record('Context loss exposes usable CSS',css(p))
    nav(p,'gallery')
    p.evaluate("ext.restoreContext()")
    p.wait_for_function("document.body.dataset.matEngine==='webgl2'")
    wait(p)
    verify(p,'Context recovery redraws current route',"""document.querySelectorAll('[data-mat-render]').length===1 && !document.querySelector('[data-page=gallery]').hidden""")
    p.evaluate("ext.loseContext()")
    p.wait_for_function("playground.metrics.status.reason==='repeated-loss'")
    record('Two losses in 30 s retire optics',css(p))
def main():
    with sync_playwright() as pw:
        b=browser(pw)
        p=new(b,(1440,900,2),errors)
        goto(p);record('Real WebGL2 path',status(p)['engine']=='webgl2',status(p))
        check_keyboard(p);check_export(p,'gpu')
        p.close()
        p=new(b,(1440,900,1),errors);goto(p)
        check_gestures(p);all_modes(p)
        nav(p,'states');click(p,'#more');wait(p);shot(p,'panel-actions');p.keyboard.press('Escape')
        p.close()
        p=new(b,(390,844,3),errors);touch(p);p.close()
        p=new(b,(720,740,1),errors);restoration(p);p.close()
        for query,value in [('prefers-reduced-motion','reduce'),('prefers-reduced-transparency','reduce'),('prefers-contrast','more'),('forced-colors','active')]:
            p=new(b,(390,844,3),errors)
            c=p.context.new_cdp_session(p)
            c.send('Emulation.setEmulatedMedia',{'features':[{'name':query,'value':value}]})
            goto(p)
            media=p.evaluate("query=>matchMedia(query).matches",f'({query}: {value})')
            record(query+' activates CSS',media and css(p),status(p))
            shot(p,query)
            if query=='prefers-reduced-motion':check_export(p,'reduced')
            nav(p,'gallery')
            verify(p,query+' keeps selection',"""!document.querySelector('[data-page=gallery]').hidden""")
            p.close()
        b.close()
        for flag,expect in [('--disable-webgl2','webgl1'),('--disable-webgl','css')]:
            b=browser(pw,[flag])
            p=new(b,(430,932,3),errors);goto(p)
            record(flag,status(p)['engine']==expect,status(p));shot(p,expect)
            if expect=='css':check_export(p,'no-GL')
            p.close();b.close()
    record('No browser JS or GL errors',not errors,errors)
    print('Total:',len(tests),'failed:',sum(not t['pass'] for t in tests))
    assert all(t['pass'] for t in tests)
if __name__=='__main__':main()
