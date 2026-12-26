import {test,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';
import {mkdir} from 'node:fs/promises';
import {join} from 'node:path';
import AxeBuilder from '@axe-core/playwright';

const toolEmail='tool-browser-'+randomUUID()+'@example.org';
const toolPassword=randomUUID();
test.beforeAll(async({request})=>{
 const registered=await request.post('/api/v1/auth/register',{data:{name:'Tool engineer',email:toolEmail,password:toolPassword}});
 expect(registered.status()).toBe(201);
});

test('issue tool preview has no write until explicit confirmation',async({page})=>{
 const login=await page.request.post('/api/v1/auth/login',{data:{email:toolEmail,password:toolPassword}});
 expect(login.status()).toBe(200);
 const account=await login.json(),headers={Authorization:'Bearer '+account.access_token};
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

test('one step agent stays in project context and drafts through confirmation',async({page})=>{
 const login=await page.request.post('/api/v1/auth/login',{data:{email:toolEmail,password:toolPassword}});
 expect(login.status()).toBe(200);
 const account=await login.json(),headers={Authorization:'Bearer '+account.access_token};
 const workspace=await (await page.request.post('/api/v1/workspaces',{headers,data:{name:'Agent workflow'}})).json();
 const root='/api/v1/workspaces/'+workspace.id;
 const project=await (await page.request.post(root+'/projects',{headers,data:{name:'Scoped project',key:'AGENT'}})).json();
 expect((await page.request.post(root+'/intel/knowledge',{headers,data:{title:'Deployment guide',body:'deployment readiness',project_id:project.id}})).status()).toBe(201);
 expect((await page.request.post(root+'/intel/knowledge',{headers,data:{title:'Workspace guide',body:'deployment readiness'}})).status()).toBe(201);
 await page.goto('/intelligence');
 await page.getByText('Controlled issue drafting tool',{exact:true}).click();
 await page.getByRole('textbox',{name:'Task'}).fill('deployment');
 await page.getByLabel('Project context').selectOption(project.id);
 await page.getByRole('button',{name:'Run one controlled tool'}).click();
 const result=page.getByRole('region',{name:'One step agent assistance'}).getByRole('status');
 await expect(result.getByText('Deployment guide')).toBeVisible();
 await expect(result.getByText('Workspace guide')).toHaveCount(0);
 await page.getByRole('textbox',{name:'Task'}).fill('Draft issue: Check deployment readiness');
 await page.getByLabel('Project context').selectOption(project.id);
 await page.getByRole('button',{name:'Run one controlled tool'}).click();
 await expect(page.getByRole('region',{name:'Issue draft preview'})).toBeVisible();
 expect((await (await page.request.get(root+'/projects/'+project.id+'/issues',{headers})).json()).length).toBe(0);
 await page.setViewportSize({width:390,height:844});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
 expect((await new AxeBuilder({page}).analyze()).violations).toEqual([]);
 if(process.env.SCREENSHOT_DIR){
  await mkdir(process.env.SCREENSHOT_DIR,{recursive:true});
  await page.screenshot({path:join(process.env.SCREENSHOT_DIR,'controlled-agent-preview-mobile.png'),fullPage:true});
 }
 await page.getByRole('button',{name:'Confirm and create issue'}).click();
 await expect(page.getByRole('link',{name:'AGENT-1'})).toBeVisible();
 expect((await (await page.request.get(root+'/projects/'+project.id+'/issues',{headers})).json()).length).toBe(1);
});
