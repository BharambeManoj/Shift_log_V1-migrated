import React, { useState, useEffect } from 'react';
import { api } from '../../services/api';
import { Button } from '../../components/common/Button';
import { Modal } from '../../components/common/Modal';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { EmptyState } from '../../components/common/EmptyState';
import {
  Building2,
  Plus,
  Edit2,
  Power,
  RefreshCw,
  AlertCircle,
  FolderTree,
  Trash2,
} from 'lucide-react';

export function MainDepartmentPage() {
  const [departments, setDepartments] = useState([]);
  const [loading, setLoading] = useState(true);

  // Add/Edit Modal
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingDept, setEditingDept] = useState(null);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState('');
  const [successNotice, setSuccessNotice] = useState('');

  // Delete Modal
  const [deletingDept, setDeletingDept] = useState(null);
  const [deleteLoading, setDeleteLoading] = useState(false);

  const fetchDepartments = async () => {
    setLoading(true);
    try {
      const data = await api.getAllMainDepartments();
      setDepartments(data);
    } catch {
      setDepartments([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDepartments();
  }, []);

  const openAddModal = () => {
    setEditingDept(null);
    setName('');
    setDescription('');
    setModalError('');
    setIsModalOpen(true);
  };

  const openEditModal = (dept) => {
    setEditingDept(dept);
    setName(dept.name);
    setDescription(dept.description || '');
    setModalError('');
    setIsModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setModalError('');
    setSuccessNotice('');

    if (!name.trim()) {
      setModalError('Department name is required.');
      return;
    }

    setSubmitting(true);
    try {
      if (editingDept) {
        await api.updateMainDepartment(editingDept.id, {
          name: name.trim(),
          description: description.trim() || undefined,
        });
        setSuccessNotice(`Main Department '${name.trim()}' updated successfully.`);
      } else {
        await api.createMainDepartment({
          name: name.trim(),
          description: description.trim() || undefined,
        });
        setSuccessNotice(`Main Department '${name.trim()}' created successfully.`);
      }
      setIsModalOpen(false);
      fetchDepartments();
    } catch (err) {
      setModalError(err.message || 'Operation failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleStatus = async (dept) => {
    const newStatus = !dept.is_active;
    const confirmMsg = newStatus
      ? `Reactivate Main Department '${dept.name}'?`
      : `Deactivate Main Department '${dept.name}'? Sub-departments and historical logs will be preserved.`;

    if (!window.confirm(confirmMsg)) return;

    try {
      await api.setMainDepartmentStatus(dept.id, newStatus);
      fetchDepartments();
    } catch (err) {
      alert(err.message || 'Failed to update department status.');
    }
  };

  const handleDelete = (dept) => {
    setDeletingDept(dept);
  };

  const handleConfirmDelete = async () => {
    if (!deletingDept) return;
    setDeleteLoading(true);
    try {
      const res = await api.deleteMainDepartment(deletingDept.id);
      setSuccessNotice(res.message || `Main Department '${deletingDept.name}' deleted.`);
      setDeletingDept(null);
      fetchDepartments();
    } catch (err) {
      alert(err.message || 'Failed to delete main department.');
    } finally {
      setDeleteLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-app-text tracking-tight">Main Department Management</h2>
          <p className="text-xs text-app-muted mt-0.5">
            Configure primary plant operational departments. Supervisors are assigned at the Main Department level.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <Button
            type="button"
            variant="secondary"
            size="sm"
            icon={RefreshCw}
            onClick={fetchDepartments}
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
            Add Main Department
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

      {/* Main Departments Table */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-app-border bg-gray-50/50 flex items-center justify-between">
          <h3 className="font-bold text-sm text-app-text">Configured Main Departments ({departments.length})</h3>
          <span className="text-xs text-app-muted">Full Names Only &bull; Zero Short Codes</span>
        </div>

        {loading ? (
          <LoadingSpinner message="Loading Main Departments..." />
        ) : departments.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title="No Main Departments"
              description="No main departments configured yet."
              icon={Building2}
              action={
                <Button variant="primary" size="sm" icon={Plus} onClick={openAddModal}>
                  Add Main Department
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
                  <th className="py-3 px-4 font-semibold">Main Department Name</th>
                  <th className="py-3 px-4 font-semibold">Description</th>
                  <th className="py-3 px-4 font-semibold text-center">Sub-Departments</th>
                  <th className="py-3 px-4 font-semibold">Status</th>
                  <th className="py-3 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-app-border text-app-text">
                {departments.map((dept) => (
                  <tr key={dept.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="py-3 px-4 font-mono font-bold text-primary">#{dept.id}</td>
                    <td className="py-3 px-4 font-semibold text-app-text">
                      <div className="flex items-center space-x-2">
                        <Building2 className="w-4 h-4 text-primary flex-shrink-0" />
                        <span>{dept.name}</span>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-app-muted max-w-xs truncate">{dept.description || '—'}</td>
                    <td className="py-3 px-4 text-center">
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-50 text-blue-700 border border-blue-200">
                        <FolderTree className="w-3 h-3 mr-1" />
                        {dept.sub_departments_count || 0}
                      </span>
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold ${
                        dept.is_active
                          ? 'bg-green-50 text-green-700 border border-green-200'
                          : 'bg-red-50 text-red-700 border border-red-200'
                      }`}>
                        {dept.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap space-x-1.5">
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        icon={Edit2}
                        onClick={() => openEditModal(dept)}
                        className="text-[11px] py-1"
                      >
                        Edit
                      </Button>
                      <Button
                        type="button"
                        variant={dept.is_active ? 'danger' : 'action'}
                        size="sm"
                        icon={Power}
                        onClick={() => handleToggleStatus(dept)}
                        className="text-[11px] py-1"
                      >
                        {dept.is_active ? 'Deactivate' : 'Activate'}
                      </Button>
                      <Button
                        type="button"
                        variant="danger"
                        size="sm"
                        icon={Trash2}
                        onClick={() => handleDelete(dept)}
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
        title={editingDept ? 'Edit Main Department' : 'Add Main Department'}
        subtitle="Full department name without abbreviation codes"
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
              Main Department Full Name <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Logistics Operations"
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Description (Optional)
            </label>
            <textarea
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="e.g. Primary warehouse intake and fulfillment facility"
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>

          <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
            <Button type="button" variant="secondary" size="md" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" loading={submitting}>
              {editingDept ? 'Save Changes' : 'Create Main Department'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Modal */}
      {deletingDept && (
        <Modal
          isOpen={Boolean(deletingDept)}
          onClose={() => setDeletingDept(null)}
          title="Delete Main Department"
          subtitle="Operational cascade and historical data retention review"
          maxWidth="max-w-md"
        >
          <div className="space-y-4 text-xs">
            <div className="p-3.5 rounded-lg bg-gray-50 border border-app-border space-y-2">
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Main Department:</span>
                <span className="font-bold text-app-text">{deletingDept.name}</span>
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Associated Sub-Departments:</span>
                <span className="font-bold text-gray-800">{deletingDept.sub_departments_count || 0}</span>
              </div>
            </div>

            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 leading-relaxed space-y-1">
              <p className="font-semibold text-xs">Operational Removal Notice:</p>
              <p className="text-[11px]">
                Deleting this Main Department will also remove its associated Sub-Departments and Supervisor accounts from active operations. All historical shift logs, KPI records, acknowledgement records and audit trails will be permanently preserved.
              </p>
            </div>

            <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
              <Button type="button" variant="secondary" size="md" onClick={() => setDeletingDept(null)}>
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
