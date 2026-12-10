import {useState} from 'react';
import {Link,useLocation} from 'react-router-dom';
import {Form,field} from './ui';
import {json,request} from './api';

export function Recovery(){
 const path=useLocation().pathname;
 const forgot=path==='/forgot-password',verify=path==='/verify-email';
 const [done,setDone]=useState(false);
 const title=forgot?'Recover your account':verify?'Verify your email':'Set a new password';
 return <main className="public"><Link to="/">DevCollab AI</Link><section className="panel slim"><h1>{title}</h1>
 {done?<p role="status">{forgot?'If this address belongs to an account, recovery instructions have been sent.':verify?'Email verified. You can accept workspace invitations.':'Password updated. Sign in with your new password.'}</p>:
 <Form submit={forgot?'Send recovery instructions':verify?'Verify email':'Reset password'} onSave={async data=>{
 await request(forgot?'/auth/password/forgot':verify?'/auth/verify':'/auth/password/reset',json('POST',
 forgot?{email:field(data,'email')}:{token:field(data,'token'),...(!verify?{password:String(data.get('password'))}:{})}));
 setDone(true);
 }}>
 {forgot?<label>Email<input name="email" type="email" autoComplete="email" required/></label>:<label>One-time token<input name="token" required minLength={16} maxLength={128} autoComplete="off"/></label>}
 {!forgot&&!verify&&<label>New password<input name="password" type="password" required minLength={12} maxLength={256} autoComplete="new-password"/></label>}
 </Form>}
 <p><Link to="/login">Return to sign in</Link></p>{forgot&&<Link to="/reset-password">I have a recovery token</Link>}
 </section></main>
}
