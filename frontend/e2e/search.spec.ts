import {test,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';
import AxeBuilder from '@axe-core/playwright';
import {mkdir} from 'node:fs/promises';
import {join} from 'node:path';

test('command palette supports keyboard navigation, deep links, theme and tenant switching',async({page})=>{
 const account=await (await page.request.post('/api/v1/auth/register',{data:{name:'Navigation engineer',email:'navigation-'+randomUUID()+'@example.org',password:randomUUID()}})).json();
 const headers={Authorization:'Bearer '+account.access_token};
 const workspace=await (await page.request.post('/api/v1/workspaces',{headers,data:{name:'Navigation lab'}})).json();
 const second=await (await page.request.post('/api/v1/workspaces',{headers,data:{name:'Secondary lab'}})).json();
 const root='/api/v1/workspaces/'+workspace.id;
 const project=await (await page.request.post(root+'/projects',{headers,data:{name:'Orchid project',key:'ORCHID'}})).json();
 await page.request.post(root+'/projects/'+project.id+'/issues',{headers,data:{title:'Orchid issue'}});
 await page.request.post(root+'/intel/knowledge',{headers,data:{title:'Orchid handbook',body:'Orchid deployment guidance.'}});
 await page.goto('/overview');
 await expect(page.getByRole('heading',{name:'Workspace overview'})).toBeVisible();
 const audit=await new AxeBuilder({page}).analyze();
 expect(audit.violations).toEqual([]);
 await page.keyboard.press('Control+k');
 const dialog=page.getByRole('dialog',{name:'Workspace command palette'});
 await expect(dialog).toBeVisible();
 expect((await new AxeBuilder({page}).analyze()).violations).toEqual([]);
 await dialog.getByRole('combobox').fill('Orchid issue');
 await expect(dialog.getByRole('option',{name:/Orchid issue/})).toBeVisible();
 await page.keyboard.press('ArrowDown');await page.keyboard.press('Enter');
 await expect(dialog).not.toBeVisible();
 await expect(page.getByRole('heading',{name:'Orchid issue',exact:true})).toBeVisible();
 await page.keyboard.press('Control+k');
 await dialog.getByRole('combobox').fill('Orchid handbook');
 await expect(dialog.getByRole('option',{name:/Orchid handbook/})).toBeVisible();
 await page.keyboard.press('Enter');
 await expect(page.getByLabel('Document title',{exact:true})).toHaveValue('Orchid handbook');
 await page.keyboard.press('Control+k');
 await dialog.getByRole('combobox').fill('Toggle theme');
 await page.keyboard.press('Enter');
 await expect(page.locator('html')).toHaveAttribute('data-theme','dark');
 await page.keyboard.press('Control+k');await page.keyboard.press('Escape');
 await expect(dialog).not.toBeVisible();
 await page.setViewportSize({width:390,height:844});
 await page.getByRole('button',{name:'Search workspace and commands'}).click();
 await dialog.getByRole('combobox').fill('Switch to Secondary lab');
 await page.keyboard.press('Enter');
 await expect(page.getByLabel('Current workspace')).toHaveValue(second.id);
 await page.getByRole('button',{name:'Search workspace and commands'}).click();
 await dialog.getByRole('combobox').fill('Orchid issue');
 await expect(dialog.getByText('No matching commands or records.')).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 await page.keyboard.press('Escape');
 for(const width of [360,390,768,1024,1440,1920]){
  await page.setViewportSize({width,height:900});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
 }
 if(process.env.SCREENSHOT_DIR){
  await mkdir(process.env.SCREENSHOT_DIR,{recursive:true});
  await page.screenshot({path:join(process.env.SCREENSHOT_DIR,'workspace-dark-desktop.png'),fullPage:true});
  await page.setViewportSize({width:390,height:844});
  await page.getByRole('button',{name:'Search workspace and commands'}).click();
  await page.screenshot({path:join(process.env.SCREENSHOT_DIR,'command-palette-mobile.png'),fullPage:true});
 }
});
