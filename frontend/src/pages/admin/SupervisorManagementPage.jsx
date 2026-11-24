import React, { useState, useEffect } from 'react';
import { api } from '../../services/api';
import { Button } from '../../components/common/Button';
import { Modal } from '../../components/common/Modal';
import { RoleBadge } from '../../components/common/Badge';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { EmptyState } from '../../components/common/EmptyState';
import {
  UserPlus,
  Users,
  AlertCircle,
  Building2,
  Lock,
  User,
  Power,
  RefreshCw,
  KeyRound,
  Trash2,
  CheckCircle2,
} from 'lucide-react';

const validatePasswordComplexity = (pwd) => {
  if (pwd.length < 10) {
    return 'Password must be at least 10 characters long.';
  }
  if (!/[A-Z]/.test(pwd)) {
    return 'Password must contain at least one uppercase letter (A-Z).';
  }
  if (!/[a-z]/.test(pwd)) {
    return 'Password must contain at least one lowercase letter (a-z).';
  }
  if (!/[0-9]/.test(pwd)) {
    return 'Password must contain at least one number (0-9).';
  }
  if (!/[\W_]/.test(pwd)) {
    return 'Password must contain at least one special character (!@#$%^&*...).';
  }
  return null;
};

export function SupervisorManagementPage() {
  const [supervisors, setSupervisors] = useState([]);
  const [mainDepartments, setMainDepartments] = useState([]);
  const [loading, setLoading] = useState(true);

  // Create Modal State
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [username, setUsername] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [mainDepartmentId, setMainDepartmentId] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState('');
  const [successNotice, setSuccessNotice] = useState('');

  // Delete Modal
  const [deletingSupervisor, setDeletingSupervisor] = useState(null);
  const [deleteLoading, setDeleteLoading] = useState(false);

  // Password Reset Modal State
  const [resetSupervisor, setResetSupervisor] = useState(null);
  const [newPassword, setNewPassword] = useState('');
  const [resetSubmitting, setResetSubmitting] = useState(false);
  const [resetError, setResetError] = useState('');

  const fetchData = async () => {
    setLoading(true);
    try {
      const [sups, depts] = await Promise.all([
        api.getSupervisors(),
        api.getAllMainDepartments(),
      ]);
      setSupervisors(sups);
      setMainDepartments(depts);
      if (depts.length > 0 && !mainDepartmentId) {
        setMainDepartmentId(depts[0].id);
      }
    } catch {
      setSupervisors([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setModalError('');
    setSuccessNotice('');

    if (!mainDepartmentId) {
      setModalError('Main Department selection is mandatory.');
      return;
    }

    const pwdError = validatePasswordComplexity(password);
    if (pwdError) {
      setModalError(pwdError);
      return;
    }

    setSubmitting(true);
    try {
      await api.createSupervisor({
        username: username.trim().toLowerCase(),
        full_name: fullName.trim(),
        password,
        main_department_id: Number(mainDepartmentId),
      });

      setSuccessNotice(`Supervisor '${username}' registered successfully.`);
      setIsModalOpen(false);
      setUsername('');
      setFullName('');
      setPassword('');
      fetchData();
    } catch (err) {
      setModalError(err.message || 'Failed to register supervisor account.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleStatus = async (sup) => {
    const newStatus = !sup.is_active;
    const confirmMsg = newStatus
      ? `Activate supervisor '${sup.full_name}'?`
      : `Deactivate supervisor '${sup.full_name}'? Their active sessions will be terminated immediately. Historical shift logs will remain completely intact.`;

    if (!window.confirm(confirmMsg)) return;

    try {
      await api.setSupervisorStatus(sup.id, newStatus);
      fetchData();
    } catch (err) {
      alert(err.message || 'Failed to update supervisor status.');
    }
  };

  const handleDelete = (sup) => {
    setDeletingSupervisor(sup);
  };

  const handleConfirmDelete = async () => {
    if (!deletingSupervisor) return;
    setDeleteLoading(true);
    try {
      const res = await api.deleteSupervisor(deletingSupervisor.id);
      setSuccessNotice(res.message || `Supervisor '${deletingSupervisor.username}' deleted successfully.`);
      setDeletingSupervisor(null);
      fetchData();
    } catch (err) {
      alert(err.message || 'Failed to delete supervisor.');
    } finally {
      setDeleteLoading(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    if (!resetSupervisor) return;
    setResetError('');

    const pwdError = validatePasswordComplexity(newPassword);
    if (pwdError) {
      setResetError(pwdError);
      return;
    }

    setResetSubmitting(true);
    try {
      await api.resetSupervisorPassword(resetSupervisor.id, newPassword);
      setSuccessNotice(`Password for supervisor '${resetSupervisor.username}' reset successfully. Active sessions terminated.`);
      setResetSupervisor(null);
      setNewPassword('');
    } catch (err) {
      setResetError(err.message || 'Failed to reset password.');
    } finally {
      setResetSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-app-text tracking-tight">Supervisor Management</h2>
          <p className="text-xs text-app-muted mt-0.5">
            Admin-controlled supervisor provisioning, Main Department assignment, password resets, and lifecycle management.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <Button
            type="button"
            variant="secondary"
            size="sm"
            icon={RefreshCw}
            onClick={fetchData}
          >
            Refresh
          </Button>

          <Button
            type="button"
            variant="primary"
            size="md"
            icon={UserPlus}
            onClick={() => {
              setModalError('');
              setIsModalOpen(true);
            }}
          >
            Register Supervisor
          </Button>
        </div>
      </div>

      {successNotice && (
        <div className="p-3.5 rounded-lg bg-green-50 border border-green-200 text-primary text-xs flex items-center justify-between">
          <span>{successNotice}</span>
          <button onClick={() => setSuccessNotice('')} className="text-primary hover:underline text-[11px]">
            Dismiss
          </button>
        </div>
      )}

      {/* Supervisors Table */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-app-border bg-gray-50/50 flex items-center justify-between">
          <h3 className="font-bold text-sm text-app-text">Registered Plant Supervisors ({supervisors.length})</h3>
          <span className="text-xs text-app-muted">Assigned to Main Department &bull; Zero Public Registration</span>
        </div>

        {loading ? (
          <LoadingSpinner message="Loading supervisor directory..." />
        ) : supervisors.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title="No Supervisors Registered"
              description="No supervisor accounts currently exist. Register the first supervisor to enable shift logbook entry."
              icon={Users}
              action={
                <Button variant="primary" size="sm" icon={UserPlus} onClick={() => setIsModalOpen(true)}>
                  Register Supervisor
                </Button>
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-gray-50 text-app-muted border-b border-app-border uppercase tracking-wider text-[11px]">
                  <th className="py-3 px-4 font-semibold">User ID</th>
                  <th className="py-3 px-4 font-semibold">Username</th>
                  <th className="py-3 px-4 font-semibold">Full Name</th>
                  <th className="py-3 px-4 font-semibold">Main Department</th>
                  <th className="py-3 px-4 font-semibold">Status</th>
                  <th className="py-3 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-app-border text-app-text">
                {supervisors.map((sup) => {
                  const deptDisplay = sup.main_department_name || sup.department_name;
                  return (
                    <tr key={sup.id} className="hover:bg-gray-50/80 transition-colors">
                      <td className="py-3 px-4 font-mono font-bold text-primary">#{sup.id}</td>
                      <td className="py-3 px-4 font-semibold text-app-text">{sup.username}</td>
                      <td className="py-3 px-4 font-medium">{sup.full_name}</td>
                      <td className="py-3 px-4">
                        {deptDisplay ? (
                          <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-gray-100 text-gray-800 border border-gray-200">
                            <Building2 className="w-3 h-3 mr-1 text-app-muted" />
                            {deptDisplay}
                          </span>
                        ) : (
                          <span className="text-app-muted italic">Unassigned</span>
                        )}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <RoleBadge role={sup.role} isActive={sup.is_active} />
                      </td>
                      <td className="py-3 px-4 text-right whitespace-nowrap space-x-1.5">
                        <Button
                          type="button"
                          variant="secondary"
                          size="sm"
                          icon={KeyRound}
                          onClick={() => {
                            setResetError('');
                            setNewPassword('');
                            setResetSupervisor(sup);
                          }}
                          className="text-[11px] py-1"
                        >
                          Reset Password
                        </Button>
                        <Button
                          type="button"
                          variant={sup.is_active ? 'danger' : 'action'}
                          size="sm"
                          icon={Power}
                          onClick={() => handleToggleStatus(sup)}
                          className="text-[11px] py-1"
                        >
                          {sup.is_active ? 'Deactivate' : 'Activate'}
                        </Button>
                        <Button
                          type="button"
                          variant="danger"
                          size="sm"
                          icon={Trash2}
                          onClick={() => handleDelete(sup)}
                          className="text-[11px] py-1"
                        >
                          Delete
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Register Supervisor Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Register New Plant Supervisor"
        subtitle="Supervisors are assigned to a Main Department and automatically inherit its Sub-Departments"
        maxWidth="max-w-md"
      >
        <form onSubmit={handleCreate} className="space-y-4 text-xs">
          {modalError && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-status-error flex items-start space-x-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{modalError}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Username <span className="text-red-500">*</span>
            </label>
            <div className="relative rounded-lg shadow-sm">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-app-muted">
                <User className="w-4 h-4" />
              </div>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="e.g. j_smith"
                className="block w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Full Name <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="e.g. John Smith"
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Initial Password <span className="text-red-500">*</span>
            </label>
            <div className="relative rounded-lg shadow-sm">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-app-muted">
                <Lock className="w-4 h-4" />
              </div>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (modalError) setModalError('');
                }}
                placeholder="Must include: uppercase, lowercase, number, symbol"
                className="block w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
            {/* Password Complexity Requirements Guide */}
            <div className="p-2.5 mt-2 rounded-lg bg-gray-50 border border-gray-200 text-[11px] space-y-1">
              <span className="font-semibold text-gray-700 block">Password Requirements:</span>
              <ul className="space-y-0.5 text-app-muted">
                <li className={password.length >= 10 ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least 10 characters
                </li>
                <li className={/[A-Z]/.test(password) ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least one uppercase letter (A-Z)
                </li>
                <li className={/[a-z]/.test(password) ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least one lowercase letter (a-z)
                </li>
                <li className={/[0-9]/.test(password) ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least one number (0-9)
                </li>
                <li className={/[\W_]/.test(password) ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least one special symbol (!@#$%^&*...)
                </li>
              </ul>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Assigned Main Department <span className="text-red-500">*</span>
            </label>
            <select
              required
              value={mainDepartmentId}
              onChange={(e) => setMainDepartmentId(e.target.value)}
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="">Select Main Department</option>
              {mainDepartments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
            <p className="text-[10px] text-app-muted mt-1">
              Supervisor will automatically have logging access to all current and future sub-departments under this Main Department.
            </p>
          </div>

          <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
            <Button type="button" variant="secondary" size="md" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" loading={submitting}>
              Register Supervisor
            </Button>
          </div>
        </form>
      </Modal>

      {/* Password Reset Modal */}
      <Modal
        isOpen={!!resetSupervisor}
        onClose={() => setResetSupervisor(null)}
        title={`Reset Password for ${resetSupervisor?.username}`}
        subtitle="Assign a new secure password. Active sessions will be terminated."
        maxWidth="max-w-md"
      >
        <form onSubmit={handleResetPassword} className="space-y-4 text-xs">
          {resetError && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-status-error flex items-start space-x-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{resetError}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              New Password <span className="text-red-500">*</span>
            </label>
            <div className="relative rounded-lg shadow-sm">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-app-muted">
                <Lock className="w-4 h-4" />
              </div>
              <input
                type="password"
                required
                value={newPassword}
                onChange={(e) => {
                  setNewPassword(e.target.value);
                  if (resetError) setResetError('');
                }}
                placeholder="Must include: uppercase, lowercase, number, symbol"
                className="block w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
              />
            </div>
            {/* Password Complexity Requirements Guide */}
            <div className="p-2.5 mt-2 rounded-lg bg-gray-50 border border-gray-200 text-[11px] space-y-1">
              <span className="font-semibold text-gray-700 block">Password Requirements:</span>
              <ul className="space-y-0.5 text-app-muted">
                <li className={newPassword.length >= 10 ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least 10 characters
                </li>
                <li className={/[A-Z]/.test(newPassword) ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least one uppercase letter (A-Z)
                </li>
                <li className={/[a-z]/.test(newPassword) ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least one lowercase letter (a-z)
                </li>
                <li className={/[0-9]/.test(newPassword) ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least one number (0-9)
                </li>
                <li className={/[\W_]/.test(newPassword) ? 'text-green-700 font-semibold' : ''}>
                  &bull; At least one special symbol (!@#$%^&*...)
                </li>
              </ul>
            </div>
          </div>

          <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
            <Button type="button" variant="secondary" size="md" onClick={() => setResetSupervisor(null)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" loading={resetSubmitting}>
              Confirm Password Reset
            </Button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Modal */}
      {deletingSupervisor && (
        <Modal
          isOpen={Boolean(deletingSupervisor)}
          onClose={() => setDeletingSupervisor(null)}
          title="Delete Supervisor Account"
          subtitle="Operational deactivation and historical data preservation"
          maxWidth="max-w-md"
        >
          <div className="space-y-4 text-xs">
            <div className="p-3.5 rounded-lg bg-gray-50 border border-app-border space-y-2">
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Supervisor Name:</span>
                <span className="font-bold text-app-text">{deletingSupervisor.full_name}</span>
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Username:</span>
                <span className="font-mono font-bold text-gray-800">@{deletingSupervisor.username}</span>
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Main Department:</span>
                <span className="font-semibold text-gray-800">{deletingSupervisor.main_department_name || deletingSupervisor.department_name}</span>
              </div>
            </div>

            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 leading-relaxed space-y-1">
              <p className="font-semibold text-xs">Data Retention Guarantee:</p>
              <p className="text-[11px]">
                Deleting this Supervisor will remove the account from active operations. All historical shift logs, KPI records, acknowledgement records and audit trails will be preserved.
              </p>
            </div>

            <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
              <Button type="button" variant="secondary" size="md" onClick={() => setDeletingSupervisor(null)}>
                Cancel
              </Button>
              <Button
                type="button"
                variant="danger"
                size="md"
                icon={Trash2}
                loading={deleteLoading}
                onClick={handleConfirmDelete}
              >
                Confirm Delete
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
