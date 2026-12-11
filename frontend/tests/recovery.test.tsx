import {afterEach,expect,test,vi} from 'vitest';
import {cleanup,render,screen} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {MemoryRouter} from 'react-router-dom';
import {Recovery} from '../src/Recovery';
import {AppearanceProvider} from '../src/Appearance';
afterEach(()=>{cleanup();vi.unstubAllGlobals()});
test('recovery gives a generic confirmation and never displays a secret',async()=>{
 const fetch=vi.fn().mockResolvedValue({ok:true,status:202,json:async()=>({})});
 vi.stubGlobal('fetch',fetch);
 render(<MemoryRouter initialEntries={['/forgot-password']}><AppearanceProvider><Recovery/></AppearanceProvider></MemoryRouter>);
 const user=userEvent.setup();
 await user.type(screen.getByLabelText('Email'),'someone@example.org');
 await user.click(screen.getByRole('button',{name:'Send recovery instructions'}));
 expect((await screen.findByRole('status')).textContent).toContain('If this address belongs');
 expect(fetch.mock.calls[0][0]).toBe('/api/v1/auth/password/forgot');
});
test('expired reset token preserves form values and displays safe API error',async()=>{
 vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:false,status:400,json:async()=>({detail:'Token invalid or expired'})}));
 render(<MemoryRouter initialEntries={['/reset-password']}><AppearanceProvider><Recovery/></AppearanceProvider></MemoryRouter>);
 const user=userEvent.setup();
 await user.type(screen.getByLabelText('One-time token'),'expired-synthetic-token');
 await user.type(screen.getByLabelText('New password'),'a long new password');
 await user.click(screen.getByRole('button',{name:'Reset password'}));
 expect((await screen.findByRole('alert')).textContent).toContain('Token invalid or expired');
 expect((screen.getByLabelText('New password') as HTMLInputElement).value).toBe('a long new password');
});
