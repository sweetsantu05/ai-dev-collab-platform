import {chromium} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import {mkdir,writeFile} from 'node:fs/promises';
const output=new URL('../../docs/assets/liquid/public/',import.meta.url).pathname;
await mkdir(output,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH??'/usr/bin/chromium'});
const results=[];
try{
 for(const theme of ['light','dark'])for(const [name,route,widths]of [['landing','/',[320,360,390,430,768,1024,1280,1440,1920]],['login','/login',[390,1440]],['registration','/register',[390,1440]],['forgot','/forgot-password',[390,1440]],['reset','/reset-password',[390,1440]],['verification','/verify-email',[390,1440]]]){
  const context=await browser.newContext({baseURL:'http://localhost:18080'});
  await context.addInitScript(theme=>{localStorage.setItem('devcollab-theme',theme);localStorage.setItem('devcollab-motion','reduced')},theme);
  for(const width of widths){
   const page=await context.newPage();const resourceFailures=[];
   page.on('response',response=>{const path=new URL(response.url()).pathname;if(response.status()>=400&&!path.startsWith('/api/'))resourceFailures.push({path,status:response.status()})});
   await page.setViewportSize({width,height:900});await page.goto(route);await page.waitForLoadState('networkidle');await page.evaluate(()=>document.fonts.ready);
   const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
   const brokenImages=await page.evaluate(()=>Array.from(document.images).filter(image=>!image.complete||!image.naturalWidth).map(image=>new URL(image.src).pathname));
   const axe=await new AxeBuilder({page}).analyze();
   await page.screenshot({path:output+name+'-'+theme+'-'+width+'.jpg',type:'jpeg',quality:78,fullPage:true,animations:'disabled'});
   results.push({name,theme,width,overflow,brokenImages,resourceFailures,violations:axe.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))}))});await page.close();
  }await context.close();
 }
 await writeFile(output+'results.json',JSON.stringify({browser:browser.version(),results},null,2));console.log(JSON.stringify({cases:results.length,issues:results.filter(r=>r.overflow||r.violations.length||r.brokenImages.length||r.resourceFailures.length)}));
}finally{await browser.close()}
