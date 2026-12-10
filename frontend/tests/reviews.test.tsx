import {afterEach,expect,test,vi} from 'vitest';
import {cleanup,render,screen} from '@testing-library/react';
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
 await user.click(await screen.findByRole('button',{name:'Retry review'}));
 expect(await screen.findByRole('button',{name:'Cancel review'})).toBeTruthy();
 const call=vi.mocked(request).mock.calls.find(([path])=>path.endsWith('/retry'));
 expect(JSON.parse(String(call?.[1]?.body))).toEqual({version:4});
 client.clear();
});
