import React, { useEffect, useState } from 'react';
import { ShieldCheck, Lock, Mail, KeyRound, AlertTriangle, RefreshCw, UserPlus } from 'lucide-react';

const TOKEN_STORAGE_KEY = 'safecache_admin_token';
const ENV_API_BASE = (
  ((import.meta as unknown as { env?: Record<string, string> }).env?.VITE_API_BASE_URL || '')
).replace(/\/+$/, '');

interface AuthGateProps {
  children: (props: { adminEmail: string | null; onLogout: () => void }) => React.ReactNode;
}

// Install once so all dashboard API requests carry the active admin JWT and support split Vercel + Render origins
let fetchWrapped = false;
function installApiAuthFetch(onUnauthorized: () => void) {
  if (fetchWrapped || typeof window === 'undefined') return;
  fetchWrapped = true;
  const originalFetch = window.fetch.bind(window);
  window.fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const rawUrl = typeof input === 'string' ? input : input instanceof Request ? input.url : String(input);
    const rewrittenInput =
      ENV_API_BASE && rawUrl.startsWith('/api/') && typeof input === 'string'
        ? `${ENV_API_BASE}${rawUrl}`
        : input;
    const urlStr = typeof rewrittenInput === 'string' ? rewrittenInput : rawUrl;
    const isApiCall = urlStr.startsWith('/api/') || urlStr.includes('/api/v1/');
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);

    let finalInit = init;
    if (isApiCall && token) {
      const headers = new Headers(init?.headers || (input instanceof Request ? input.headers : undefined));
      if (!headers.has('Authorization')) {
        headers.set('Authorization', `Bearer ${token}`);
      }
      finalInit = { ...init, headers };
    }

    const res = await originalFetch(rewrittenInput, finalInit);
    if (
      res.status === 401 &&
      isApiCall &&
      !urlStr.includes('/auth/') &&
      !urlStr.includes('/query') &&
      !urlStr.includes('/chat/completions')
    ) {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      onUnauthorized();
    }
    return res;
  };
}

export const AdminAuthGate: React.FC<AuthGateProps> = ({ children }) => {
  const [checking, setChecking] = useState(true);
  const [authRequired, setAuthRequired] = useState(true);
  const [hasAdmin, setHasAdmin] = useState(true);
  const [authenticated, setAuthenticated] = useState(false);
  const [adminEmail, setAdminEmail] = useState<string | null>(null);

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLogout = () => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setAuthenticated(false);
    setAdminEmail(null);
    setPassword('');
    setConfirmPassword('');
    setError(null);
  };

  useEffect(() => {
    installApiAuthFetch(handleLogout);
    checkAuthStatus();
  }, []);

  const checkAuthStatus = async () => {
    setChecking(true);
    try {
      const statusRes = await fetch('/api/v1/auth/status');
      if (!statusRes.ok) {
        setChecking(false);
        return;
      }
      const statusData = await statusRes.json();
      setAuthRequired(Boolean(statusData.admin_auth_required));
      setHasAdmin(Boolean(statusData.has_admin));

      if (!statusData.admin_auth_required) {
        setAuthenticated(true);
        setChecking(false);
        return;
      }

      const token = localStorage.getItem(TOKEN_STORAGE_KEY);
      if (token) {
        const meRes = await fetch('/api/v1/auth/me', {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (meRes.ok) {
          const userData = await meRes.json();
          if ((userData.role || '').toLowerCase() === 'admin') {
            setAdminEmail(userData.email);
            setAuthenticated(true);
            setChecking(false);
            return;
          }
        }
        localStorage.removeItem(TOKEN_STORAGE_KEY);
      }
      setAuthenticated(false);
    } catch {
      setAuthenticated(false);
    } finally {
      setChecking(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!hasAdmin) {
      if (password.length < 8) {
        setError('Admin password must be at least 8 characters long.');
        return;
      }
      if (password !== confirmPassword) {
        setError('Passwords do not match.');
        return;
      }
    }

    setSubmitting(true);
    try {
      const endpoint = hasAdmin ? '/api/v1/auth/login' : '/api/v1/auth/setup';
      const body = hasAdmin
        ? { email: email.trim(), password }
        : { email: email.trim(), password, tenant_name: 'default-tenant' };

      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const data = await res.json();

      if (!res.ok) {
        throw new Error(data?.detail || 'Authentication failed.');
      }
      if ((data.user?.role || '').toLowerCase() !== 'admin') {
        throw new Error('Administrator privileges are required to access the console.');
      }

      localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
      setAdminEmail(data.user.email);
      setHasAdmin(true);
      setAuthenticated(true);
    } catch (err: any) {
      setError(err?.message || 'Unable to sign in.');
    } finally {
      setSubmitting(false);
    }
  };

  if (checking) {
    return (
      <div className="min-h-screen bg-[#0B0F17] flex items-center justify-center text-gray-300 text-xs gap-2">
        <RefreshCw className="w-4 h-4 text-teal-400 animate-spin" />
        <span>Verifying security session...</span>
      </div>
    );
  }

  if (!authRequired || authenticated) {
    return <>{children({ adminEmail, onLogout: handleLogout })}</>;
  }

  return (
    <div className="min-h-screen bg-[#0B0F17] text-gray-100 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-[#111827] border border-gray-800 rounded-2xl p-8 shadow-2xl space-y-6">
        <div className="flex flex-col items-center text-center space-y-2">
          <div className="w-12 h-12 rounded-xl bg-teal-500/20 border border-teal-500/40 flex items-center justify-center text-teal-400">
            <ShieldCheck className="w-7 h-7" />
          </div>
          <h1 className="text-xl font-bold text-white tracking-wide">
            SafeCache <span className="text-teal-400">X</span>
          </h1>
          <p className="text-xs text-gray-400 max-w-xs">
            {hasAdmin
              ? 'Sign in with your administrator credentials to manage workspaces, keys, and policies.'
              : 'Create your primary administrator account to lock and protect your SafeCache X console.'}
          </p>
        </div>

        <div className="inline-flex w-full items-center justify-center gap-2 py-1.5 px-3 rounded-lg bg-teal-500/10 border border-teal-500/30 text-teal-300 text-[11px] font-semibold">
          {hasAdmin ? <Lock className="w-3.5 h-3.5" /> : <UserPlus className="w-3.5 h-3.5" />}
          {hasAdmin ? 'Administrator Sign In' : 'First-Time Admin Security Setup'}
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-300 mb-1.5">Admin Email</label>
            <div className="relative">
              <Mail className="w-4 h-4 absolute left-3 top-2.5 text-gray-500" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@yourdomain.com"
                className="w-full bg-gray-900 border border-gray-700 rounded-lg pl-9 pr-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-300 mb-1.5">
              Password {!hasAdmin && <span className="text-gray-500">(min 8 chars)</span>}
            </label>
            <div className="relative">
              <KeyRound className="w-4 h-4 absolute left-3 top-2.5 text-gray-500" />
              <input
                type="password"
                required
                minLength={hasAdmin ? 1 : 8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter strong password"
                className="w-full bg-gray-900 border border-gray-700 rounded-lg pl-9 pr-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
              />
            </div>
          </div>

          {!hasAdmin && (
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1.5">Confirm Password</label>
              <div className="relative">
                <KeyRound className="w-4 h-4 absolute left-3 top-2.5 text-gray-500" />
                <input
                  type="password"
                  required
                  minLength={8}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Re-enter password"
                  className="w-full bg-gray-900 border border-gray-700 rounded-lg pl-9 pr-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
                />
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white rounded-lg text-xs font-semibold transition flex items-center justify-center gap-2 shadow-lg shadow-teal-600/20"
          >
            {submitting ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Lock className="w-3.5 h-3.5" />}
            {submitting ? 'Authenticating...' : hasAdmin ? 'Sign In to Dashboard' : 'Create Admin Account'}
          </button>
        </form>
      </div>
    </div>
  );
};
