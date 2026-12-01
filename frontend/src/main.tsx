import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { AdminAuthGate } from './components/AdminAuthGate';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <AdminAuthGate>
      {({ adminEmail, onLogout }) => <App adminEmail={adminEmail} onLogout={onLogout} />}
    </AdminAuthGate>
  </React.StrictMode>
);
