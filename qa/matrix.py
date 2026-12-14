"""Render the complete visual matrix in Chromium at device scale. No HTTP service."""
import base64, hashlib, json, math, os, re, shutil, sys, time
from io import BytesIO
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops
ROOT=Path(__file__).resolve().parents[1]
URL=Path(os.environ.get('TARGET',ROOT/('playground.html' if (ROOT/'playground.html').exists() else 'index.html'))).resolve().as_uri()
OUT=ROOT/'proof'/'full'
OUT.mkdir(parents=True,exist_ok=True)
SIZES=[(390,844,3),(430,932,3),(1440,900,2)]
def browser(p,flags=()):
    args=['--disable-dev-shm-usage',*flags]
    if os.getenv('SOFTWARE')=='1':args+=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']
    return p.chromium.launch(executable_path=os.environ.get('CHROME'),args=args)
def new(b,size,report,**kwargs):
    w,h,d=size
    page=b.new_page(viewport={'width':w,'height':h},device_scale_factor=d,
        has_touch=w<600,is_mobile=w<600,**kwargs)
    page.on('pageerror',lambda e:report.append(str(e)))
    page.on('console',lambda m:report.append(m.text) if m.type=='error' or 'GL_INVALID' in m.text else None)
    return page
def ready(page):
    page.wait_for_function("""()=>Boolean(window.playground)&&(document.body.dataset.matEngine==='css'||(playground.metrics.last&&playground.metrics.last.groups&&!playground.metrics.last.moving))""",timeout=20000)
    page.wait_for_timeout(480)
    page.wait_for_function('''()=>document.body.dataset.matEngine==='css'||(document.querySelector('.dock[data-mat-painted]') && !document.querySelector('[data-mat-render]').hidden)''',timeout=12000)
def snapshot(page,stem):
    data=page.screenshot(path=OUT/(stem+'.png'),animations='disabled')
    return Image.open(BytesIO(data)).convert('RGB')
def check_media(page,stem):
    page.evaluate("""async()=>{
      const hero=document.querySelector('#hero img'); await hero.decode();
      // Pin a shared compositor layer for this A/B only, AFTER the original screenshot;
      // otherwise changing a box shadow can invalidate the SVG's vector tiles.
      hero.style.willChange='transform';hero.scrollIntoView({block:'center',behavior:'instant'});
    }""")
    ready(page)
    box=page.locator('#hero img').bounding_box()
    shot=page.screenshot()
    facts=page.evaluate("""async()=>{
      const hero=document.querySelector('#hero img'),r=hero.getBoundingClientRect();
      const s=getComputedStyle(hero),frame=hero.closest('[data-surface="frame"]'),btn=hero.parentElement;
      const before={dpr:devicePixelRatio,opacity:s.opacity,filter:s.filter,radius:s.borderRadius,fit:s.objectFit,
        toolbarGap:document.querySelector('#hero figcaption').getBoundingClientRect().top-r.bottom,
        corners:[[1,1],[r.width-1,1],[1,r.height-1],[r.width-1,r.height-1]].every(([x,y])=>
          document.elementFromPoint(r.x+x,r.y+y)===hero)};
      // Keep the original scroll layer and exact subpixel origin. Moving vector art into a
      // fixed layer changes Chromium's rasterization even when both layers are unstyled.
      // Remove the frame contract, preserving the same node, layout and decoded image.
      // Re-creating an SVG node invokes a different vector rasterization, not a fair reference.
      const previous=frame.style.cssText, padding=getComputedStyle(frame).padding;
      const h=frame.getBoundingClientRect().height;
      frame.removeAttribute('data-surface');
      frame.style.cssText='padding:'+padding+';height:'+h+'px;background:none;box-shadow:none;border-radius:0';
      window.undoTest=()=>{frame.style.cssText=previous;frame.setAttribute('data-surface','frame');};
      const rect=hero.getBoundingClientRect();
      return {...before,matchedLayer:true,dx:rect.x-r.x,dy:rect.y-r.y,dw:rect.width-r.width,dh:rect.height-r.height};
    }""")
    page.wait_for_timeout(180)
    ref=page.screenshot()
    page.evaluate("""()=>{window.undoTest();delete window.undoTest;document.querySelector('#hero img').style.removeProperty('will-change');document.querySelector('#main').scrollTop=0}""")
    scale=facts['dpr']
    # Compare all fully covered pixels. At fractional outer edges the rasterizer
    # blends uncovered samples with the (deliberately different) background.
    region=(math.ceil(box['x']*scale),math.ceil(box['y']*scale),math.floor((box['x']+box['width'])*scale),math.floor((box['y']+box['height'])*scale))
    real=Image.open(BytesIO(shot)).convert('RGB').crop(region)
    bare=Image.open(BytesIO(ref)).convert('RGB').crop(region)
    diff=ImageChops.difference(real,bare)
    stats={'region':region,'pixels':real.width*real.height,'maxDiff':max(v[1] for v in diff.getextrema()),'changed':sum(ImageChops.lighter(ImageChops.lighter(diff.getchannel('R'),diff.getchannel('G')),diff.getchannel('B')).histogram()[1:]),'bbox':diff.getbbox(),**facts}
    if stats['bbox'] or not facts['corners']:
        real.save(OUT/(stem+'-art.png'))
        bare.save(OUT/(stem+'-bare.png'))
    return stats
def rendered_contrast(page):
    items=page.evaluate('''()=>{
      const map={title:'#work-title',subtitle:'.page[data-page=edit] .sub',card:'.editor h3',muted:'#saved',input:'#name',body:'#note'};
      return Object.fromEntries(Object.entries(map).map(([name,s])=>{
        const e=document.querySelector(s),r=e.getBoundingClientRect();
        const fg=getComputedStyle(e).color;
        e.style.setProperty('color','transparent','important');
        return [name,{s,x:r.x,y:r.y,w:r.width,h:r.height,fg,d:devicePixelRatio}];
      }));
    }''')
    bg=Image.open(BytesIO(page.screenshot())).convert('RGB')
    page.evaluate('''map=>{for(const e of Object.values(map))document.querySelector(e.s).style.removeProperty('color')}''',items)
    def lum(rgb):
        c=[v/255 for v in rgb]
        return sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for k,v in zip([.2126,.7152,.0722],c))
    result={}
    for n,m in items.items():
        scale=m['d']
        # Exclude empty margins, input borders and a native resize handle.
        pad=11 if n in ['input','body'] else 2
        region=tuple(round(v*scale) for v in (m['x']+pad,m['y']+pad,m['x']+m['w']-pad,m['y']+m['h']-pad))
        face=bg.crop(region)
        fg=tuple(map(int,re.findall(r'\d+',m['fg'])[:3]))
        A=lum(fg)+.05
        def contrast(c):
            B=lum(c)+.05
            return max(A/B,B/A)
        pixels=set(face.get_flattened_data() if hasattr(face,'get_flattened_data') else face.getdata())
        worst=min(pixels,key=contrast)
        result[n]={'foreground':fg,'background':worst,'region':region,'minimum':round(contrast(worst),3)}
    return result
def canary(page):
    """Native, fully opaque 120 × 80 CSS checker in the actual frame; every pixel incl. corners."""
    d=page.evaluate('devicePixelRatio')
    w,h=120*d,80*d
    src=Image.frombytes('RGB',(w,h),bytes(v for y in range(h) for x in range(w) for v in ((x*7)%256,(y*11)%256,255*((x+y)%2))))
    stream=BytesIO();src.save(stream,'PNG')
    url='data:image/png;base64,'+base64.b64encode(stream.getvalue()).decode()
    x,y=page.evaluate('''async url=>{
      const hero=document.querySelector('#hero img'), old=hero.getAttribute('style'), src=hero.src;
      window.restoreCanary=()=>{hero.src=src;if(old===null)hero.removeAttribute('style');else hero.setAttribute('style',old)};
      hero.src=url;hero.style.cssText='display:block;width:120px;height:80px;position:relative;';
      await hero.decode(); hero.scrollIntoView({block:'center',behavior:'instant'});
      const rect=hero.getBoundingClientRect();
      hero.style.left=(Math.ceil(rect.x)-rect.x)+'px';hero.style.top=(Math.ceil(rect.y)-rect.y)+'px';
      const now=hero.getBoundingClientRect();return [now.x,now.y];
    }''',url)
    ready(page)
    shot=Image.open(BytesIO(page.screenshot())).convert('RGB').crop((round(d*x),round(d*y),round(d*x)+w,round(d*y)+h))
    page.evaluate('''async()=>{window.restoreCanary();delete window.restoreCanary;await document.querySelector('#hero img').decode();document.querySelector('#main').scrollTop=0}''')
    diff=ImageChops.difference(shot,src)
    return {'pixels':w*h,'maxDiff':max(v[1] for v in diff.getextrema()),'bbox':diff.getbbox(),'origin':[x,y]}
def main():
    errors=[]
    records=[];prior=[]
    retry=os.getenv('RECHECK')
    if retry:
        old=json.loads((OUT/'records.json').read_text())
        assert not old['errors'] and len(old['records'])==36 and retry in {r['name'] for r in old['records']}
        prior=old.get('rechecks',[])
        records=old['records']
        oldrow=next(r for r in records if r['name']==retry)
        assert oldrow['route']!='webgl2' and oldrow['material']=='webgl2'
        folder=OUT/('pressure-'+str(len(prior)+1))
        folder.mkdir(exist_ok=True)
        for f in OUT.glob(retry+'*.png'):shutil.copyfile(f,folder/f.name)
        prior.append({'folder':folder.name,'record':oldrow})
    with sync_playwright() as p:
      for unavailable in [False,True]:
        if retry and unavailable:continue
        b=browser(p,['--disable-webgl'] if unavailable else [])
        for w,h,dpr in SIZES:
          if retry and not retry.startswith(f'{w}x{h}-{dpr}x-'):continue
          page=new(b,(w,h,dpr),errors)
          page.goto(URL)
          ready(page)
          for theme in ['purple','rose']:
            for mode in ['light','dark']:
              for route in (['no-webgl'] if unavailable else ['webgl2','solid']):
                stem=f'{w}x{h}-{dpr}x-{theme}-{mode}-{route}'
                if retry and retry!=stem:continue
                print(stem,flush=True)
                page.evaluate("""([theme,mode,route])=>{
                  const choose=(id,value)=>document.querySelector('#'+id+' [data-value="'+value+'"]').click();
                  document.querySelectorAll('#swatches button')[theme==='purple'?2:3].click();
                  choose('mode',mode); choose('material',route==='solid'?'solid':'glass');
                  document.querySelector('#main').scrollTop=0;
                }""",[theme,mode,route])
                ready(page)
                screen=snapshot(page,stem)
                facts=page.evaluate("""()=>{
                  const style=getComputedStyle(document.body),colors={};
                  for(const n of ['ink','muted','active','face','wash','on','base','rail','focus','accent'])colors[n]=style.getPropertyValue('--mat-'+n).trim();
                  const boxes={};
                  for(const id of ['.editor','#hero img','#name','#note','#format','#format button','#save','.dock','.dock button','main','.panel']) {
                    const r=document.querySelector(id).getBoundingClientRect();
                    boxes[id]=[r.x,r.y,r.width,r.height];
                  }
                  return {colors,boxes,mode:document.body.dataset.matTone,route:document.body.dataset.matEngine,status:playground.metrics.status,
                  scrollWidth:document.documentElement.scrollWidth,clientWidth:innerWidth,
                  blocked:[...document.querySelectorAll('.editor button,.dock button,.panel button')].filter(b=>b.clientWidth && b.scrollWidth>b.clientWidth+1).map(b=>b.innerText),
                  rendered:playground.metrics.last};
                }""")
                facts['contrast']=rendered_contrast(page)
                media=check_media(page,stem)
                facts["referenceRGB"]=canary(page)
                digest=hashlib.sha256((OUT/(stem+'.png')).read_bytes()).hexdigest()
                row={'name':stem,'sha256':digest,'screen':list(screen.size),'theme':theme,'material':route,**facts,'media':media}
                if retry:
                    row['isolatedRecheck']=True
                    records[records.index(oldrow)]=row
                else:records.append(row)
                (OUT/'records.json').write_text(json.dumps({'browser':b.version,'errors':errors,'records':records,'rechecks':prior},ensure_ascii=False,indent=2))
          page.close()
        b.close()
    print('Total',len(records),'errors',errors)
    assert not errors and len(records)==36
    for row in records:
        assert row['route']==('webgl2' if row['material']=='webgl2' else 'css'),row['name']
        assert not row['blocked'] and row['scrollWidth']==row['clientWidth'],row['name']
        assert min(m['minimum'] for m in row['contrast'].values())>=4.5,(row['name'],row['contrast'])
        if row['media']:
            m=row['media']
            # The independent RGB reference is the identity invariant. SVG is re-rasterized
            # at fractional extents; retain its uncontrolled differences for inspection.
            assert row['referenceRGB']['maxDiff']==0,(row['name'],row['referenceRGB'])
            assert max(abs(m[k]) for k in ['dx','dy','dw','dh'])==0 and m['corners'] and m['toolbarGap']>=0 and m['filter']=='none' and m['opacity']=='1' and m['radius']=='0px' and m['fit']=='contain',(row['name'],m)
    for width,_,_ in SIZES:
        sets={str(row['boxes']) for row in records if row['clientWidth']==width}
        assert len(sets)==1,(width,sets)
if __name__=='__main__':main()
