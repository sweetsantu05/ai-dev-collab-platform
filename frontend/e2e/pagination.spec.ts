import {test, expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';
import AxeBuilder from '@axe-core/playwright';

test('issue filters search beyond the first page and navigation preserves page bounds', async ({page}) => {
 const accountResponse = await page.request.post('/api/v1/auth/register', {data: {
  name:'Pagination engineer',email:'pages-'+randomUUID()+'@example.org',password:randomUUID()
 }});
 expect(accountResponse.status()).toBe(201);
 const account=await accountResponse.json(), headers={Authorization:'Bearer '+account.access_token};
 const workspace=await (await page.request.post('/api/v1/workspaces',{headers,data:{name:'Pagination lab'}})).json();
 const base='/api/v1/workspaces/'+workspace.id+'/projects';
 const project=await (await page.request.post(base,{headers,data:{name:'Large board',key:'PAGE'}})).json();
 for(let batch=0;batch<9;batch++){
  await Promise.all(Array.from({length:6},async(_,j)=>{
   const number=batch*6+j;
   const response=await page.request.post(base+'/'+project.id+'/issues',{headers,data:{title:'Pagination task '+number,status:'todo',priority:number===53?'urgent':'medium',assignee_id:number<26?account.user.id:null}});
   expect(response.status()).toBe(201);
  }));
 }
 await page.goto('/projects/'+project.id);
 await page.getByRole('button',{name:'Issues',exact:true}).click();
 await expect(page.getByRole('status').filter({hasText:'Page 1'})).toContainText('54 matching issues');
 await expect(page.locator('button.row.stretch')).toHaveCount(50);
 await expect(page.getByRole('button',{name:'Previous issues',exact:true})).toBeDisabled();
 await page.getByRole('button',{name:'Next issues',exact:true}).click();
 await expect(page.getByRole('status').filter({hasText:'Page 2'})).toContainText('54 matching issues');
 await expect(page.locator('button.row.stretch')).toHaveCount(4);
 await expect(page.getByRole('button',{name:'Next issues',exact:true})).toBeDisabled();
 await page.getByLabel('Filter priority').selectOption('urgent');
 await expect(page.getByRole('status').filter({hasText:'Page 1'})).toContainText('1 matching issues');
 await expect(page.getByText('Pagination task 53',{exact:true})).toBeVisible();
 await page.getByLabel('Filter priority').selectOption('');
 await page.getByLabel('Search issues').fill('Pagination task 53');
 await expect(page.locator('button.row.stretch')).toHaveCount(1);
 await expect(page.getByText('Pagination task 53',{exact:true})).toBeVisible();
 await page.getByRole('link',{name:'My work',exact:true}).click();
 const assignments=page.getByRole('region',{name:'Assigned issues'});
 await expect(assignments.getByRole('link')).toHaveCount(25);
 expect((await new AxeBuilder({page}).include('.my-work').analyze()).violations).toEqual([]);
 await page.screenshot({path:'/tmp/devcollab-my-work-light.png',fullPage:true});
 await assignments.getByRole('button',{name:'Next page'}).click();
 await expect(assignments.getByRole('link')).toHaveCount(1);
 await expect(assignments.getByRole('button',{name:'Next page'})).toBeDisabled();
 await page.reload();
 await expect(assignments.getByRole('status')).toHaveText('Page 2');
 await assignments.getByRole('link').click();
 await expect(page.getByRole('dialog',{name:'Issue details'})).toBeVisible();
 await page.goBack();
 await expect(assignments.getByRole('status')).toHaveText('Page 2');
 await assignments.getByLabel('Status').selectOption('done');
 await expect(assignments.getByText('No completed assignments on this page.')).toBeVisible();
 await assignments.getByLabel('Status').selectOption('');
 await expect(assignments.getByRole('link')).toHaveCount(25);
 await page.getByRole('button',{name:'Switch to dark theme',exact:true}).click();
 await page.setViewportSize({width:320,height:800});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
 expect((await new AxeBuilder({page}).include('.my-work').analyze()).violations).toEqual([]);
 await page.screenshot({path:'/tmp/devcollab-my-work-dark-mobile.png'});
 const created=await page.request.post(base+'/'+project.id+'/issues',{
  headers,data:{title:'=Synthetic export formula',status:'done'},
 });
 expect(created.status()).toBe(201);
 await page.setViewportSize({width:1440,height:900});
 await page.getByRole('link',{name:'Analytics',exact:true}).click();
 const trend=page.getByRole('region',{name:'Issue completion trend'});
 await expect(trend).toContainText('1 completed');
 await page.getByLabel('Project',{exact:true}).selectOption(project.id);
 await page.getByRole('button',{name:'Apply filters'}).click();
 await expect(page).toHaveURL(/project_id=/);
 await expect(trend).toContainText('1 completed');
 await expect(page.getByRole('heading',{name:'Code reviews submitted'})).toHaveCount(0);
 const history=page.getByRole('region',{name:'Recorded engineering history'});
 await history.getByText('Completed transitions by day',{exact:true}).click();
 await expect(history.getByRole('definition')).toHaveText('1');
 await expect(history.getByText(/Cycle time is unavailable/)).toBeVisible();

 await page.getByLabel('Report',{exact:true}).selectOption('issues');
 const download=page.waitForEvent('download');
 await page.getByRole('button',{name:'Download report'}).click();
 const result=await download;
 expect(result.suggestedFilename()).toBe('issues.csv');
 const stream=await result.createReadStream();
 const contents: Buffer[]=[];
 for await (const chunk of stream) contents.push(Buffer.from(chunk));
 expect(Buffer.concat(contents).toString()).toContain("'=Synthetic export formula");
 await page.getByRole('button',{name:'Switch to light theme',exact:true}).click();
 expect((await new AxeBuilder({page}).include('.analytics-page').analyze()).violations).toEqual([]);
 await page.evaluate(()=>window.scrollTo(0,0));
 await page.screenshot({path:'/tmp/devcollab-analytics-light.png'});
 await page.getByRole('button',{name:'Switch to dark theme',exact:true}).click();
 await page.setViewportSize({width:320,height:800});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
 expect((await new AxeBuilder({page}).include('.analytics-page').analyze()).violations).toEqual([]);
 await page.screenshot({path:'/tmp/devcollab-analytics-dark-mobile.png'});
 await page.setViewportSize({width:1440,height:900});
 await page.getByRole('link',{name:'Workspace audit',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Workspace audit',exact:true})).toBeVisible();
 await page.getByLabel('Event family',{exact:true}).selectOption('issue');
 await expect(page.getByRole('region',{name:'Authorized workspace events'})).toContainText('issue created');
 await expect(page.getByRole('region',{name:'Workspace job diagnostics'})).toContainText('No indexing or review jobs');
 expect((await new AxeBuilder({page}).include('.analytics-page').analyze()).violations).toEqual([]);
});
