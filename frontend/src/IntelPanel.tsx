import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {request,json} from './api';
export function IntelPanel({workspaceId,accessToken}:{workspaceId:string;accessToken:string}){
 const path='/workspaces/'+workspaceId+'/intel',cache=useQueryClient();
 const [code,setCode]=useState('');
 const reviews=useQuery({queryKey:[path,'reviews'],queryFn:()=>request<{id:string;status:string;provider:string}[]>(path+'/reviews',{},accessToken),refetchInterval:3000});
 const submit=useMutation({mutationFn:()=>request(path+'/reviews',json('POST',{language:'python',code,submission_key:crypto.randomUUID()}),accessToken),onSuccess:()=>cache.invalidateQueries({queryKey:[path,'reviews']})});
 return <section><h1>AI code reviews</h1><p>Demo provider produces deterministic observations. Submitted code is never executed.</p><form onSubmit={e=>{e.preventDefault();submit.mutate()}}><label>Python source<textarea required maxLength={30000} value={code} onChange={e=>setCode(e.target.value)}/></label><button disabled={submit.isPending}>Submit review</button></form>{submit.error&&<p role="alert">{submit.error.message}</p>}{reviews.error&&<p role="alert">{reviews.error.message}</p>}{reviews.data?.map(r=><article key={r.id}><p>{r.provider} · {r.status}</p><Review path={path+'/reviews/'+r.id} token={accessToken}/></article>)}</section>
}
function Review({path,token}:{path:string;token:string}){
 const q=useQuery({queryKey:[path],queryFn:()=>request<{findings:unknown[]}>(path,{},token),refetchInterval:3000});
 return <pre style={{whiteSpace:'pre-wrap'}}>{q.error?q.error.message:JSON.stringify(q.data?.findings??[],null,2)}</pre>
}
