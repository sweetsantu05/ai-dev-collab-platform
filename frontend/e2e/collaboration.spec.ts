import {test,expect,type WebSocketRoute} from '@playwright/test';
import {randomUUID} from 'node:crypto';
import {syntheticMailToken} from './mail';
import AxeBuilder from '@axe-core/playwright';

test('two authorized browsers exchange persistent messages and notification state',async({browser,baseURL})=>{
 const mail=process.env.TEST_MAIL_CAPTURE_DIR;
 const dockerMail=process.env.TEST_MAIL_CAPTURE_DOCKER==='1';
 test.skip(!mail&&!dockerMail,'Requires isolated development mail capture');
 // This two browser, socket reconnect and access revocation workflow takes
 // about 43 seconds locally. Keep the assertions and retries unchanged while
 // leaving headroom for loaded CI workers and service startup variance.
 test.setTimeout(90_000);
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
  const invitePage=await recipient.newPage();
  await invitePage.goto('/workspaces');
  await invitePage.getByRole('button',{name:'Notifications',exact:true}).click();
  await expect(invitePage.getByRole('region',{name:'Workspace invitations'})).toContainText('Live collaboration');
  await invitePage.getByRole('link',{name:'View invitations'}).click();
  await expect(invitePage).toHaveURL(/workspaces#invitations$/);
  await invitePage.close();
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
  expect((await new AxeBuilder({page:second}).include('.discussions').analyze()).violations).toEqual([]);
  await second.screenshot({path:'/tmp/devcollab-collaboration-light.png'});
  await second.getByRole('button',{name:'Switch to dark theme',exact:true}).click();
  await second.setViewportSize({width:390,height:844});
  expect(await second.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect((await new AxeBuilder({page:second}).include('.discussions').analyze()).violations).toEqual([]);
  await second.locator('.message-composer').evaluate(item=>item.scrollIntoView({block:'center'}));
  const composerBounds=await second.locator('.message-composer').boundingBox();
  const dockBounds=await second.locator('.mobile-dock').boundingBox();
  expect(composerBounds&&dockBounds&&composerBounds.y+composerBounds.height<dockBounds.y).toBeTruthy();
  await second.screenshot({path:'/tmp/devcollab-collaboration-dark-mobile.png'});
  await second.setViewportSize({width:1280,height:900});
  await second.getByRole('button',{name:'Switch to light theme',exact:true}).click();
  await expect(second.getByRole('heading',{name:/Notifications/})).toContainText('1 unread');
  const opacityOnOpen=second.locator('#notification-menu').evaluate(panel=>new Promise<number>(resolve=>{
   panel.addEventListener('toggle',()=>resolve(Number(getComputedStyle(panel).opacity)),{once:true});
  }));
  await second.getByRole('button',{name:'Notifications',exact:true}).click();
  expect(await opacityOnOpen).toBe(1);
  const notificationCenter=second.getByRole('region',{name:'Notification center'});
  await expect(notificationCenter.getByText('message created',{exact:true})).toBeVisible();
  await expect(notificationCenter.getByText('Posted in #engineering',{exact:true})).toBeVisible();
  expect((await new AxeBuilder({page:second}).include('.notification-popover').analyze()).violations).toEqual([]);
  await second.screenshot({path:'/tmp/devcollab-notification-center-with-event.png'});
  await notificationCenter.getByRole('link',{name:'Open related conversation'}).click();
  await expect(second).toHaveURL(/\/collaboration\?channel=/);
  await expect(second.getByRole('heading',{name:'# engineering',exact:true})).toBeVisible();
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
  // Private membership protects REST, search and the already-connected socket.
  await first.getByText('New channel',{exact:true}).click();
  await first.getByLabel('Channel name',{exact:true}).fill('restricted');
  await first.getByLabel('Private channel (only explicitly granted workspace members)',{exact:true}).check();
  await first.getByRole('button',{name:'Create channel',exact:true}).click();
  await expect(first.getByRole('heading',{name:'# restricted · private',exact:true})).toBeVisible();
  await second.reload();
  await expect(second.getByRole('button',{name:'# restricted · private',exact:true})).toHaveCount(0);
  const privateChannel=(await (await owner.request.get(root+'/channels',{headers:ah})).json()).find((c:{name:string})=>c.name==='restricted');
  expect((await recipient.request.get(root+'/channels/'+privateChannel.id+'/messages',{headers:bh})).status()).toBe(404);
  await first.getByText('Private channel access',{exact:true}).click();
  await first.getByRole('combobox',{name:'Workspace member',exact:true}).selectOption(b.user.id);
  await first.getByRole('button',{name:'Grant channel access',exact:true}).click();
  await first.getByRole('combobox',{name:'New channel manager',exact:true}).selectOption(b.user.id);
  first.once('dialog',dialog=>dialog.accept());
  await first.getByRole('button',{name:'Transfer channel management',exact:true}).click();
  await expect(first.getByText('Recipient live · Manager',{exact:true})).toBeVisible();
  await second.reload();
  await second.getByRole('button',{name:'# restricted · private',exact:true}).click();
  await expect(second.getByRole('status').filter({hasText:'Connected'})).toBeVisible();
  await second.getByText('Private channel access',{exact:true}).click();
  await expect(second.getByText('Recipient live · Manager',{exact:true})).toBeVisible();
  await second.getByRole('combobox',{name:'New channel manager',exact:true}).selectOption(a.user.id);
  second.once('dialog',dialog=>dialog.accept());
  await second.getByRole('button',{name:'Transfer channel management',exact:true}).click();
  await expect(second.getByText('Owner live · Manager',{exact:true})).toBeVisible();
  await first.getByLabel('Message',{exact:true}).fill('Private browser fixture');
  await first.getByRole('button',{name:'Send message',exact:true}).click();
  await expect(second.getByText('Private browser fixture',{exact:true})).toBeVisible();
  await expect(second.getByRole('button',{name:'# restricted · private · 1 unread',exact:true})).toBeVisible();
  await second.getByRole('button',{name:'Mark displayed messages read',exact:true}).click();
  await expect(second.getByRole('button',{name:'# restricted · private',exact:true})).toBeVisible();
  await second.reload();
  await second.getByRole('button',{name:'# restricted · private',exact:true}).click();
  await expect(second.getByText('Private browser fixture',{exact:true})).toBeVisible();
  await expect(second.getByRole('button',{name:'# restricted · private · 1 unread',exact:true})).toHaveCount(0);
  first.once('dialog', dialog=>dialog.accept());
  const revokedResponse=first.waitForResponse(response=>response.url().endsWith('/channels/'+privateChannel.id+'/members/'+b.user.id)&&response.request().method()==='DELETE');
  await first.getByRole('button',{name:'Remove channel access for Recipient live',exact:true}).click();
  expect((await revokedResponse).status()).toBe(204);
  expect((await recipient.request.get(root+'/channels/'+privateChannel.id+'/messages',{headers:bh})).status()).toBe(404);
  await expect(second.getByRole('status').filter({hasText:'Session expired or access revoked'})).toBeVisible({timeout:15_000});
  await expect(second.getByRole('heading',{name:'Conversation unavailable'})).toBeVisible();
  await expect(second.getByText('Private browser fixture',{exact:true})).toHaveCount(0);
  await second.goto('/collaboration?channel='+privateChannel.id);
  await expect(second.getByRole('status').filter({hasText:'Session expired or access revoked'})).toBeVisible();
  await expect(second.getByRole('heading',{name:'Conversation unavailable'})).toBeVisible();
  await expect(second.getByRole('button',{name:'# restricted · private',exact:true})).toHaveCount(0);
  await expect(second.getByText('Private browser fixture',{exact:true})).toHaveCount(0);
  await second.getByRole('button',{name:'Switch to dark theme',exact:true}).click();
  await expect(second.locator('html')).toHaveAttribute('data-theme','dark');
  await second.setViewportSize({width:390,height:844});
  expect((await new AxeBuilder({page:second}).analyze()).violations).toEqual([]);
  expect(await second.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await second.screenshot({path:'/tmp/devcollab-private-channel-unavailable-dark.png'});
  expect((await recipient.request.get(root+'/search?q=Private%20browser',{headers:bh})).ok()).toBeTruthy();
  expect((await (await recipient.request.get(root+'/search?q=Private%20browser',{headers:bh})).json()).messages).toEqual([]);
  // Check a non-channel notice while the recipient is away from discussion.
  expect((await recipient.request.post(root+'/notifications/read',{headers:bh})).status()).toBe(200);
  await second.goto('/overview');
  await expect(second.locator('.notification-dot')).toHaveCount(0);
  const projectResponse=await owner.request.post(root+'/projects',{headers:ah,data:{name:'Notification project',key:'NOTICE'}});
  expect(projectResponse.status()).toBe(201);
  const project=await projectResponse.json();
  const issueResponse=await owner.request.post(root+'/projects/'+project.id+'/issues',{
   headers:ah,data:{title:'Review the deployment',assignee_id:b.user.id},
  });
  expect(issueResponse.status()).toBe(201);
  await expect(second.locator('.notification-dot')).toBeVisible({timeout:10_000});
  await second.getByRole('button',{name:'Notifications',exact:true}).click();
  await expect(notificationCenter.getByText('issue assigned',{exact:true})).toBeVisible();
  await notificationCenter.getByRole('link',{name:'Open issue',exact:true}).click();
  await expect(second.getByRole('dialog',{name:'Issue details'})).toBeVisible();
  await second.getByRole('button',{name:'Subscribe to issue',exact:true}).click();
  await expect(second.getByRole('button',{name:'Unsubscribe from issue',exact:true})).toBeVisible();
  // Reconnect to a public channel, then revoke the whole session.
  await second.goto('/collaboration');
  await expect(second.getByRole('status').filter({hasText:'Connected'})).toBeVisible({timeout:15_000});
  // Session revocation must terminate an already-authorized socket too.
  expect((await recipient.request.post('/api/v1/auth/logout',{headers:{'X-Requested-With':'DevCollab'}})).status()).toBe(204);
  // A concurrently refreshed authenticated header may terminate the whole
  // session before the socket policy status renders. Both states must deny use.
  expect((await recipient.request.get(root+'/channels',{headers:bh})).status()).toBe(401);
  await expect(second.getByRole('status').filter({hasText:/Session expired or access revoked|Your session ended/})).toBeVisible();
 } finally {
  await Promise.allSettled([owner.close(),recipient.close()]);
 }
});
