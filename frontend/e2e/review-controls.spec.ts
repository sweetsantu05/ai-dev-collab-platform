import {test,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';

test('review language and context persist through a real demo job',async({page})=>{
 const registration=await page.request.post('/api/v1/auth/register',{data:{name:'Review engineer',email:'review-controls-'+randomUUID()+'@example.org',password:randomUUID()}});
 expect(registration.status(),'Register the synthetic review engineer').toBe(201);
 const account=await registration.json();
 const headers={Authorization:'Bearer '+account.access_token};
 const creation=await page.request.post('/api/v1/workspaces',{headers,data:{name:'Review controls'}});
 expect(creation.status(),'Create the synthetic review workspace').toBe(201);
 const workspace=await creation.json();
 const root='/api/v1/workspaces/'+workspace.id+'/intel/reviews';
 await page.goto('/intelligence');
 await page.getByRole('combobox',{name:'Review language',exact:true}).selectOption('go');
 await page.getByLabel('Source code',{exact:true}).fill('package main');
 await page.getByLabel('Review context',{exact:true}).fill('Review error handling without executing source');
 await page.getByRole('button',{name:'Submit review',exact:true}).click();
 await expect(page.getByText('Job status: completed',{exact:true})).toBeVisible();
 await expect(page.getByText('No observations were returned by this provider.',{exact:false})).toBeVisible();
 const reviews=await (await page.request.get(root,{headers})).json();
 expect(reviews).toHaveLength(1);
 const review=await (await page.request.get(root+'/'+reviews[0].id,{headers})).json();
 expect(review.language).toBe('go');
 expect(review.context).toBe('Review error handling without executing source');
 expect(review.code).toBe('package main');
 expect(review.provider).toBe('demo');
});
