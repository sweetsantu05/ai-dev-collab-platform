import {createRoot} from 'react-dom/client';
import {BrowserRouter} from 'react-router-dom';
import {QueryClient,QueryClientProvider} from '@tanstack/react-query';
import {App,Boundary} from './App';
import './style.css';
import {AppearanceProvider} from './Appearance';
const client=new QueryClient({defaultOptions:{queries:{retry:false,staleTime:15_000}}});
createRoot(document.getElementById('root')!).render(<Boundary><BrowserRouter><QueryClientProvider client={client}><AppearanceProvider><App/></AppearanceProvider></QueryClientProvider></BrowserRouter></Boundary>);
