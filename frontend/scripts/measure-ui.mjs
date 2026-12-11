// Local navigation diagnostics, not Lighthouse scores or production capacity.
import {chromium} from '@playwright/test';
import {mkdir,writeFile} from 'node:fs/promises';
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH??'/usr/bin/chromium'});
const context=await browser.newContext({baseURL:'http://localhost:18080',storageState:'/tmp/devcollab-liquid-visual-session.json',viewport:{width:1440,height:900}});
const samples=[];
try{
 for(const route of ['/overview','/projects']){
  const page=await context.newPage();
  await page.addInitScript(()=>{
   window.__uiMetrics={lcp:null,cls:0};
   new PerformanceObserver(list=>{for(const entry of list.getEntries())window.__uiMetrics.lcp=entry.startTime}).observe({type:'largest-contentful-paint',buffered:true});
   new PerformanceObserver(list=>{for(const entry of list.getEntries())if(!entry.hadRecentInput)window.__uiMetrics.cls+=entry.value}).observe({type:'layout-shift',buffered:true});
  });
  await page.goto(route);await page.waitForLoadState('networkidle');await page.evaluate(()=>document.fonts.ready);
  if(new URL(page.url()).pathname==='/login')throw new Error('Authenticated performance fixture unavailable');
  samples.push(await page.evaluate(route=>{
   const n=performance.getEntriesByType('navigation')[0];
   const paint=performance.getEntriesByName('first-contentful-paint')[0];
   return {route,ttfb_ms:n.responseStart-n.requestStart,dom_content_loaded_ms:n.domContentLoadedEventEnd,load_ms:n.loadEventEnd,fcp_ms:paint?.startTime??null,lcp_ms:window.__uiMetrics.lcp,cls:window.__uiMetrics.cls};
  },route));await page.close();
 }
 await writeFile('/tmp/devcollab-liquid-visual-session.json',JSON.stringify(await context.storageState()),{mode:0o600});
 const report={conditions:{browser:browser.version(),viewport:'1440x900',deviceScaleFactor:1,network:'localhost Docker; no throttling; shared Cloud host',cache:'same context; sequential routes; no resets between samples',samplesPerRoute:1,scope:'Initial-load diagnostics only; no INP, field CWV, Lighthouse, load/capacity or 60fps claim'},samples};
 await mkdir(new URL('../../docs/assets/liquid/performance/',import.meta.url),{recursive:true});
 await writeFile(new URL('../../docs/assets/liquid/performance/shell-local.json',import.meta.url),JSON.stringify(report,null,2));
 console.log(JSON.stringify(report));
}finally{await browser.close()}
