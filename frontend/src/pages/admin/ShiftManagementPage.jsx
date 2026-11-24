import React, { useState, useEffect } from 'react';
import { api } from '../../services/api';
import { Button } from '../../components/common/Button';
import { Modal } from '../../components/common/Modal';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { EmptyState } from '../../components/common/EmptyState';
import {
  Clock,
  Plus,
  Edit2,
  Power,
  RefreshCw,
  AlertCircle,
  Sun,
  Sunset,
  Moon,
  Trash2,
  ShieldAlert,
} from 'lucide-react';

export function ShiftManagementPage() {
  const [shifts, setShifts] = useState([]);
  const [loading, setLoading] = useState(true);

  // Add/Edit Modal
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingShift, setEditingShift] = useState(null);
  const [shiftName, setShiftName] = useState('');
  const [shiftCode, setShiftCode] = useState('');
  const [startTime, setStartTime] = useState('06:00');
  const [endTime, setEndTime] = useState('14:00');
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState('');
  const [successNotice, setSuccessNotice] = useState('');

  // Delete Modal
  const [deletingShift, setDeletingShift] = useState(null);
  const [deleteLoading, setDeleteLoading] = useState(false);
  const [deleteError, setDeleteError] = useState('');

  const fetchShifts = async () => {
    setLoading(true);
    try {
      const data = await api.getAllShifts();
      setShifts(data);
    } catch {
      setShifts([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchShifts();
  }, []);

  const openAddModal = () => {
    setEditingShift(null);
    setShiftName('');
    setShiftCode('');
    setStartTime('06:00');
    setEndTime('14:00');
    setModalError('');
    setIsModalOpen(true);
  };

  const openEditModal = (s) => {
    setEditingShift(s);
    setShiftName(s.shift_name);
    setShiftCode(s.shift_code);
    setStartTime(s.start_time);
    setEndTime(s.end_time);
    setModalError('');
    setIsModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setModalError('');
    setSuccessNotice('');

    if (!shiftName.trim() || !shiftCode.trim() || !startTime || !endTime) {
      setModalError('All fields are required.');
      return;
    }

    setSubmitting(true);
    try {
      if (editingShift) {
        await api.updateShift(editingShift.id, {
          shift_name: shiftName.trim(),
          shift_code: shiftCode.trim().toUpperCase(),
          start_time: startTime,
          end_time: endTime,
        });
        setSuccessNotice(`Shift '${shiftName.trim()} (${shiftCode.trim().toUpperCase()})' updated successfully.`);
      } else {
        await api.createShift({
          shift_name: shiftName.trim(),
          shift_code: shiftCode.trim().toUpperCase(),
          start_time: startTime,
          end_time: endTime,
        });
        setSuccessNotice(`Shift '${shiftName.trim()} (${shiftCode.trim().toUpperCase()})' created successfully.`);
      }
      setIsModalOpen(false);
      fetchShifts();
    } catch (err) {
      setModalError(err.message || 'Operation failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleStatus = async (s) => {
    const newStatus = !s.is_active;
    const confirmMsg = newStatus
      ? `Reactivate Shift '${s.shift_name} (${s.shift_code})'?`
      : `Deactivate Shift '${s.shift_name} (${s.shift_code})'? Historical logs will remain preserved.`;

    if (!window.confirm(confirmMsg)) return;

    try {
      await api.setShiftStatus(s.id, newStatus);
      fetchShifts();
    } catch (err) {
      alert(err.message || 'Failed to update shift status.');
    }
  };

  const handleOpenDeleteModal = (s) => {
    setDeletingShift(s);
    setDeleteError('');
  };

  const handleConfirmDelete = async () => {
    if (!deletingShift) return;
    setDeleteLoading(true);
    setDeleteError('');
    try {
      const res = await api.deleteShift(deletingShift.id);
      setSuccessNotice(res.message || `Shift '${deletingShift.shift_name}' deleted successfully.`);
      setDeletingShift(null);
      fetchShifts();
    } catch (err) {
      setDeleteError(err.message || 'Failed to delete shift.');
    } finally {
      setDeleteLoading(false);
    }
  };

  const handleDeactivateInstead = async () => {
    if (!deletingShift) return;
    try {
      await api.setShiftStatus(deletingShift.id, false);
      setSuccessNotice(`Shift '${deletingShift.shift_name}' deactivated successfully.`);
      setDeletingShift(null);
      fetchShifts();
    } catch (err) {
      setDeleteError(err.message || 'Failed to deactivate shift.');
    }
  };

  const getShiftIcon = (code) => {
    switch (code) {
      case 'A':
        return <Sun className="w-4 h-4 text-amber-500" />;
      case 'B':
        return <Sunset className="w-4 h-4 text-orange-500" />;
      case 'C':
        return <Moon className="w-4 h-4 text-indigo-500" />;
      default:
        return <Clock className="w-4 h-4 text-primary" />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-app-text tracking-tight">Shift Configuration Management</h2>
          <p className="text-xs text-app-muted mt-0.5">
            Database-driven shift definitions, timing windows, and active shift rosters across plant operations.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <Button
            type="button"
            variant="secondary"
            size="sm"
            icon={RefreshCw}
            onClick={fetchShifts}
          >
            Refresh
          </Button>

          <Button
            type="button"
            variant="primary"
            size="md"
            icon={Plus}
            onClick={openAddModal}
          >
            Add Shift Definition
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

      {/* Shifts Table */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-app-border bg-gray-50/50 flex items-center justify-between">
          <h3 className="font-bold text-sm text-app-text">Configured Plant Shifts ({shifts.length})</h3>
          <span className="text-xs text-app-muted">Shift A / B / C Standard &bull; Zero Hardcoding</span>
        </div>

        {loading ? (
          <LoadingSpinner message="Loading Shift configurations..." />
        ) : shifts.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title="No Shifts Configured"
              description="No shifts found in database."
              icon={Clock}
              action={
                <Button variant="primary" size="sm" icon={Plus} onClick={openAddModal}>
                  Add Shift
                </Button>
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-gray-50 text-app-muted border-b border-app-border uppercase tracking-wider text-[11px]">
                  <th className="py-3 px-4 font-semibold">ID</th>
                  <th className="py-3 px-4 font-semibold">Shift Name</th>
                  <th className="py-3 px-4 font-semibold">Shift Code</th>
                  <th className="py-3 px-4 font-semibold">Start Time</th>
                  <th className="py-3 px-4 font-semibold">End Time</th>
                  <th className="py-3 px-4 font-semibold">Status</th>
                  <th className="py-3 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-app-border text-app-text">
                {shifts.map((s) => (
                  <tr key={s.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="py-3 px-4 font-mono font-bold text-primary">#{s.id}</td>
                    <td className="py-3 px-4 font-semibold text-app-text">
                      <div className="flex items-center space-x-2">
                        {getShiftIcon(s.shift_code)}
                        <span>{s.shift_name} ({s.shift_code})</span>
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded text-xs font-mono font-bold bg-gray-100 text-gray-800 border border-gray-300">
                        {s.shift_code}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono font-medium">{s.start_time}</td>
                    <td className="py-3 px-4 font-mono font-medium">{s.end_time}</td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold ${
                        s.is_active
                          ? 'bg-green-50 text-green-700 border border-green-200'
                          : 'bg-red-50 text-red-700 border border-red-200'
                      }`}>
                        {s.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap space-x-2">
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        icon={Edit2}
                        onClick={() => openEditModal(s)}
                        className="text-[11px] py-1"
                      >
                        Edit
                      </Button>
                      <Button
                        type="button"
                        variant={s.is_active ? 'danger' : 'action'}
                        size="sm"
                        icon={Power}
                        onClick={() => handleToggleStatus(s)}
                        className="text-[11px] py-1"
                      >
                        {s.is_active ? 'Deactivate' : 'Activate'}
                      </Button>
                      <Button
                        type="button"
                        variant="danger"
                        size="sm"
                        icon={Trash2}
                        onClick={() => handleOpenDeleteModal(s)}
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

      {/* Add / Edit Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={editingShift ? 'Edit Shift Configuration' : 'Add Shift Configuration'}
        subtitle="Manage operating shift timing and identifier code"
        maxWidth="max-w-md"
      >
        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          {modalError && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-status-error flex items-start space-x-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{modalError}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Shift Name <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              value={shiftName}
              onChange={(e) => setShiftName(e.target.value)}
              placeholder="e.g. First Shift"
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Shift Code <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              value={shiftCode}
              onChange={(e) => setShiftCode(e.target.value.toUpperCase())}
              placeholder="e.g. A"
              maxLength={5}
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary uppercase font-mono"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-app-text mb-1">
                Start Time <span className="text-red-500">*</span>
              </label>
              <input
                type="time"
                required
                value={startTime}
                onChange={(e) => setStartTime(e.target.value)}
                className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary font-mono"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-app-text mb-1">
                End Time <span className="text-red-500">*</span>
              </label>
              <input
                type="time"
                required
                value={endTime}
                onChange={(e) => setEndTime(e.target.value)}
                className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary font-mono"
              />
            </div>
          </div>

          <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
            <Button type="button" variant="secondary" size="md" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" loading={submitting}>
              {editingShift ? 'Save Changes' : 'Create Shift'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Modal */}
      {deletingShift && (
        <Modal
          isOpen={Boolean(deletingShift)}
          onClose={() => setDeletingShift(null)}
          title="Delete Shift Definition"
          subtitle="Verification of shift dependencies and historical protection"
          maxWidth="max-w-md"
        >
          <div className="space-y-4 text-xs">
            {deleteError && (
              <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-status-error flex items-start space-x-2">
                <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                <span>{deleteError}</span>
              </div>
            )}

            <div className="p-3.5 rounded-lg bg-gray-50 border border-app-border space-y-2">
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Shift Name:</span>
                <span className="font-bold text-app-text">{deletingShift.shift_name}</span>
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Shift Code:</span>
                <span className="font-mono font-bold px-1.5 py-0.5 rounded bg-gray-200 text-gray-800">
                  {deletingShift.shift_code}
                </span>
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Operating Window:</span>
                <span className="font-mono font-semibold">{deletingShift.start_time} &ndash; {deletingShift.end_time}</span>
              </div>
              <div className="flex justify-between items-center text-xs border-t border-app-border pt-2">
                <span className="text-app-muted font-medium">Historical Shift Logs:</span>
                <span className={`font-bold ${deletingShift.historical_logs_count > 0 ? 'text-amber-700' : 'text-gray-600'}`}>
                  {deletingShift.historical_logs_count || 0} records
                </span>
              </div>
            </div>

            <p className="text-xs text-app-muted">
              Are you sure you want to delete this shift? Please review its historical usage before proceeding.
            </p>

            {deletingShift.historical_logs_count > 0 ? (
              <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 space-y-2">
                <div className="flex items-start space-x-2">
                  <ShieldAlert className="w-4 h-4 text-amber-700 flex-shrink-0 mt-0.5" />
                  <p className="font-semibold text-[11px] leading-tight">
                    This shift cannot be permanently deleted because historical shift logs are associated with it. You can deactivate this shift instead.
                  </p>
                </div>
                <div className="pt-2 flex justify-end">
                  <Button
                    type="button"
                    variant="danger"
                    size="sm"
                    icon={Power}
                    onClick={handleDeactivateInstead}
                    className="text-[11px] py-1"
                  >
                    Deactivate Shift Instead
                  </Button>
                </div>
              </div>
            ) : null}

            <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
              <Button type="button" variant="secondary" size="md" onClick={() => setDeletingShift(null)}>
                Cancel
              </Button>
              {deletingShift.historical_logs_count === 0 && (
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
              )}
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
