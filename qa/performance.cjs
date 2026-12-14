/* Standalone local benchmark. No server or external assets. */
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {performance}=require('node:perf_hooks');
const {chromium}=require(process.env.PLAYWRIGHT||'playwright');
const directory=path.resolve(process.argv[2]||'proof');
const target=path.resolve(process.argv[3]||'index.html');
const profile=process.argv[4]||'desktop';
const mobile=profile==='mobile';
const width=mobile?390:1440, height=mobile?844:900,dpr=mobile?3:2;
const round=v=>Math.round(v*1000)/1000;
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const sw=process.env.SOFTWARE==='1';
fs.mkdirSync(directory,{recursive:true});
const filename=path.join(directory,'performance-'+profile+'.json');
async function run() {
 const browser=await chromium.launch({
   executablePath:process.env.CHROME||undefined,headless:true,
   args:sw?['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']:['--enable-gpu']
 });
 try {
  const p=await browser.newPage({viewport:{width,height},deviceScaleFactor:dpr,isMobile:mobile,hasTouch:mobile});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.on('console',m=>{if(m.type()==='error'||m.text().includes('GL_INVALID'))errors.push(m.text());});
  await p.addInitScript(()=>{
    const raf=window.requestAnimationFrame.bind(window);
    const watch={events:0,dist:0,max:0,prev:0,swaps:0,raf:0,registered:0,cost:0,long:[],supported:PerformanceObserver.supportedEntryTypes.includes('longtask'),start:0,spans:[],paused:false};
    function reset(){
      Object.assign(watch,{events:0,dist:0,max:0,prev:document.getElementById('rows').scrollTop,swaps:0,raf:0,registered:0,cost:0,long:[],start:performance.now(),spans:[],paused:false});
    }
    window.requestAnimationFrame=(fn)=>{
      watch.registered++;
      return raf(time=>{
        const at=performance.now();
        try{fn(time);} finally {
          watch.raf++;
          watch.cost+=performance.now()-at;
          watch.spans.push(time);
        }
      });
    };
    if(watch.supported)new PerformanceObserver(list=>{
      for(const e of list.getEntries()) if(e.startTime>=watch.start && !watch.paused)watch.long.push({at:e.startTime-watch.start,ms:e.duration});
    }).observe({type:'longtask'});
    document.addEventListener('scroll',e=>{
      if(e.target.id!=='rows')return;
      const y=e.target.scrollTop;
      watch.events++;watch.dist+=Math.abs(y-watch.prev);watch.prev=y;watch.max=Math.max(watch.max,y);
    },true);
    document.addEventListener('click',e=>{if(e.target.closest('#column button'))watch.swaps++;});
    window.resetQA=reset;
    window.collectQA=()=>{
      const {metrics}=window.playground,rows=document.getElementById('rows');
      const spans=watch.spans.slice(1).map((v,i)=>v-watch.spans[i]).sort((a,b)=>a-b);
      return {...watch,spans:undefined,p50:spans[Math.floor(spans.length*.5)],p95:spans[Math.floor(spans.length*.95)],
        elapsed:performance.now()-watch.start,metrics,range:rows.scrollHeight-rows.clientHeight,rows:rows.children.length};
    };
  });
  const client=await p.context().newCDPSession(p);
  await client.send('Performance.enable');
  const metrics=async()=>Object.fromEntries((await client.send('Performance.getMetrics')).metrics.map(m=>[m.name,m.value]));
  await p.goto(pathToFileURL(target).href);
  await p.locator('[data-target="list"]').click();
  await p.waitForTimeout(1050);
  const r=await p.locator('#rows').boundingBox();
  await p.mouse.move(r.x+r.width*.47,r.y+r.height*.65);
  const hardware=await p.evaluate(()=>{
    const c=document.querySelector('[data-mat-render]');
    const gl=c&&(c.getContext('webgl2')||c.getContext('webgl'));
    const info=gl?.getExtension('WEBGL_debug_renderer_info');
    return {renderer:info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):null,
      maxRenderbufferSize:gl?.getParameter(gl.MAX_RENDERBUFFER_SIZE),width:innerWidth,height:innerHeight,dpr:devicePixelRatio,
      initial:playground.metrics.status};
  });
  await p.waitForTimeout(450);
  const start=await p.evaluate(()=>{resetQA();return collectQA();});
  const m0=await metrics();
  let i=0,swaps=0,wheel=0;
  const before=performance.now();let lastSwap=before-500;
  // Real wheel input through Chromium's input stack, native column button activation.
  // Scroll a full 50-image column in each direction, regardless of refresh cadence.
  const distance=Math.ceil(start.range/34);
  while(i<68) {
    const now=performance.now();
    if(now-lastSwap>=185) {
      lastSwap=now;
      swaps=(swaps+1)%3;
      await p.evaluate(index=>document.querySelectorAll('#column button')[index].click(),swaps);
    }
    await p.mouse.wheel(0,i<34?distance:-distance);wheel++;i++;
    await pause(Math.max(0,34-(performance.now()-now)));
  }
  await p.waitForTimeout(120);
  const m1=await metrics(),result=await p.evaluate(()=>collectQA());
  await p.waitForTimeout(1400);
  const idle0=await p.evaluate(()=>{resetQA();return collectQA();}),m2=await metrics();
  await p.waitForTimeout(2000);
  const m3=await metrics(),idle=await p.evaluate(()=>collectQA());
  const count=result.metrics.count-start.metrics.count;
  const out={
    recordedUTC:new Date().toISOString(),browser:'Chromium '+browser.version(),profile,hardware,
    input:{wheel,step:distance,rows:result.rows,scrollEvents:result.events,range:result.range,max:result.max,distance:result.dist,changes:result.swaps},
    timed:{ms:round(result.elapsed),frames:count,rafCallbacks:result.raf,engineMsPerDraw:count?round((result.metrics.ms-start.metrics.ms)/count):null,
      rafJsMsPerCallback:result.raf?round(result.cost/result.raf):null,
      allScriptMsPerDraw:count?round((m1.ScriptDuration-m0.ScriptDuration)*1000/count):null,
      browserTaskMs:round((m1.TaskDuration-m0.TaskDuration)*1000),p50IntervalMs:round(result.p50),p95IntervalMs:round(result.p95),
      longTaskSupported:result.supported,longTasks:result.long,last:result.metrics.last,status:result.metrics.status},
    idle:{ms:round(idle.elapsed),rafRequested:idle.registered,rafExecuted:idle.raf,draws:idle.metrics.count-idle0.metrics.count,
      scriptMs:round((m3.ScriptDuration-m2.ScriptDuration)*1000),taskMs:round((m3.TaskDuration-m2.TaskDuration)*1000),
      taskPercentOfOneCore:round((m3.TaskDuration-m2.TaskDuration)*100000/idle.elapsed),longTasks:idle.long},
    errors
  };
  fs.writeFileSync(filename,JSON.stringify(out,null,2)+'\n');
  console.log(JSON.stringify(out));
  if(idle.raf||idle.registered||out.idle.draws||errors.length||result.rows!==50||result.max<result.range*.95||result.swaps<5||!count)process.exitCode=1;
 } finally { await browser.close(); }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
