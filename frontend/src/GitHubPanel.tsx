import { useEffect, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { request, json } from './api'

interface Repo {
  id: string; slug: string; mode: 'fixture' | 'public'; branch: string; description: string
  synced_at: string; branches: string[]; commits: { sha: string; title: string }[]
  pulls: { number: number; title: string; state: string }[]
}
interface Detail { title: string; files: { path: string; patch: string }[] }
export function GitHubPanel({workspaceId, accessToken}: {workspaceId: string; accessToken: string}) {
  const base = '/workspaces/' + workspaceId + '/github'
  const cache = useQueryClient()
  const key = ['github',workspaceId,accessToken]
  const [mode,setMode] = useState<'fixture'|'public'>('fixture')
  const [slug,setSlug] = useState('')
  const [selected,setSelected] = useState<{id:string;number:number}|null>(null)
  useEffect(()=>{setSelected(null)},[workspaceId])
  const repos = useQuery({queryKey:key, queryFn:({signal})=>request<Repo[]>(base,{signal},accessToken)})
  const change = useMutation({mutationFn:({path,options}:{path:string;options:RequestInit})=>
    request(base+path, options,accessToken), onSuccess:async()=>{setSelected(null);await cache.invalidateQueries({queryKey:key})}})
  const detail = useQuery({queryKey:[...key,selected], enabled:!!selected && !!repos.data?.some(r=>r.id===selected.id),
    queryFn:({signal})=>request<Detail>(base+'/'+selected!.id+'/pulls/'+selected!.number,{signal},accessToken)})
  return <section aria-label="Repository browser"><h1>Repository browser</h1>
    <form onSubmit={e=>{e.preventDefault();change.mutate({path:'', options:json('POST',{mode,slug:mode==='fixture'?'example/compass':slug})})}}>
      <label>Repository source <select value={mode} onChange={e=>setMode(e.target.value as typeof mode)}>
        <option value="fixture">Synthetic example</option><option value="public">Public GitHub repository</option></select></label>
      {mode==='public' && <label>Owner/repository <input required maxLength={140} value={slug} onChange={e=>setSlug(e.target.value)} /></label>}
      <button disabled={change.isPending}>Connect repository</button></form>
    {change.error && <p role="alert">{change.error.message}</p>}
    {repos.isLoading && <p role="status">Loading repositories…</p>}
    {repos.error && <p role="alert">{repos.error.message} <button onClick={()=>repos.refetch()}>Retry</button></p>}
    {repos.data?.length===0 && <p>No repositories connected.</p>}
    {repos.data?.map(repo=><article key={repo.id}><h2>{repo.slug}</h2><p>{repo.mode==='fixture'?'Synthetic example':'Public GitHub'} · {repo.branch}</p>
      <p>{repo.description}</p><button disabled={change.isPending} onClick={()=>change.mutate({path:'/'+repo.id+'/sync',options:json('POST')})}>Sync</button>{' '}
      <button disabled={change.isPending} onClick={()=>{if(window.confirm('Disconnect '+repo.slug+'?'))change.mutate({path:'/'+repo.id,options:json('DELETE')})}}>Disconnect</button>
      <details><summary>Branches ({repo.branches.length})</summary><ul>{repo.branches.map(b=><li key={b}>{b}</li>)}</ul></details>
      <details><summary>Recent commits ({repo.commits.length})</summary><ul>{repo.commits.map(c=><li key={c.sha}><code>{c.sha.slice(0,7)}</code> {c.title}</li>)}</ul></details>
      <h3>Pull requests</h3>{!repo.pulls.length && <p>No recent pull requests.</p>}
      {repo.pulls.map(p=><button key={p.number} onClick={()=>setSelected({id:repo.id,number:p.number})}>#{p.number} {p.title} ({p.state})</button>)}
      {selected?.id===repo.id && <div>{detail.isLoading && <p>Loading changes…</p>}{detail.error && <p role="alert">{detail.error.message}</p>}{detail.data?.files.map(f=><details key={f.path} open><summary>{f.path}</summary><pre style={{overflowX:'auto'}}>{f.patch || 'Diff unavailable'}</pre></details>)}</div>}
    </article>)}
  </section>
}
