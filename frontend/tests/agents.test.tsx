import {afterEach,expect,test,vi} from 'vitest';
import {cleanup,render,screen,waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {QueryClient,QueryClientProvider} from '@tanstack/react-query';
import {MemoryRouter} from 'react-router-dom';
import {ToolsPanel} from '../src/ToolsPanel';
import {request} from '../src/api';

vi.mock('../src/api',async original=>({...await original<typeof import('../src/api')>(),request:vi.fn()}));
afterEach(()=>{cleanup();vi.clearAllMocks()});

test('one step agent sends selected context and displays authorized sources',async()=>{
 let payload:Record<string,unknown>|null=null;
 vi.mocked(request).mockImplementation(async(path,options)=>{
  if(path.endsWith('/tools'))return {can_draft:false} as never;
  if(path.endsWith('/projects'))return [{id:'project-1',name:'Release',status:'active'}] as never;
  if(path.endsWith('/agents/invoke')){
   payload=JSON.parse(String(options?.body));
   return {provider:'demo',tool:'search_sources',result:{sources:[{id:'doc-1',title:'Release guide'}]}} as never;
  }
  throw new Error('Unexpected request');
 });
 const client=new QueryClient({defaultOptions:{queries:{retry:false}}});
 render(<QueryClientProvider client={client}><MemoryRouter><ToolsPanel path="/workspaces/w1/intel" token="fixture"/></MemoryRouter></QueryClientProvider>);
 const user=userEvent.setup();
 await user.click(screen.getByText('Controlled issue drafting tool'));
 await user.type(await screen.findByRole('textbox',{name:'Task'}),'deployment guidance');
 await user.selectOptions(screen.getByLabelText('Project context'),'project-1');
 await user.click(screen.getByRole('button',{name:'Run one controlled tool'}));
 await waitFor(()=>expect(payload).toMatchObject({task:'deployment guidance',project_id:'project-1',allow_external:false}));
 expect(await screen.findByText('Release guide')).toBeTruthy();
 expect((screen.getByLabelText('Project context') as HTMLSelectElement).value).toBe('project-1');
 expect(await screen.findByText('Tool result ready.')).toBeTruthy();
 client.clear();
});
