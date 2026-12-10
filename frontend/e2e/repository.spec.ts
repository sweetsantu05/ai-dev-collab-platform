import {test,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';

test('synthetic repository indexing produces cited sources and disconnect clears them',async({page})=>{
 const response=await page.request.post('/api/v1/auth/register',{data:{name:'Repository engineer',email:'repo-'+randomUUID()+'@example.org',password:randomUUID()}});
 expect(response.status()).toBe(201);
 const account=await response.json();
 expect((await page.request.post('/api/v1/workspaces',{headers:{Authorization:'Bearer '+account.access_token},data:{name:'Repository lab'}})).status()).toBe(201);
 await page.goto('/repositories');
 await page.getByRole('button',{name:'Connect repository'}).click();
 await page.getByRole('button',{name:'Index source snapshot'}).click();
 await expect(page.getByText(/Keyword index · 2 chunks/)).toBeVisible();
 await page.getByLabel('Search indexed source').fill('normalization');
 await page.getByRole('button',{name:'Search sources'}).click();
 await expect(page.getByRole('heading',{name:'README.md',exact:true})).toBeVisible();
 await expect(page.getByText(/Lines 1–2/)).toBeVisible();
 await page.getByRole('link',{name:'AI studio',exact:true}).click();
 await page.getByLabel('Question',{exact:true}).fill('Explain route normalization');
 await page.getByRole('button',{name:'Ask assistant'}).click();
 await expect(page.locator('summary').filter({hasText:'README.md'})).toBeVisible();
 await page.getByRole('link',{name:'Repositories',exact:true}).click();
 page.once('dialog',dialog=>dialog.accept());
 await page.getByRole('button',{name:'Disconnect',exact:true}).click();
 await expect(page.getByText('No repositories connected.')).toBeVisible();
 await page.getByLabel('Search indexed source').fill('normalization');
 await page.getByRole('button',{name:'Search sources'}).click();
 await expect(page.getByText('No matching sources.')).toBeVisible();
});
