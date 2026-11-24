import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  ClipboardList,
  LayoutDashboard,
  Users,
  History,
  FileSpreadsheet,
  X,
  Building2,
  FolderTree,
  Clock,
  ShieldCheck,
} from 'lucide-react';

export function Sidebar({ isOpen, onClose }) {
  const { user, isAdmin } = useAuth();

  const supervisorNav = [
    { name: "Today's Shift Logs", path: '/supervisor', icon: ClipboardList },
    { name: 'Previous Shift Logs', path: '/supervisor/previous-logs', icon: History },
  ];

  const adminNav = [
    { name: 'Dashboard Overview', path: '/admin', icon: LayoutDashboard },
    { name: "Today's Shift Logs", path: '/admin/today-shifts', icon: ClipboardList },
    { name: 'Shift & KPI Records', path: '/admin/logs', icon: FileSpreadsheet },
    { name: 'Shift Management', path: '/admin/shifts', icon: Clock },
    { name: 'Main Department Management', path: '/admin/main-departments', icon: Building2 },
    { name: 'Sub-Department Management', path: '/admin/sub-departments', icon: FolderTree },
    { name: 'Supervisor Management', path: '/admin/supervisors', icon: Users },
    { name: 'Admin Management', path: '/admin/admins', icon: ShieldCheck },
    { name: 'Audit Trail Ledger', path: '/admin/audit', icon: History },
  ];

  const navItems = isAdmin ? adminNav : supervisorNav;

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40 md:hidden backdrop-blur-sm"
          onClick={onClose}
        />
      )}

      {/* Sidebar container */}
      <aside
        className={`fixed md:sticky top-0 md:top-[57px] bottom-0 left-0 z-40 w-64 bg-white border-r border-app-border flex flex-col justify-between transition-transform duration-200 ease-in-out md:translate-x-0 md:h-[calc(100vh-57px)] ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="p-4 overflow-y-auto">
          {/* Mobile close button */}
          <div className="flex items-center justify-between pb-3 mb-3 border-b border-app-border md:hidden">
            <span className="font-bold text-sm text-app-text">Navigation</span>
            <button
              type="button"
              onClick={onClose}
              className="p-1 text-app-muted hover:text-app-text rounded-md"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Department pill for supervisors */}
          {!isAdmin && (user?.main_department_name || user?.department_name) && (
            <div className="p-3 mb-4 rounded-lg bg-green-50 border border-green-200">
              <div className="flex items-center text-xs font-semibold text-primary mb-1">
                <Building2 className="w-3.5 h-3.5 mr-1.5" />
                <span>Assigned Main Department</span>
              </div>
              <div className="text-sm font-bold text-app-text">{user.main_department_name || user.department_name}</div>
            </div>
          )}

          {/* Nav links */}
          <nav className="space-y-1">
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/admin' || item.path === '/supervisor'}
                onClick={() => onClose && onClose()}
                className={({ isActive }) =>
                  `flex items-center px-3 py-2 text-xs font-medium rounded-lg transition-colors ${
                    isActive
                      ? 'bg-primary text-white shadow-sm'
                      : 'text-app-muted hover:text-app-text hover:bg-gray-100'
                  }`
                }
              >
                <item.icon className="w-4 h-4 mr-2.5 flex-shrink-0" />
                <span>{item.name}</span>
              </NavLink>
            ))}
          </nav>
        </div>

        {/* Footer info in sidebar */}
        <div>
          <div className="h-0.5 w-full bosch-spectrum-bar" />
          <div className="p-4 border-t border-app-border bg-gray-50/50">
            <div className="text-[11px] font-medium text-app-muted">Shift Continuity System</div>
            <div className="text-[10px] text-app-muted mt-0.5">Role: {user?.role?.toUpperCase()}</div>
          </div>
        </div>
      </aside>
    </>
  );
}
