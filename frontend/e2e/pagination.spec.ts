import {test, expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';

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
   const response=await page.request.post(base+'/'+project.id+'/issues',{headers,data:{title:'Pagination task '+number,status:'todo',priority:number===53?'urgent':'medium'}});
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
});
