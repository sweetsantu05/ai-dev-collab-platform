import {test,expect,type WebSocketRoute} from '@playwright/test';
import {randomUUID} from 'node:crypto';
import {syntheticMailToken} from './mail';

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
  const token=await syntheticMailToken(email,'verify');
  expect(token).toBeTruthy();
  expect((await recipient.request.post('/api/v1/auth/verify',{data:{token}})).status()).toBe(204);
  expect((await recipient.request.post('/api/v1/invitations/'+invitation.id+'/accept',{headers:bh})).status()).toBe(200);
  expect((await owner.request.post(root+'/channels',{headers:ah,data:{name:'engineering'}})).status()).toBe(201);
  let liveRoute: WebSocketRoute | undefined;
  await recipient.routeWebSocket('**/channels/*/live', route => {
   liveRoute=route; route.connectToServer();
  });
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
  // Persist while the recipient cannot receive any frames, then require SQL
  // catch-up after reconnect. No extra users or relaxed registration limits.
  await recipient.setOffline(true);
  liveRoute!.close({code:1012,reason:'Synthetic transport interruption'});
  await expect(second.getByRole('status').filter({hasText:'Reconnecting'})).toBeVisible();
  await first.getByLabel('Message',{exact:true}).fill('Persisted during disconnect');
  await first.getByRole('button',{name:'Send message'}).click();
  await expect(first.getByText('Persisted during disconnect',{exact:true})).toBeVisible();
  await recipient.setOffline(false);
  await expect(second.getByRole('status').filter({hasText:'Connected'})).toBeVisible();
  await expect(second.getByText('Persisted during disconnect',{exact:true})).toHaveCount(1);
  // Session revocation must terminate an already-authorized socket too.
  expect((await recipient.request.post('/api/v1/auth/logout',{headers:{'X-Requested-With':'DevCollab'}})).status()).toBe(204);
  await expect(second.getByRole('status').filter({hasText:'Session expired or access revoked'})).toBeVisible();
 } finally {
  await owner.close();await recipient.close();
 }
});
