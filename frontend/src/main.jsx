import { lazy, Suspense } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Route, Routes } from 'react-router';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import ui from '../../config/ui.json';
import { Spinner, ToastProvider } from './components/Feedback.jsx';
import { applyStoredTheme } from './components/ThemeToggle.jsx';
import { ChatPage } from './chat/ChatPage.jsx';
import './styles/base.css';

// The dashboard (charts, tables) loads only when someone opens /observability, keeping the chat bundle small.
const ObsApp = lazy(() => import('./obs/ObsApp.jsx').then(module => ({ default: module.ObsApp })));
document.title = ui.title;
applyStoredTheme();
const client = new QueryClient({ defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } } });

// Two routes: the chat at / and the observability dashboard under /observability. FastAPI serves this build at /.
createRoot(document.getElementById('root')).render(
  <QueryClientProvider client={client}>
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<ChatPage />} />
          <Route path="/observability/*" element={<Suspense fallback={<Spinner label={ui.thinking} />}><ObsApp /></Suspense>} />
          <Route path="*" element={<ChatPage />} />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  </QueryClientProvider>,
);
