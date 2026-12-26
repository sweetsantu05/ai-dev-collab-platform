import {afterEach,expect,test,vi} from 'vitest';
import {cleanup,render,screen,waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {QueryClient,QueryClientProvider} from '@tanstack/react-query';
import {MemoryRouter} from 'react-router-dom';
import {IntelPanel} from '../src/IntelPanel';
import {request} from '../src/api';
vi.mock('../src/api',async original=>({...await original<typeof import('../src/api')>(),request:vi.fn()}));
afterEach(()=>{cleanup();vi.clearAllMocks()});
test('failed review can retry and transitions to a cancellable queued job',async()=>{
 let status='failed';
 vi.mocked(request).mockImplementation(async(path,options)=>{
  if(path.includes('/assistant/requests'))return [] as never;
  if(path.endsWith('/projects'))return [] as never;
  if(path.endsWith('/tools'))return {can_draft:true} as never;
  if(path.endsWith('/conversations'))return [] as never;
  if(path.endsWith('/capabilities'))return {provider:'demo',model:'local rules',retrieval:'keyword'} as never;
  if(path.endsWith('/retry')){status='queued';return {status} as never}
  if(path.endsWith('/reviews'))return [{id:'r1',provider:'demo',status}] as never;
  return {version:4,status,findings:[],error:status==='failed'?'Broker unavailable':null} as never;
 });
 const client=new QueryClient({defaultOptions:{queries:{retry:false}}});
 render(<QueryClientProvider client={client}><MemoryRouter><IntelPanel workspaceId="workspace" accessToken="test"/></MemoryRouter></QueryClientProvider>);
 const user=userEvent.setup();
 // The history query selects a review before its detail query can render.
 // Allow both async renders on a loaded worker without changing the outcome.
 await user.click(await screen.findByRole('button',{name:'Retry review'},{timeout:5000}));
 expect(await screen.findByRole('button',{name:'Cancel review'})).toBeTruthy();
 const call=vi.mocked(request).mock.calls.find(([path])=>path.endsWith('/retry'));
 expect(JSON.parse(String(call?.[1]?.body))).toEqual({version:4,allow_external:false});
 client.clear();
});


test('review sends language context consent and reuses unchanged submission identity after failure',async()=>{
 const submissions:Record<string,unknown>[]=[];
 vi.mocked(request).mockImplementation(async(path,options)=>{
  if(path.endsWith('/capabilities'))return {provider:'openai',model:'fixture-model',retrieval:'keyword'} as never;
  if(path.endsWith('/tools'))return {can_draft:true} as never;
  if(path.endsWith('/reviews')&&options?.method==='POST'){
   submissions.push(JSON.parse(String(options.body)));
   if(submissions.length===1)throw new Error('Synthetic connection lost');
   return {id:'saved'} as never;
  }
  return [] as never;
 });
 const client=new QueryClient({defaultOptions:{queries:{retry:false}}});
 render(<QueryClientProvider client={client}><MemoryRouter><IntelPanel workspaceId="workspace" accessToken="test"/></MemoryRouter></QueryClientProvider>);
 const user=userEvent.setup();
 await user.selectOptions(screen.getByLabelText('Review language'),'go');
 await user.type(screen.getByLabelText('Source code'),'package main');
 await user.type(screen.getByLabelText('Review context'),'Review error handling');
 await user.click(screen.getByLabelText('Allow this source and context to be sent to the configured external review provider'));
 await user.click(screen.getByRole('button',{name:'Submit review'}));
 expect((await screen.findByRole('alert')).textContent).toContain('Synthetic connection lost');
 await user.click(screen.getByRole('button',{name:'Submit review'}));
 await waitFor(()=>expect(submissions).toHaveLength(2));
 expect(await screen.findByText('Configured OpenAI provider')).toBeTruthy();
 expect(submissions[0]).toMatchObject({language:'go',code:'package main',context:'Review error handling',allow_external:true});
 expect(submissions[1].submission_key).toBe(submissions[0].submission_key);
 client.clear();
});
