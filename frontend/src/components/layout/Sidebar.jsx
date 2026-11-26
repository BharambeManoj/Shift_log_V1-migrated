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
  PanelLeftClose,
  PanelLeftOpen,
  BellRing,
} from 'lucide-react';

export function Sidebar({
  isOpen,
  onClose,
  isCollapsed = false,
  onToggleCollapse,
  pendingNotifications = [],
  onOpenPendingNotification,
}) {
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
  const deptName = user?.main_department_name || user?.department_name;

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40 md:hidden backdrop-blur-sm"
          onClick={onClose}
        />
      )}

      {/* Fixed Sidebar container */}
      <aside
        className={`fixed top-0 md:top-[60px] bottom-0 left-0 z-40 bg-white border-r border-app-border flex flex-col justify-between transition-all duration-200 ease-in-out md:translate-x-0 ${
          isOpen ? 'translate-x-0 w-64' : '-translate-x-full'
        } ${isCollapsed ? 'md:w-[72px]' : 'md:w-64'}`}
      >
        <div className={`flex-1 overflow-y-auto overflow-x-hidden ${isCollapsed ? 'md:px-2.5 md:py-3 p-4' : 'p-4'}`}>
          {/* Mobile close button */}
          <div className="flex items-center justify-between pb-3 mb-3 border-b border-app-border md:hidden">
            <span className="font-bold text-sm text-app-text">Navigation</span>
            <button
              type="button"
              onClick={onClose}
              className="p-1 text-app-muted hover:text-app-text rounded-md"
              aria-label="Close navigation"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Desktop minimize/expand toggle */}
          <div className={`hidden md:flex items-center mb-3 pb-2 border-b border-app-border ${isCollapsed ? 'justify-center' : 'justify-between'}`}>
            {!isCollapsed && (
              <span className="text-[11px] font-semibold uppercase tracking-wider text-app-muted">
                Menu
              </span>
            )}
            <button
              type="button"
              onClick={onToggleCollapse}
              className="p-1.5 text-app-muted hover:text-primary hover:bg-green-50 rounded-lg transition-colors"
              title={isCollapsed ? 'Expand Sidebar' : 'Minimize Sidebar'}
              aria-label={isCollapsed ? 'Expand Sidebar' : 'Minimize Sidebar'}
            >
              {isCollapsed ? (
                <PanelLeftOpen className="w-4 h-4" />
              ) : (
                <PanelLeftClose className="w-4 h-4" />
              )}
            </button>
          </div>

          {/* Department pill for supervisors */}
          {!isAdmin && deptName && (
            isCollapsed ? (
              <div
                className="hidden md:flex items-center justify-center p-2.5 mb-3 rounded-lg bg-green-50 border border-green-200 text-primary"
                title={`Assigned Main Department: ${deptName}`}
              >
                <Building2 className="w-4 h-4 flex-shrink-0" />
              </div>
            ) : (
              <div className="p-3 mb-4 rounded-lg bg-green-50 border border-green-200">
                <div className="flex items-center text-xs font-semibold text-primary mb-1">
                  <Building2 className="w-3.5 h-3.5 mr-1.5 flex-shrink-0" />
                  <span className="truncate">Assigned Main Department</span>
                </div>
                <div className="text-sm font-bold text-app-text truncate">{deptName}</div>
              </div>
            )
          )}

          {/* Nav links */}
          <nav className="space-y-1">
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/admin' || item.path === '/supervisor'}
                onClick={() => onClose && onClose()}
                title={isCollapsed ? item.name : undefined}
                className={({ isActive }) =>
                  `flex items-center py-2.5 text-xs font-medium rounded-lg transition-colors ${
                    isCollapsed ? 'md:justify-center md:px-0 px-3' : 'px-3'
                  } ${
                    isActive
                      ? 'bg-primary text-white shadow-sm'
                      : 'text-app-muted hover:text-app-text hover:bg-gray-100'
                  }`
                }
              >
                <item.icon className={`w-4 h-4 flex-shrink-0 ${isCollapsed ? 'md:mr-0 mr-2.5' : 'mr-2.5'}`} />
                <span className={`truncate ${isCollapsed ? 'md:hidden' : ''}`}>{item.name}</span>
              </NavLink>
            ))}
          </nav>

          {/* Pending Handover Notification Indicator for Supervisors */}
          {!isAdmin && pendingNotifications.length > 0 && (
            <div className="mt-4 pt-3 border-t border-app-border">
              {isCollapsed ? (
                <button
                  type="button"
                  onClick={() => {
                    onOpenPendingNotification && onOpenPendingNotification(pendingNotifications[0].id);
                    onClose && onClose();
                  }}
                  title={`${pendingNotifications.length} Pending Handover(s) — Click to review`}
                  className="relative w-full hidden md:flex items-center justify-center p-2.5 rounded-lg bg-amber-50 border border-amber-300 text-amber-700 hover:bg-amber-100 transition-colors"
                >
                  <BellRing className="w-4 h-4 animate-pulse" />
                  <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-red-600 text-white text-[10px] font-bold flex items-center justify-center shadow">
                    {pendingNotifications.length}
                  </span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => {
                    onOpenPendingNotification && onOpenPendingNotification(pendingNotifications[0].id);
                    onClose && onClose();
                  }}
                  className="w-full text-left p-3 rounded-lg bg-amber-50 border border-amber-300 hover:bg-amber-100 transition-colors group"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-amber-800">
                      <BellRing className="w-3.5 h-3.5 text-amber-600 animate-pulse flex-shrink-0" />
                      <span>Pending Handover</span>
                    </div>
                    <span className="px-1.5 py-0.5 rounded-full bg-red-600 text-white text-[10px] font-bold leading-none">
                      {pendingNotifications.length}
                    </span>
                  </div>
                  <div className="mt-1 text-[11px] text-amber-900/90 truncate">
                    From: <span className="font-semibold">{pendingNotifications[0].supervisor_name}</span>
                  </div>
                  <div className="mt-0.5 text-[10px] text-amber-700 font-medium group-hover:underline">
                    Click to review &amp; acknowledge &rarr;
                  </div>
                </button>
              )}
            </div>
          )}
        </div>

        {/* Footer info in sidebar */}
        <div>
          <div className="h-0.5 w-full bosch-spectrum-bar" />
          <div className={`border-t border-app-border bg-gray-50/50 ${isCollapsed ? 'md:p-2.5 p-4 text-center' : 'p-4'}`}>
            {isCollapsed ? (
              <div
                className="hidden md:flex flex-col items-center justify-center text-[10px] font-bold text-primary"
                title={`Shift Continuity System — Role: ${user?.role?.toUpperCase()}`}
              >
                <span>{user?.role === 'admin' ? 'ADM' : 'SUP'}</span>
              </div>
            ) : null}
            <div className={isCollapsed ? 'md:hidden' : ''}>
              <div className="text-[11px] font-medium text-app-muted truncate">Shift Continuity System</div>
              <div className="text-[10px] text-app-muted mt-0.5 truncate">Role: {user?.role?.toUpperCase()}</div>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
