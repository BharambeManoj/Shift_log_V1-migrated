import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { AppLayout } from './components/layout/AppLayout';
import { LoginPage } from './pages/LoginPage';
import { SupervisorDashboard } from './pages/supervisor/SupervisorDashboard';
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { AllLogsPage } from './pages/admin/AllLogsPage';
import { SupervisorManagementPage } from './pages/admin/SupervisorManagementPage';
import { AdminManagementPage } from './pages/admin/AdminManagementPage';
import { MainDepartmentPage } from './pages/admin/MainDepartmentPage';
import { SubDepartmentPage } from './pages/admin/SubDepartmentPage';
import { ShiftManagementPage } from './pages/admin/ShiftManagementPage';
import { TodayShiftsAdminPage } from './pages/admin/TodayShiftsAdminPage';
import { AuditLogPage } from './pages/admin/AuditLogPage';
import { LoadingSpinner } from './components/common/LoadingSpinner';

function ProtectedRoute({ children, allowedRole }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-app-bg flex items-center justify-center">
        <LoadingSpinner message="Verifying session authorization..." />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRole && user.role !== allowedRole) {
    const fallbackPath = user.role === 'admin' ? '/admin' : '/supervisor';
    return <Navigate to={fallbackPath} replace />;
  }

  return children;
}

function PublicRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-app-bg flex items-center justify-center">
        <LoadingSpinner message="Checking authentication status..." />
      </div>
    );
  }

  if (user) {
    const dest = user.role === 'admin' ? '/admin' : '/supervisor';
    return <Navigate to={dest} replace />;
  }

  return children;
}

function RoleDefaultRedirect() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-app-bg flex items-center justify-center">
        <LoadingSpinner message="Loading default workspace..." />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  const dest = user.role === 'admin' ? '/admin' : '/supervisor';
  return <Navigate to={dest} replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter basename="/shiftlogbook">
        <Routes>
          {/* Default Root Route -> Redirects Admin to /admin and Supervisor to /supervisor */}
          <Route path="/" element={<RoleDefaultRedirect />} />

          {/* Public Login Route */}
          <Route
            path="/login"
            element={
              <PublicRoute>
                <LoginPage />
              </PublicRoute>
            }
          />

          {/* Supervisor Application Routes */}
          <Route
            path="/supervisor"
            element={
              <ProtectedRoute allowedRole="supervisor">
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<SupervisorDashboard mode="today" />} />
            <Route path="today-shifts" element={<Navigate to="/supervisor" replace />} />
            <Route path="today-shift-logs" element={<Navigate to="/supervisor" replace />} />
            <Route path="previous-logs" element={<SupervisorDashboard mode="previous" />} />
          </Route>

          {/* Admin Application Routes */}
          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRole="admin">
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<AdminDashboard />} />
            <Route path="today-shifts" element={<TodayShiftsAdminPage />} />
            <Route path="today-shift-logs" element={<TodayShiftsAdminPage />} />
            <Route path="today" element={<TodayShiftsAdminPage />} />
            <Route path="admins" element={<AdminManagementPage />} />
            <Route path="supervisors" element={<SupervisorManagementPage />} />
            <Route path="main-departments" element={<MainDepartmentPage />} />
            <Route path="sub-departments" element={<SubDepartmentPage />} />
            <Route path="shifts" element={<ShiftManagementPage />} />
            <Route path="logs" element={<AllLogsPage />} />
            <Route path="audit" element={<AuditLogPage />} />
          </Route>

          {/* Fallback Redirect for any unmatched route */}
          <Route path="*" element={<RoleDefaultRedirect />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
