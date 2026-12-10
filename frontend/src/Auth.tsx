import {Link,useLocation,useNavigate} from 'react-router-dom';
import {ArrowUpRight,GitPullRequest,Workflow,SquareKanban,MessagesSquare} from 'lucide-react';
import {Brand,Form,field} from './ui';
import {json,request,type Session} from './api';
export function Auth({onSession}:{onSession:(s:Session)=>void}){
  const path=useLocation().pathname,nav=useNavigate();const signup=path==='/register',login=path==='/login';
  const form=signup||login;
  return <main className="public"><header><Link to="/" aria-label="DevCollab home"><Brand/></Link><Link className="ghost" to={signup?'/login':'/register'}>{signup?'Sign in':'Create account'} <ArrowUpRight size={16}/></Link></header>
  <div className="welcome"><section><span className="eyebrow"><span className="led"/> Developer collaboration</span><h1>{form?(signup?'Create your workspace account.':'Welcome back.'):'Build together. Ship smarter.'}</h1>
  <p>{form?'Use your DevCollab account to access your team’s engineering workspace.':'Plan engineering work, discuss changes, and review code in one shared workspace.'}</p>
  {form?<Form key={path} submit={signup?'Create account':'Sign in'} onSave={async data=>{const session=await request<Session>(signup?'/auth/register':'/auth/login',json('POST',{email:field(data,'email'),password:String(data.get('password')),...(signup?{name:field(data,'name')}:{})}));onSession(session);nav('/overview',{replace:true})}}>
    {signup&&<label>Name<input name="name" autoComplete="name" required maxLength={80}/></label>}
    <label>Email<input name="email" type="email" autoComplete="email" required/></label>
    <label>Password<input type="password" autoComplete={signup?'new-password':'current-password'} name="password" minLength={signup?12:1} required/></label>
    </Form>:<div className="actions"><Link className="primary" to="/register">Get started <ArrowUpRight size={16}/></Link><Link className="ghost" to="/login">Sign in</Link></div>}
  {login&&<p><Link to="/forgot-password">Forgot password?</Link> · <Link to="/verify-email">Verify email</Link></p>}{form&&<p><Link to={signup?'/login':'/register'}>{signup?'Already registered? Sign in':'New to DevCollab? Create an account'}</Link></p>}</section>
  <aside className="workflow"><Workflow size={38}/><h2>Engineering workspace</h2><div><SquareKanban/> Plan projects and issues</div><div><GitPullRequest/> Review code together</div><div><MessagesSquare/> Collaborate with your team</div></aside></div></main>
}
