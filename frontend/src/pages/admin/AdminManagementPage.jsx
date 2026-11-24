import React, { useState, useEffect } from 'react';
import { api } from '../../services/api';
import { Button } from '../../components/common/Button';
import { Modal } from '../../components/common/Modal';
import { RoleBadge } from '../../components/common/Badge';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { EmptyState } from '../../components/common/EmptyState';
import {
  ShieldAlert,
  UserCheck,
  ShieldPlus,
  AlertCircle,
  KeyRound,
  Lock,
  User,
  Power,
  RefreshCw,
  Trash2,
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

export function AdminManagementPage() {
  const [admins, setAdmins] = useState([]);
  const [loading, setLoading] = useState(true);

  // Create Modal State
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [username, setUsername] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState('');
  const [successNotice, setSuccessNotice] = useState('');

  // Delete Modal
  const [deletingAdmin, setDeletingAdmin] = useState(null);
  const [deleteLoading, setDeleteLoading] = useState(false);

  // Password Reset Modal State
  const [resetAdmin, setResetAdmin] = useState(null);
  const [newPassword, setNewPassword] = useState('');
  const [resetSubmitting, setResetSubmitting] = useState(false);
  const [resetError, setResetError] = useState('');

  const fetchAdmins = async () => {
    setLoading(true);
    try {
      const data = await api.getAdmins();
      setAdmins(data);
    } catch {
      setAdmins([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAdmins();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setModalError('');
    setSuccessNotice('');

    const pwdError = validatePasswordComplexity(password);
    if (pwdError) {
      setModalError(pwdError);
      return;
    }

    setSubmitting(true);
    try {
      await api.createAdmin({
        username: username.trim().toLowerCase(),
        full_name: fullName.trim(),
        password,
      });

      setSuccessNotice(`Administrator '${username}' provisioned successfully.`);
      setIsCreateOpen(false);
      setUsername('');
      setFullName('');
      setPassword('');
      fetchAdmins();
    } catch (err) {
      setModalError(err.message || 'Failed to create administrator.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleStatus = async (admin) => {
    const newStatus = !admin.is_active;
    const confirmMsg = newStatus
      ? `Reactivate administrator '${admin.full_name}'?`
      : `Deactivate administrator '${admin.full_name}'? They will lose administrative access immediately.`;

    if (!window.confirm(confirmMsg)) return;

    try {
      await api.setAdminStatus(admin.id, newStatus);
      fetchAdmins();
    } catch (err) {
      alert(err.message || 'Failed to update administrator status.');
    }
  };

  const handleDelete = (adm) => {
    setDeletingAdmin(adm);
  };

  const handleConfirmDelete = async () => {
    if (!deletingAdmin) return;
    setDeleteLoading(true);
    try {
      const res = await api.deleteAdmin(deletingAdmin.id);
      setSuccessNotice(res.message || `Administrator '${deletingAdmin.username}' deleted.`);
      setDeletingAdmin(null);
      fetchAdmins();
    } catch (err) {
      alert(err.message || 'Failed to delete administrator.');
    } finally {
      setDeleteLoading(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    if (!resetAdmin) return;
    setResetError('');

    const pwdError = validatePasswordComplexity(newPassword);
    if (pwdError) {
      setResetError(pwdError);
      return;
    }

    setResetSubmitting(true);
    try {
      await api.resetAdminPassword(resetAdmin.id, newPassword);
      setSuccessNotice(`Password for administrator '${resetAdmin.username}' reset successfully.`);
      setResetAdmin(null);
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
          <h2 className="text-xl sm:text-2xl font-bold text-app-text tracking-tight">Admin Management</h2>
          <p className="text-xs text-app-muted mt-0.5">
            Manage system administrators, security credentials, and active administrative permissions.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <Button
            type="button"
            variant="secondary"
            size="sm"
            icon={RefreshCw}
            onClick={fetchAdmins}
          >
            Refresh
          </Button>

          <Button
            type="button"
            variant="primary"
            size="md"
            icon={ShieldPlus}
            onClick={() => {
              setModalError('');
              setIsCreateOpen(true);
            }}
          >
            Add Administrator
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

      {/* Admins Table */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-app-border bg-gray-50/50 flex items-center justify-between">
          <h3 className="font-bold text-sm text-app-text">System Administrators ({admins.length})</h3>
          <span className="text-xs text-app-muted">Protected Role &bull; Min 1 Active Required</span>
        </div>

        {loading ? (
          <LoadingSpinner message="Loading administrator accounts..." />
        ) : admins.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title="No Administrators Found"
              description="No administrator accounts found."
              icon={ShieldAlert}
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-gray-50 text-app-muted border-b border-app-border uppercase tracking-wider text-[11px]">
                  <th className="py-3 px-4 font-semibold">Admin ID</th>
                  <th className="py-3 px-4 font-semibold">Username</th>
                  <th className="py-3 px-4 font-semibold">Full Name</th>
                  <th className="py-3 px-4 font-semibold">Status</th>
                  <th className="py-3 px-4 font-semibold">Created Date</th>
                  <th className="py-3 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-app-border text-app-text">
                {admins.map((adm) => (
                  <tr key={adm.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="py-3 px-4 font-mono font-bold text-primary">#{adm.id}</td>
                    <td className="py-3 px-4 font-semibold text-app-text">{adm.username}</td>
                    <td className="py-3 px-4 font-medium">{adm.full_name}</td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <RoleBadge role="admin" isActive={adm.is_active} />
                    </td>
                    <td className="py-3 px-4 text-app-muted">{adm.created_at ? adm.created_at.slice(0, 10) : '—'}</td>
                    <td className="py-3 px-4 text-right whitespace-nowrap space-x-1.5">
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        icon={KeyRound}
                        onClick={() => {
                          setResetError('');
                          setNewPassword('');
                          setResetAdmin(adm);
                        }}
                        className="text-[11px] py-1"
                      >
                        Reset Password
                      </Button>
                      <Button
                        type="button"
                        variant={adm.is_active ? 'danger' : 'action'}
                        size="sm"
                        icon={Power}
                        onClick={() => handleToggleStatus(adm)}
                        className="text-[11px] py-1"
                      >
                        {adm.is_active ? 'Deactivate' : 'Activate'}
                      </Button>
                      <Button
                        type="button"
                        variant="danger"
                        size="sm"
                        icon={Trash2}
                        onClick={() => handleDelete(adm)}
                        className="text-[11px] py-1"
                      >
                        Delete
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add Admin Modal */}
      <Modal
        isOpen={isCreateOpen}
        onClose={() => setIsCreateOpen(false)}
        title="Add New Administrator"
        subtitle="Provision an enterprise administrator with full system privileges"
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
                placeholder="e.g. sys_admin"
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
              placeholder="e.g. System Administrator"
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Password <span className="text-red-500">*</span>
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
            {/* Password Complexity Checklist */}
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

          <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
            <Button type="button" variant="secondary" size="md" onClick={() => setIsCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" loading={submitting}>
              Create Administrator
            </Button>
          </div>
        </form>
      </Modal>

      {/* Reset Password Modal */}
      <Modal
        isOpen={!!resetAdmin}
        onClose={() => setResetAdmin(null)}
        title={`Reset Password for ${resetAdmin?.username}`}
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
            {/* Password Complexity Checklist */}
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
            <Button type="button" variant="secondary" size="md" onClick={() => setResetAdmin(null)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" loading={resetSubmitting}>
              Confirm Password Reset
            </Button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Modal */}
      {deletingAdmin && (
        <Modal
          isOpen={Boolean(deletingAdmin)}
          onClose={() => setDeletingAdmin(null)}
          title="Delete Administrator Account"
          subtitle="Account removal and administrative audit preservation review"
          maxWidth="max-w-md"
        >
          <div className="space-y-4 text-xs">
            <div className="p-3.5 rounded-lg bg-gray-50 border border-app-border space-y-2">
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Administrator Name:</span>
                <span className="font-bold text-app-text">{deletingAdmin.full_name}</span>
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Username:</span>
                <span className="font-mono font-bold text-gray-800">@{deletingAdmin.username}</span>
              </div>
            </div>

            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 leading-relaxed space-y-1">
              <p className="font-semibold text-xs">Audit Preservation Guarantee:</p>
              <p className="text-[11px]">
                Deleting this Administrator will remove the account from active operations. All historical administrative actions, comments, and audit trails will remain permanently preserved. The last remaining active administrator account cannot be deleted.
              </p>
            </div>

            <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
              <Button type="button" variant="secondary" size="md" onClick={() => setDeletingAdmin(null)}>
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
