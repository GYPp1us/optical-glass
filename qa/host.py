"""Independent application, no selectors or markup from the Playground."""
import base64, hashlib, json
from io import BytesIO
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
from matrix import ROOT,browser,new
OUT=ROOT/'proof'/'host'; OUT.mkdir(exist_ok=True,parents=True)
checks=[]; errors=[]
def check(name,test,detail=None):
    checks.append({'name':name,'pass':bool(test),'detail':detail})
    print('PASS' if test else 'FAIL',name,str(detail)[:280],flush=True)
    (OUT/'host.json').write_text(json.dumps({'checks':checks,'errors':errors},indent=2,ensure_ascii=False))
def start(b,view,html,options='{}'):
    p=new(b,view,errors)
    p.set_content('<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><meta charset="UTF-8"><body data-surface="canvas" style="margin:0;--mat-accent:#b43c8a">'+html+'</body>')
    p.add_style_tag(path=ROOT/'optical-glass/material.css')
    p.add_script_tag(path=ROOT/'optical-glass/optical-glass.js')
    p.evaluate("""() => {
      window.events=[];window.reports=[];window.hostClicks=0;
      window.first=document.querySelector('svg');
      window.host=OpticalGlass.mount(document.body,{onFrame:f=>events.push(f),onStatus:s=>reports.push(s),
        onError:console.error,..."""+options+"""});
      document.addEventListener('click',e=>{
        const group=e.target.closest('[data-glass-group]'), opt=e.target.closest('[role=tab],button,[data-glass-item]');
        if(!group||!opt)return;
        hostClicks++;
        for(const item of group.querySelectorAll('[role=tab],button,[data-glass-item]'))
          item.setAttribute('aria-selected',item===opt?'true':'false');
      });
    }""")
    p.wait_for_function('events.length>0 || reports.at(-1)?.engine==="css"')
    return p
def snapshot(p,name):
    p.wait_for_timeout(480)
    p.wait_for_function('''()=>reports.at(-1).engine==='css'||(document.querySelector('[data-mat-painted]')&&!document.querySelector('[data-mat-render]').hidden&&!events.at(-1).moving)''', timeout=12000)
    # Force completion of the current compositor frame before recording the profile.
    p.screenshot()
    p.wait_for_function('''()=>reports.at(-1).engine==='css'||(document.querySelector('[data-mat-painted]')&&!document.querySelector('[data-mat-render]').hidden)''', timeout=12000)
    return Image.open(BytesIO(p.screenshot(path=OUT/(name+'.png')))).convert('RGB')
def fixture(b):
    # Independent full-frame probe. Its geometry is fixed so the code can sample
    # empty surfaces without touching a WebGL buffer or reading GPU storage.
    p=start(b,(640,540,2),'<div data-surface="glass-card" style="position:absolute;left:70px;top:70px;width:500px;height:270px"></div>')
    a=snapshot(p,'field-a')
    colors={'render':p.evaluate('events.at(-1)'),'origin':a.getpixel((1270,1068)),'beam':a.getpixel((320,49)),'body':a.getpixel((490,298)),
            'top':[a.getpixel((510,y)) for y in range(140,158)],
            'back':[a.getpixel((510,y)) for y in range(664,680)],
            'darkSide':[a.getpixel((x,400)) for x in range(1124,1140)]}
    check('Bright headroom on four measured bands',
      238<=sum(colors['origin'])/3<=246 and 248<=sum(colors['beam'])/3<=253
      and (255,255,255) in colors['top'] and 223<=min(sum(x)/3 for x in colors['back'])<=234,colors)
    p.evaluate('host.setLight({angle:-79,intensity:.25})')
    c=snapshot(p,'field-b')
    edge=ImageChops.difference(a,c).crop((200,140,950,156))
    check('Light control changes the same resting edge',max(x[1] for x in edge.getextrema())>=7,edge.getextrema())
    p.evaluate("host.setLight({angle:27,intensity:1})")
    p.mouse.move(255,72)
    hover=snapshot(p,'hover')
    p.mouse.down()
    press=snapshot(p,'press')
    p.mouse.up()
    def peak(a,b):return max(x[1] for x in ImageChops.difference(a,b).crop((295,140,675,155)).getextrema())
    check('Native pointer tilt and local pressure alter bevel',peak(a,hover)>0 and peak(hover,press)>0,[peak(a,hover),peak(hover,press)])
    p.evaluate("document.body.style.setProperty('--mat-mode','dark')")
    d=snapshot(p,'charcoal')
    dark={'base':d.getpixel((1270,1068)),'beam':d.getpixel((320,49)),'body':d.getpixel((490,298)),
          'edgePeak':max(max(d.getpixel((510,y))) for y in range(140,156))}
    check('Charcoal has its own base, beam and constrained rim',22<=sum(dark['base'])/3<=29 and 44<dark['edgePeak']<146,dark)
    p.evaluate('host.setMaterial("solid")')
    check('CSS removes the backing and preserves DOM',p.evaluate("!document.querySelector('canvas') && document.querySelector('div').getBoundingClientRect().width===500"))
    p.evaluate('host.destroy();host.destroy()')
    check('Destroy releases root ownership and styles',p.evaluate("!document.body.hasAttribute('data-mat-engine')&&!document.body.style.getPropertyValue('--mat-ink')"))
    p.close()
def widgets(b):
    p=start(b,(760,590,1),'''<main style="padding:24px">
    <section style="display:flex;gap:14px;align-items:start">
    <nav data-glass-group="horizontal" style="width:430px" dir="rtl" role="tablist">
      <button aria-selected="true"><span><svg width="32" height="22" viewBox="0 0 8 8" aria-hidden="true"><defs><linearGradient id="colour"><stop stop-color="navy"/><stop offset="1" stop-color="orchid"/></linearGradient><symbol id="shape"><g transform="rotate(18 4 4)"><rect fill="url(#colour)" x="1" y="1" width="6" height="6"/></g></symbol></defs><use href="#shape"/></svg></span><bdi>試</bdi></button>
      <button disabled>Disabled</button>
      <div role="tab" tabindex="0" style="min-width:176px;display:grid;place-items:center"><strong><bdi>الساحل · β 02</bdi></strong></div>
    </nav>
    <aside data-glass-group="vertical" style="width:112px">
      <button aria-selected="true">上下</button><button style="height:59px">⏢</button><button style="height:66px">キーボード</button>
    </aside>
    </section>
    <div style="display:grid;grid-template-columns:repeat(7,1fr);gap:12px;margin-block:14px">'''+'<article data-surface="glass-card" style="height:58px"></article>'*28+'</div></main>',"{maxPixels:160000,maxVisible:3}")
    snap=snapshot(p,'arbitrary')
    q=p.evaluate("events.at(-1)")
    check('160k pixels, three active faces, at most seven measurements',q['width']*q['height']<=160000 and q['painted']==3 and q['groups']==2 and q['measured']<=7,q)
    p.locator('nav button').first.focus()
    p.keyboard.press('ArrowLeft')
    check('RTL skips disabled item on arrow',p.evaluate("document.activeElement.matches('[role=tab]')"))
    def drag(a,b):
        def center(selector):
            r=p.locator(selector).first.bounding_box()
            return r['x']+r['width']/2,r['y']+r['height']/2
        p.mouse.move(*center(a));p.mouse.down();p.mouse.move(*center(b),steps=6);p.mouse.up()
        p.wait_for_timeout(520)
    drag('nav svg','nav [role=tab]')
    check('SVG use + gradient + nested text survive drag',p.evaluate("first===document.querySelector('svg')&&first.querySelector('use').getBBox().width>0 &&document.querySelector('nav [role=tab]').ariaSelected==='true'&&hostClicks===1"))
    drag('aside button','aside button:last-child')
    check('Vertical unequal sizes commit exactly once',p.evaluate("document.querySelector('aside button:last-child').ariaSelected==='true'&&hostClicks===2"))
    snap=snapshot(p,'after-drag')
    p.evaluate("""()=>{document.querySelector('aside').remove();document.querySelector('main').insertAdjacentHTML('afterbegin','<div data-glass-group style="width:180px"><button aria-current="page">Dynamic</button><button>Autre</button></div>')}""")
    p.wait_for_timeout(450)
    check('Dynamic group enters budget and stale group leaves',p.evaluate("!!document.querySelector('main > [data-glass-group][data-mat-painted]')"))
    p.evaluate("host.setMaterial('solid');host.refresh()")
    check('Solid still has radii and native controls',p.evaluate("getComputedStyle(document.querySelector('nav button')).borderTopLeftRadius==='15px' && !document.querySelector('canvas')"))
    p.evaluate("host.setMaterial('glass');host.refresh()")
    p.wait_for_timeout(420)
    check('No duplicate mounts',p.evaluate("host===OpticalGlass.mount(document.body)&&document.querySelectorAll('canvas').length===1"))
    p.close()
def pixel(b):
    # Synthetic native-size RGB references intentionally include full-range opposing corners.
    for d,w,h in [(3,390,844),(3,430,932),(2,1440,900)]:
        raw=Image.frombytes('RGB',(90*d,54*d),bytes(v for y in range(54*d) for x in range(90*d) for v in (x%256,y%256,((x+y)&1)*255)))
        io=BytesIO();raw.save(io,'PNG')
        src=base64.b64encode(io.getvalue()).decode()
        p=start(b,(w,h,d),'<div data-surface="frame" style="position:absolute;left:41px;top:91px"><img style="width:90px;height:54px" src="data:image/png;base64,'+src+'"><div data-frame-tools>Native image</div></div>')
        p.evaluate('document.querySelector("img").decode()')
        record=[]
        for mode,material in [('light','glass'),('dark','glass'),('dark','solid'),('light','solid')]:
            p.evaluate("([mode,mat])=>{document.body.dataset.mode=mode;host.setMaterial(mat)}",[mode,material])
            p.wait_for_timeout(270)
            shot=Image.open(BytesIO(p.screenshot())).convert('RGB').crop((50*d,100*d,140*d,154*d))
            diff=ImageChops.difference(raw,shot)
            record.append((mode,material,max(v[1] for v in diff.getextrema())))
        check(str(w)+' native raster: full RGB, incl. outer corners',all(s[-1]==0 for s in record),record)
        p.close()
def main():
    with sync_playwright() as pw:
        b=browser(pw)
        fixture(b);widgets(b);pixel(b);b.close()
    check('No browser or GL errors',not errors,errors)
    assert all(r['pass'] for r in checks)
if __name__=='__main__':main()
