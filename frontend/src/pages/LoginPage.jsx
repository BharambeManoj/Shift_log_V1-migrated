import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/common/Button';
import bosch_logo from '/bosch-logo.svg?url';
import { ShieldCheck, Lock, User, AlertCircle, Clock } from 'lucide-react';

export function LoginPage() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg('');

    if (!username.trim() || !password) {
      setErrorMsg('Please enter both username and password.');
      return;
    }

    setSubmitting(true);
    try {
      const user = await login(username.trim(), password);
      if (user.role === 'admin') {
        navigate('/admin', { replace: true });
      } else {
        navigate('/supervisor', { replace: true });
      }
    } catch (err) {
      setErrorMsg(err.message || 'Authentication failed. Please verify credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-app-bg flex flex-col justify-center py-12 sm:px-6 lg:px-8 relative">
      {/* Top Spectrum Ribbon */}
      <div className="fixed top-0 left-0 right-0 h-1.5 bosch-spectrum-bar z-20" />

      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        <div className="flex justify-center mb-5">
          {/* Replaced with standard img tag and correct URL import */}
          <img 
            src={bosch_logo} 
            alt="Bosch Logo" 
            className="h-10 sm:h-12 w-auto" 
          />
        </div>
        <h2 className="text-xl sm:text-2xl font-extrabold text-app-text tracking-tight">Shift Logbook Pro</h2>
        <p className="mt-1 text-xs text-app-muted">Industrial Shift Logbook Management System</p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md px-4">
        <div className="card p-6 sm:p-8 shadow-card-hover overflow-hidden relative">
          <div className="h-1.5 -mx-6 -mt-6 sm:-mx-8 sm:-mt-8 bosch-spectrum-bar mb-6" />
          <div className="flex items-center justify-between pb-4 mb-5 border-b border-app-border">

            <span className="text-sm font-semibold text-app-text">System Authentication</span>
            <div className="flex items-center space-x-1 text-[11px] font-medium text-primary bg-green-50 px-2 py-0.5 rounded-full border border-green-200">
              <ShieldCheck className="w-3.5 h-3.5 text-action" />
              <span>Authorized Session</span>
            </div>
          </div>

          {errorMsg && (
            <div className="p-3.5 mb-5 rounded-lg bg-red-50 border border-red-200 text-status-error flex items-start space-x-2.5 text-xs">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{errorMsg}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-app-text mb-1" htmlFor="username">
                Username
              </label>
              <div className="relative rounded-lg shadow-sm">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-app-muted">
                  <User className="w-4 h-4" />
                </div>
                <input
                  id="username"
                  name="username"
                  type="text"
                  autoComplete="username"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="e.g. admin or supervisor1"
                  className="block w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary focus:border-primary"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-app-text mb-1" htmlFor="password">
                Password
              </label>
              <div className="relative rounded-lg shadow-sm">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-app-muted">
                  <Lock className="w-4 h-4" />
                </div>
                <input
                  id="password"
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="block w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary focus:border-primary"
                />
              </div>
            </div>

            <div className="pt-2">
              <Button
                type="submit"
                variant="primary"
                size="md"
                loading={submitting}
                className="w-full text-xs font-semibold py-2.5"
              >
                Sign In to ShiftLog
              </Button>
            </div>
          </form>

          <div className="mt-6 pt-4 border-t border-app-border text-center">
            <p className="text-[11px] text-app-muted flex items-center justify-center space-x-1">
              <Clock className="w-3.5 h-3.5 mr-1" />
              <span>Shift Handover Continuity &bull; Rate-Limited Protection</span>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
