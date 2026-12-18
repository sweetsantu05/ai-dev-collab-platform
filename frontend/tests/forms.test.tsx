import { afterEach, expect, test, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Form } from '../src/ui';
afterEach(cleanup);
test('a failed save preserves entered content and offers a safe retry', async()=>{
 const save=vi.fn().mockRejectedValueOnce(new Error('Service unavailable')).mockResolvedValue(undefined);
 render(<Form onSave={save} submit="Save"><label>Title<input name="title" required/></label></Form>);
 const user=userEvent.setup();
 await user.type(screen.getByLabelText('Title'),'Release checklist');
 await user.click(screen.getByRole('button',{name:'Save'}));
 expect(await screen.findByRole('alert')).toBeTruthy();
 expect((screen.getByLabelText('Title') as HTMLInputElement).value).toBe('Release checklist');
 await user.click(screen.getByRole('button',{name:'Save'}));
 expect(await screen.findByRole('status')).toBeTruthy();
 expect(save).toHaveBeenCalledTimes(2);
});
