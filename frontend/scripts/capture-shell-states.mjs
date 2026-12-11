import {chromium} from '@playwright/test';
import {mkdir,writeFile} from 'node:fs/promises';
const output=new URL('../../docs/assets/liquid/states/',import.meta.url).pathname;
await mkdir(output,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH??'/usr/bin/chromium'});
const context=await browser.newContext({baseURL:'http://localhost:18080',storageState:'/tmp/devcollab-liquid-visual-session.json',viewport:{width:1440,height:1000}});
try{
 const page=await context.newPage();
 await page.addInitScript(()=>{localStorage.setItem('devcollab-theme','light');localStorage.setItem('devcollab-transparency','system');localStorage.setItem('devcollab-motion','reduced')});
 await page.goto('/overview');await page.waitForLoadState('networkidle');await page.evaluate(()=>document.fonts.ready);
 if(new URL(page.url()).pathname==='/login')throw new Error('Visual fixture unavailable');
 const capture=async name=>page.screenshot({path:output+name+'.jpg',type:'jpeg',quality:80,fullPage:true,animations:'disabled'});
 await page.getByRole('button',{name:'Appearance settings',exact:true}).click();await capture('appearance-light');
 await page.getByRole('checkbox',{name:/Reduce transparency/}).check();
 await page.getByRole('button',{name:'Dark',exact:true}).click();await page.keyboard.press('Escape');await capture('reduced-transparency-dark');
 await page.getByRole('button',{name:'Notifications',exact:true}).click();await capture('notifications-dark');await page.keyboard.press('Escape');
 await page.getByRole('button',{name:'User menu',exact:true}).click();await capture('profile-menu-dark');await page.keyboard.press('Escape');
 await page.keyboard.press('Control+k');await capture('command-palette-dark');await page.keyboard.press('Escape');
 await page.setViewportSize({width:390,height:844});await page.getByRole('button',{name:'Open navigation',exact:true}).click();await capture('mobile-navigation-dark');await page.keyboard.press('Escape');
 await writeFile('/tmp/devcollab-liquid-visual-session.json',JSON.stringify(await context.storageState()),{mode:0o600});
 console.log('Captured six actual shell interaction states with synthetic data.');
}finally{await browser.close()}
