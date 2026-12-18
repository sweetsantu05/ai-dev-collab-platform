import {test,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';
import {mkdir} from 'node:fs/promises';
import {join} from 'node:path';

test('issue tool preview has no write until explicit confirmation',async({page})=>{
 const registered=await page.request.post('/api/v1/auth/register',{data:{name:'Tool engineer',email:'tool-browser-'+randomUUID()+'@example.org',password:randomUUID()}});
 expect(registered.status()).toBe(201);
 const account=await registered.json(),headers={Authorization:'Bearer '+account.access_token};
 const workspace=await (await page.request.post('/api/v1/workspaces',{headers,data:{name:'Tool workflow'}})).json();
 const path='/api/v1/workspaces/'+workspace.id+'/projects';
 const project=await (await page.request.post(path,{headers,data:{name:'Release tooling',key:'TOOL'}})).json();
 await page.goto('/intelligence');
 await page.getByText('Controlled issue drafting tool',{exact:true}).click();
 await page.locator('select[name=project]').selectOption(project.id);
 await page.getByLabel('Draft issue title',{exact:true}).fill('Prepare the deployment checklist');
 await page.getByLabel('Draft issue description',{exact:true}).fill('Confirm health checks and rollback steps before release.');
 await page.getByRole('button',{name:'Preview issue',exact:true}).click();
 await expect(page.getByRole('region',{name:'Issue draft preview'})).toBeVisible();
 expect((await (await page.request.get(path+'/'+project.id+'/issues',{headers})).json()).length).toBe(0);
 if(process.env.SCREENSHOT_DIR){
  await mkdir(process.env.SCREENSHOT_DIR,{recursive:true});
  await page.screenshot({path:join(process.env.SCREENSHOT_DIR,'controlled-tool-preview.png'),fullPage:true});
 }
 await page.getByRole('button',{name:'Confirm and create issue',exact:true}).click();
 await expect(page.getByRole('link',{name:'TOOL-1',exact:true})).toBeVisible();
 expect((await (await page.request.get(path+'/'+project.id+'/issues',{headers})).json()).length).toBe(1);
 await page.getByRole('link',{name:'TOOL-1',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Prepare the deployment checklist'})).toBeVisible();
});
