import {afterEach,expect,test,vi} from 'vitest';
import {cleanup,render,screen} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {SafeMarkdown} from '../src/KnowledgeAssistant';

test('assistant output treats model links as plain text',()=>{
 const {container}=render(<SafeMarkdown body={'[1](https://untrusted.example/path)'} allowLinks={false}/>);
 expect(container.querySelector('a')).toBeNull();
 expect(container.textContent).toContain('1');
});
afterEach(cleanup);
test('renders code and blocks executable HTML, unsafe URLs and remote images',()=>{
 const {container}=render(<SafeMarkdown body={'# Decision\n\n<script>alert(1)</script>\n\n[unsafe](javascript:alert%281%29)\n\n![tracking](https://example.org/pixel)\n\n`safe_code()`'}/>);
 expect(screen.getByRole('heading',{name:'Decision'})).toBeTruthy();
 expect(container.querySelector('script')).toBeNull();
 expect(container.querySelector('img')).toBeNull();
 expect(container.querySelector('a')?.getAttribute('href')??'').not.toContain('javascript:');
 expect(screen.getByText('safe_code()')).toBeTruthy();
});

test('fenced code identifies its language and supports copy and expansion',async()=>{
 const original=Object.getOwnPropertyDescriptor(window.navigator,'clipboard');
 const globalOriginal=Object.getOwnPropertyDescriptor(globalThis.navigator,'clipboard');
 const writeText=vi.fn().mockResolvedValue(undefined);
 const user=userEvent.setup();
 Object.defineProperty(window.navigator,'clipboard',{configurable:true,value:{writeText}});
 Object.defineProperty(globalThis.navigator,'clipboard',{configurable:true,value:{writeText}});
 try {
  expect(window.navigator.clipboard.writeText).toBe(writeText);
  const {container}=render(<SafeMarkdown body={'```typescript\nconst answer = 42;\n```'}/>);
  const code=container.querySelector('pre');
  expect(screen.getByText('typescript')).toBeTruthy();
  expect(code?.classList.contains('assistant-code-expanded')).toBe(false);
  await user.click(screen.getByRole('button',{name:'Expand code'}));
  expect(code?.classList.contains('assistant-code-expanded')).toBe(true);
  await user.click(screen.getByRole('button',{name:'Copy code'}));
  expect(screen.getByText('Copied')).toBeTruthy();
  expect(writeText).toHaveBeenCalledWith(expect.stringContaining('const answer = 42;'));
  expect(screen.getByRole('button',{name:'Copied code'})).toBeTruthy();
 } finally {
  if(original) Object.defineProperty(window.navigator,'clipboard',original);
  else Reflect.deleteProperty(window.navigator,'clipboard');
  if(globalOriginal) Object.defineProperty(globalThis.navigator,'clipboard',globalOriginal);
  else Reflect.deleteProperty(globalThis.navigator,'clipboard');
 }
});
