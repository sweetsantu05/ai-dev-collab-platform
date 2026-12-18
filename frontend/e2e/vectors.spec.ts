import {test,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';

test('configured deterministic pgvector workflow is labeled and grounds answers',async({page})=>{
 test.skip(process.env.TEST_VECTORS!=='1','Requires PostgreSQL and explicit demo embedding overlay');
 const response=await page.request.post('/api/v1/auth/register',{data:{name:'Vector engineer',email:'vector-browser-'+randomUUID()+'@example.org',password:randomUUID()}});
 expect(response.status()).toBe(201);
 const account=await response.json();
 expect((await page.request.post('/api/v1/workspaces',{headers:{Authorization:'Bearer '+account.access_token},data:{name:'Vector browser lab'}})).status()).toBe(201);
 await page.goto('/repositories');
 await page.getByRole('button',{name:'Connect repository'}).click();
 await page.getByRole('button',{name:'Index source snapshot'}).click();
 await expect(page.getByText(/Keyword index · 2 chunks/)).toBeVisible();
 await page.getByRole('button',{name:'Generate embeddings'}).click();
 await expect(page.getByText(/Vectors: 2 chunks · demo/)).toBeVisible();
 await page.getByRole('combobox',{name:/Search mode/}).selectOption('vector');
 await page.getByLabel('Search indexed source').fill('route normalization');
 await page.getByRole('button',{name:'Search sources'}).click();
 await expect(page.getByText('deterministic_test_vectors retrieval',{exact:true})).toBeVisible();
 await expect(page.getByRole('heading',{name:'README.md',exact:true})).toBeVisible();
 await page.getByRole('link',{name:'AI studio',exact:true}).click();
 await page.locator('select[name=retrieval_mode]').selectOption('vector');
 await page.getByLabel('Question',{exact:true}).fill('route normalization');
 await page.getByRole('button',{name:'Ask assistant'}).click();
 await expect(page.getByText('demo response',{exact:true})).toBeVisible();
 await expect(page.locator('summary').filter({hasText:'README.md'})).toBeVisible();
});
