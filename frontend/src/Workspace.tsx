import {useQuery,useQueryClient} from '@tanstack/react-query';
import {ArrowRight,Plus} from 'lucide-react';
import {request,json,type Session,type Workspace} from './api';
import {Heading,Form,field,Loading,ErrorNotice} from './ui';
import {MemberControls} from './MemberControls';
import {AccountSecurity} from './AccountSecurity';
export type Context={workspace:Workspace;session:Session};
export type Member={id:string;name:string;email:string;role:string};
export function base(workspace:Workspace){return '/workspaces/'+workspace.id}
export function useRead<T>(path:string,session:Session){return useQuery({queryKey:[session.user.id,path],queryFn:({signal})=>request<T>(path,{signal},session.access_token)})}
export function useWrite(session:Session){const cache=useQueryClient();return async function(path:string,method:string,data?:unknown){await request(path,json(method,data),session.access_token);await cache.invalidateQueries({queryKey:[session.user.id]})}}
export function Onboarding({session,workspaces,onSwitch}:{session:Session;workspaces:Workspace[];onSwitch:(id:string)=>void}){const cache=useQueryClient();
const create=async(data:FormData)=>{const created=await request<Workspace>('/workspaces',json('POST',{name:field(data,'name')}),session.access_token);await cache.invalidateQueries({queryKey:[session.user.id]});onSwitch(created.id)};
return <section className={workspaces.length?'workspace-management':'first-workspace'}>
<Heading section={workspaces.length?'Workspace settings':'Your first workspace'} title={workspaces.length?'Your workspaces':'Bring your work together'}>
{workspaces.length>0&&<button className="primary" onClick={()=>document.getElementById('create-workspace')?.scrollIntoView({behavior:'smooth',block:'center'})}><Plus size={16}/>New workspace</button>}
</Heading>
{workspaces.length===0&&<p className="setup-intro">Start with a shared space for your projects, issues and conversations. You can invite your team whenever you’re ready.</p>}
<div className="workspace-manage-grid">
<div className="workspace-list">{workspaces.length>0&&<div className="panel"><h2>Available workspaces</h2>{workspaces.map(w=><div className="row" key={w.id}><div><b>{w.name}</b><small>{w.role} · shared projects and activity</small></div><button onClick={()=>onSwitch(w.id)}>Open <ArrowRight size={15}/></button></div>)}</div>}
<div className="panel" id="create-workspace"><h2>{workspaces.length?'Create another workspace':'Create your workspace'}</h2><p>{workspaces.length?'Give a new team or initiative its own private workspace.':'You’ll be the owner and can add projects, tasks and teammates next.'}</p><Form submit="Create workspace" onSave={create}><label>Workspace name<input name="name" required maxLength={100} placeholder="e.g. Product engineering"/></label></Form></div>
<Invites session={session}/></div>
{workspaces.length===0&&<aside className="workspace-preview panel"><span className="eyebrow">Your setup path</span><h2>A calm start, with room to grow</h2><ol><li><span>01</span><div><b>Create a workspace</b><small>Give your team a home</small></div></li><li><span>02</span><div><b>Plan a project</b><small>Keep goals and issues together</small></div></li><li><span>03</span><div><b>Invite your team</b><small>Collaboration stays in your control</small></div></li></ol><p>Guided setup is optional and can be resumed from your overview.</p></aside>}
</div>
</section>}
type Invite={id:string;name:string;role:string};
function Invites({session}:{session:Session}){const q=useRead<Invite[]>('/invitations',session),write=useWrite(session);return <div className="panel slim"><h2>My invitations</h2>{q.isPending?<Loading/>:q.error?<ErrorNotice error={q.error} retry={q.refetch}/>:q.data.length?q.data.map(i=><Form key={i.id} className="inline" submit="Accept" onSave={()=>write('/invitations/'+i.id+'/accept','POST')}><span>{i.name} · {i.role}</span></Form>):<p>No pending invitations.</p>}</div>}
export function Team({workspace,session}:Context){const q=useRead<Member[]>(base(workspace)+'/members',session),write=useWrite(session);const canInvite=['owner','admin'].includes(workspace.role);
return <><Heading section="Workspace settings" title="Team members"/><div className="panel"><h2>People</h2>{q.isPending?<Loading/>:q.error?<ErrorNotice error={q.error} retry={q.refetch}/>:q.data.map(member=><div className="row" key={member.id}><div><b>{member.name}</b><small>{member.email}</small></div><span className="pill">{member.role}</span><MemberControls {...{workspace,session,member}}/></div>)}</div>{canInvite&&<div className="panel"><h2>Invite a member</h2><Form submit="Send invitation" className="inline" onSave={d=>write(base(workspace)+'/invitations','POST',{email:field(d,'email'),role:field(d,'role')})}><label>Email<input type="email" name="email" required/></label><label>Role<select name="role" defaultValue="developer">{(workspace.role==='owner'?['admin','developer','qa','viewer']:['developer','qa','viewer']).map(r=><option key={r}>{r}</option>)}</select></label></Form></div>}</>}
export function Account({session}:{session:Session}){const write=useWrite(session);const q=useRead<Session['user']>('/auth/me',session);return <><Heading section="Personal settings" title="My profile"/><div className="panel slim">{q.isPending?<Loading/>:q.error?<ErrorNotice error={q.error} retry={q.refetch}/>:<Form submit="Save profile" reset={false} onSave={d=>write('/auth/me','PATCH',{name:field(d,'name')})}><label>Email<input disabled value={q.data.email}/></label><label>Name<input required name="name" defaultValue={q.data.name}/></label></Form>}</div><AccountSecurity session={session}/></>}
