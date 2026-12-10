import {useState,type FormEvent,type ReactNode} from 'react';
import {Layers3, LoaderCircle, AlertCircle} from 'lucide-react';
export function Brand(){return <span className="brand"><span className="brandmark"><Layers3 size={21}/></span> DevCollab <small>AI</small></span>}
export function Loading(){return <div className="loading" role="status"><LoaderCircle size={17}/> Loading…</div>}
export function ErrorNotice({error,retry}:{error:unknown;retry?:()=>void}){return <div className="notice" role="alert"><AlertCircle size={16}/>{error instanceof Error?error.message:'The request failed.'}{retry&&<button type="button" onClick={retry}>Retry</button>}</div>}
export function Form({onSave,children,submit,className='',reset=true}:{onSave:(data:FormData)=>Promise<void>;children:ReactNode;submit:string;className?:string;reset?:boolean}){
  const [busy,setBusy]=useState(false),[error,setError]=useState<unknown>(null),[success,setSuccess]=useState(false);
  async function save(event:FormEvent<HTMLFormElement>){event.preventDefault();if(busy)return;const form=event.currentTarget;
    setBusy(true);setError(null);setSuccess(false);
    try{await onSave(new FormData(form));if(reset)form.reset();setSuccess(true)}catch(e){setError(e)}finally{setBusy(false)}}
  return <form className={className} onSubmit={save} onChange={()=>setSuccess(false)}><fieldset disabled={busy}>{children}<button className="primary" type="submit">{busy?'Saving…':submit}</button></fieldset>{error!=null&&<ErrorNotice error={error}/>} {success&&<small role="status">Saved.</small>}</form>
}
export function field(data:FormData,name:string){return String(data.get(name)??'').trim()}
export function Heading({section,title,children}:{section:string;title:string;children?:ReactNode}){return <header className="page-head"><div><small className="eyebrow">{section}</small><h1>{title}</h1></div>{children}</header>}
