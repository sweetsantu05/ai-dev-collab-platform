import {test,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';

test('knowledge document grounds a persistent private demo conversation',async({page})=>{
 const account=await (await page.request.post('/api/v1/auth/register',{data:{name:'Knowledge engineer',email:'knowledge-'+randomUUID()+'@example.org',password:randomUUID()}})).json();
 const response=await page.request.post('/api/v1/workspaces',{headers:{Authorization:'Bearer '+account.access_token},data:{name:'Knowledge lab'}});
 expect(response.status()).toBe(201);
 await page.goto('/intelligence');
 await page.getByRole('button',{name:'Knowledge documents',exact:true}).click();
 await page.getByLabel('Document title').fill('Deployment guide');
 await page.getByLabel('Markdown content').fill('# Deployments\n\nRestart deployment with health checks.');
 await page.getByRole('button',{name:'Create document'}).click();
 await expect(page.getByRole('button',{name:'Deployment guide',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Developer assistant',exact:true}).click();
 await page.getByLabel('Question',{exact:true}).fill('Explain deployment restart');
 await page.getByRole('button',{name:'Ask assistant'}).click();
 await expect(page.getByText('demo response',{exact:true})).toBeVisible();
 await expect(page.getByText('Restart deployment with health checks.',{exact:false}).first()).toBeVisible();
 await page.reload();
 await page.getByRole('button',{name:'Explain deployment restart',exact:true}).click();
 await expect(page.getByText('demo response',{exact:true})).toBeVisible();
 page.once('dialog',dialog=>dialog.accept());
 await page.getByRole('button',{name:'Delete conversation'}).click();
 await expect(page.getByRole('button',{name:'Explain deployment restart',exact:true})).toHaveCount(0);
});
