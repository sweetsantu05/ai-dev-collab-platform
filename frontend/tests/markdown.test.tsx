import {afterEach,expect,test} from 'vitest';
import {cleanup,render,screen} from '@testing-library/react';
import {SafeMarkdown} from '../src/KnowledgeAssistant';
afterEach(cleanup);
test('renders code and blocks executable HTML, unsafe URLs and remote images',()=>{
 const {container}=render(<SafeMarkdown body={'# Decision\n\n<script>alert(1)</script>\n\n[unsafe](javascript:alert%281%29)\n\n![tracking](https://example.org/pixel)\n\n`safe_code()`'}/>);
 expect(screen.getByRole('heading',{name:'Decision'})).toBeTruthy();
 expect(container.querySelector('script')).toBeNull();
 expect(container.querySelector('img')).toBeNull();
 expect(container.querySelector('a')?.getAttribute('href')??'').not.toContain('javascript:');
 expect(screen.getByText('safe_code()')).toBeTruthy();
});
