import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import bosch_logo from '/bosch-logo.svg?url';
import { Menu, LogOut, ShieldCheck, Download } from 'lucide-react';

export function Navbar({ onToggleSidebar }) {
  const { user, logout } = useAuth();
  const [installPrompt, setInstallPrompt] = useState(null);

  useEffect(() => {
    const handleBeforeInstall = (e) => {
      e.preventDefault();
      setInstallPrompt(e);
    };
    const handleInstalled = () => setInstallPrompt(null);

    window.addEventListener('beforeinstallprompt', handleBeforeInstall);
    window.addEventListener('appinstalled', handleInstalled);
    return () => {
      window.removeEventListener('beforeinstallprompt', handleBeforeInstall);
      window.removeEventListener('appinstalled', handleInstalled);
    };
  }, []);

  const handleInstallApp = async () => {
    if (!installPrompt) return;
    installPrompt.prompt();
    const result = await installPrompt.userChoice;
    if (result?.outcome === 'accepted') {
      setInstallPrompt(null);
    }
  };

  return (
    <header className="bg-white border-b border-app-border fixed top-0 left-0 right-0 z-30 shadow-sm">
      {/* Authentic Bosch Supergraphic Spectrum Top Ribbon */}
      <div className="h-1.5 w-full bosch-spectrum-bar" />
      <div className="px-4 sm:px-6 h-[54px] flex items-center justify-between">

        {/* Left: Mobile hamburger & Bosch Branding */}
        <div className="flex items-center space-x-3 sm:space-x-4">
          <button
            type="button"
            onClick={onToggleSidebar}
            className="md:hidden text-app-muted hover:text-app-text p-1.5 rounded-lg hover:bg-gray-100"
            aria-label="Toggle navigation"
          >
            <Menu className="w-5 h-5" />
          </button>

          <div className="flex items-center space-x-3">
            {/* Correctly imported public SVG URL */}
            <img 
              src={bosch_logo} 
              alt="Bosch Logo" 
              className="h-6 sm:h-7 w-auto" 
            />
            <div className="h-5 w-[1px] bg-app-border hidden sm:block" />
            <div>
              <span className="font-bold text-xs sm:text-sm text-app-text leading-tight block">
                Shift Logbook Pro
              </span>
              <span className="text-[10px] text-app-muted hidden sm:block font-medium">
                Operations Management System
              </span>
            </div>
          </div>
        </div>

        {/* Right: Install App, User profile pill & Logout */}
        <div className="flex items-center space-x-3">
          {installPrompt && (
            <button
              type="button"
              onClick={handleInstallApp}
              className="inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold bg-primary text-white hover:bg-primary/90 shadow-sm transition-colors"
              title="Install ShiftLog Pro as Desktop App"
            >
              <Download className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Install App</span>
            </button>
          )}

          <div className="hidden sm:flex items-center space-x-2 text-xs font-medium px-2.5 py-1 rounded-full bg-green-50 text-primary border border-green-200">
            <ShieldCheck className="w-3.5 h-3.5 text-action" />
            <span>Authorized Session</span>
          </div>

          <div className="flex items-center space-x-2 pl-3 border-l border-app-border">
            <div className="text-right hidden sm:block">
              <div className="text-xs font-semibold text-app-text leading-tight">{user?.full_name}</div>
              <div className="text-[10px] text-app-muted uppercase tracking-wider">
                {user?.role === 'admin' ? 'Administrator' : user?.department_name || 'Supervisor'}
              </div>
            </div>

            <button
              type="button"
              onClick={logout}
              className="inline-flex items-center space-x-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-app-muted hover:text-status-error hover:bg-red-50 transition-colors"
              title="Logout"
            >
              <LogOut className="w-4 h-4" />
              <span className="hidden sm:inline">Logout</span>
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
