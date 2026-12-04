import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App.jsx';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);

if ('serviceWorker' in navigator) {
  window.addEventListener('load', async () => {
    try {
      const registrations = await navigator.serviceWorker.getRegistrations();
      const rootScope = `${window.location.origin}/`;
      await Promise.all(
        registrations
          .filter((reg) => {
            const scriptUrl = reg.active?.scriptURL || reg.waiting?.scriptURL || reg.installing?.scriptURL || '';
            return reg.scope === rootScope && scriptUrl.endsWith('/sw.js');
          })
          .map((reg) => reg.unregister())
      );
    } catch {
      // Ignore legacy SW cleanup errors
    }

    navigator.serviceWorker
      .register('/shiftlogbook/sw.js', { scope: '/shiftlogbook/' })
      .catch(() => {});
  });
}
