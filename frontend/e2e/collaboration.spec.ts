import {test,expect} from '@playwright/test';
import {randomUUID} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {readdir,readFile} from 'node:fs/promises';
import {join} from 'node:path';

test('two authorized browsers exchange persistent messages and notification state',async({browser,baseURL})=>{
 const mail=process.env.TEST_MAIL_CAPTURE_DIR;
 const dockerMail=process.env.TEST_MAIL_CAPTURE_DOCKER==='1';
 test.skip(!mail&&!dockerMail,'Requires isolated development mail capture');
 const owner=await browser.newContext({baseURL});
 const recipient=await browser.newContext({baseURL});
 try {
  const email='recipient-'+randomUUID()+'@example.org';
  const a=await (await owner.request.post('/api/v1/auth/register',{data:{name:'Owner live',email:'owner-'+randomUUID()+'@example.org',password:randomUUID()}})).json();
  const b=await (await recipient.request.post('/api/v1/auth/register',{data:{name:'Recipient live',email,password:randomUUID()}})).json();
  const ah={Authorization:'Bearer '+a.access_token},bh={Authorization:'Bearer '+b.access_token};
  const workspace=await (await owner.request.post('/api/v1/workspaces',{headers:ah,data:{name:'Live collaboration'}})).json();
  const root='/api/v1/workspaces/'+workspace.id;
  const invitation=await (await owner.request.post(root+'/invitations',{headers:ah,data:{email,role:'developer'}})).json();
  // Read only this synthetic account's local mail. Never print the one-time token.
  let token='';
  if(mail){
   for(const file of await readdir(mail)){
    if(!file.endsWith('.json'))continue;
    const entry=JSON.parse(await readFile(join(mail,file),'utf8'));
    if(entry.to===email&&entry.purpose==='verify')token=entry.token;
   }
  }else{
   const reader="import os,sys,json;from pathlib import Path;entries=[json.loads(p.read_text()) for p in Path(os.environ['MAIL_CAPTURE_DIR']).glob('*.json')];print(next(e['token'] for e in entries if e['to']==sys.argv[1] and e['purpose']=='verify'))";
   token=execFileSync('docker',['compose','--project-name',process.env.TEST_COMPOSE_PROJECT??'devcollab','exec','-T','backend','python','-c',reader,email],{encoding:'utf8'}).trim();
  }
  expect(token).toBeTruthy();
  expect((await recipient.request.post('/api/v1/auth/verify',{data:{token}})).status()).toBe(204);
  expect((await recipient.request.post('/api/v1/invitations/'+invitation.id+'/accept',{headers:bh})).status()).toBe(200);
  expect((await owner.request.post(root+'/channels',{headers:ah,data:{name:'engineering'}})).status()).toBe(201);
  const first=await owner.newPage(),second=await recipient.newPage();
  await first.goto('/collaboration');await second.goto('/collaboration');
  await expect(first.getByRole('status').filter({hasText:'Connected'})).toContainText('Owner live');
  await expect(second.getByRole('status').filter({hasText:'Connected'})).toContainText('Recipient live');
  await first.getByLabel('Message',{exact:true}).fill('Ready for review');
  await first.locator('select[name=mention]').selectOption(b.user.id);
  await first.getByRole('button',{name:'Send message'}).click();
  await expect(second.getByText('Ready for review',{exact:true})).toBeVisible();
  await expect(second.getByRole('heading',{name:/Notifications/})).toContainText('1 unread');
  await second.getByRole('button',{name:'Mark all read'}).click();
  await expect(second.getByRole('heading',{name:/Notifications/})).toContainText('0 unread');
  await second.reload();
  await expect(second.getByText('Ready for review',{exact:true})).toBeVisible();
  await expect(second.getByRole('heading',{name:/Notifications/})).toContainText('0 unread');
  await second.getByLabel('Message',{exact:true}).fill('Review received');
  await second.getByRole('button',{name:'Send message'}).click();
  await expect(first.getByText('Review received',{exact:true})).toBeVisible();
 } finally {
  await owner.close();await recipient.close();
 }
});
