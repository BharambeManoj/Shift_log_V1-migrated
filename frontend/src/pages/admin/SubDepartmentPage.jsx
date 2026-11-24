import React, { useState, useEffect } from 'react';
import { api } from '../../services/api';
import { Button } from '../../components/common/Button';
import { Modal } from '../../components/common/Modal';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { EmptyState } from '../../components/common/EmptyState';
import {
  FolderTree,
  Building2,
  Plus,
  Edit2,
  Power,
  RefreshCw,
  AlertCircle,
  Filter,
  Trash2,
} from 'lucide-react';

export function SubDepartmentPage() {
  const [subDepartments, setSubDepartments] = useState([]);
  const [mainDepartments, setMainDepartments] = useState([]);
  const [selectedMainDept, setSelectedMainDept] = useState('');
  const [loading, setLoading] = useState(true);

  // Add/Edit Modal
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingSub, setEditingSub] = useState(null);
  const [mainDeptId, setMainDeptId] = useState('');
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState('');
  const [successNotice, setSuccessNotice] = useState('');

  // Delete Modal
  const [deletingSub, setDeletingSub] = useState(null);
  const [deleteLoading, setDeleteLoading] = useState(false);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [subs, mains] = await Promise.all([
        api.getAllSubDepartments({ main_department_id: selectedMainDept || undefined }),
        api.getAllMainDepartments(),
      ]);
      setSubDepartments(subs);
      setMainDepartments(mains);
    } catch {
      setSubDepartments([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [selectedMainDept]);

  const openAddModal = () => {
    setEditingSub(null);
    setMainDeptId(selectedMainDept || (mainDepartments[0]?.id ? String(mainDepartments[0].id) : ''));
    setName('');
    setDescription('');
    setModalError('');
    setIsModalOpen(true);
  };

  const openEditModal = (sub) => {
    setEditingSub(sub);
    setMainDeptId(String(sub.main_department_id));
    setName(sub.name);
    setDescription(sub.description || '');
    setModalError('');
    setIsModalOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setModalError('');
    setSuccessNotice('');

    if (!mainDeptId) {
      setModalError('Please select a parent Main Department.');
      return;
    }
    if (!name.trim()) {
      setModalError('Sub-Department name is required.');
      return;
    }

    setSubmitting(true);
    try {
      if (editingSub) {
        await api.updateSubDepartment(editingSub.id, {
          name: name.trim(),
          description: description.trim() || undefined,
        });
        setSuccessNotice(`Sub-Department '${name.trim()}' updated successfully.`);
      } else {
        await api.createSubDepartment({
          main_department_id: Number(mainDeptId),
          name: name.trim(),
          description: description.trim() || undefined,
        });
        setSuccessNotice(`Sub-Department '${name.trim()}' created successfully.`);
      }
      setIsModalOpen(false);
      fetchData();
    } catch (err) {
      setModalError(err.message || 'Operation failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleStatus = async (sub) => {
    const newStatus = !sub.is_active;
    const confirmMsg = newStatus
      ? `Reactivate Sub-Department '${sub.name}'?`
      : `Deactivate Sub-Department '${sub.name}'? Historical shift logs remain completely intact.`;

    if (!window.confirm(confirmMsg)) return;

    try {
      await api.setSubDepartmentStatus(sub.id, newStatus);
      fetchData();
    } catch (err) {
      alert(err.message || 'Failed to update sub-department status.');
    }
  };

  const handleDelete = (sub) => {
    setDeletingSub(sub);
  };

  const handleConfirmDelete = async () => {
    if (!deletingSub) return;
    setDeleteLoading(true);
    try {
      const res = await api.deleteSubDepartment(deletingSub.id);
      setSuccessNotice(res.message || `Sub-Department '${deletingSub.name}' deleted.`);
      setDeletingSub(null);
      fetchData();
    } catch (err) {
      alert(err.message || 'Failed to delete sub-department.');
    } finally {
      setDeleteLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-app-text tracking-tight">Sub-Department Management</h2>
          <p className="text-xs text-app-muted mt-0.5">
            Operational sub-units where individual shift logs are recorded. Automatically accessible to parent Main Department supervisors.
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
            icon={Plus}
            onClick={openAddModal}
          >
            Add Sub-Department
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

      {/* Filter Bar */}
      <div className="card p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-white">
        <div className="flex items-center space-x-2 text-xs text-app-text font-semibold">
          <Filter className="w-4 h-4 text-app-muted" />
          <span>Filter by Main Department:</span>
        </div>
        <div className="w-full sm:w-72">
          <select
            value={selectedMainDept}
            onChange={(e) => setSelectedMainDept(e.target.value)}
            className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="">All Main Departments</option>
            {mainDepartments.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Sub-Departments Table */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-app-border bg-gray-50/50 flex items-center justify-between">
          <h3 className="font-bold text-sm text-app-text">Operational Sub-Departments ({subDepartments.length})</h3>
          <span className="text-xs text-app-muted">Direct Target of Shift Logs &bull; Zero Short Codes</span>
        </div>

        {loading ? (
          <LoadingSpinner message="Loading Sub-Departments..." />
        ) : subDepartments.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title="No Sub-Departments Found"
              description="No sub-departments match the current criteria."
              icon={FolderTree}
              action={
                <Button variant="primary" size="sm" icon={Plus} onClick={openAddModal}>
                  Add Sub-Department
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
                  <th className="py-3 px-4 font-semibold">Sub-Department Name</th>
                  <th className="py-3 px-4 font-semibold">Parent Main Department</th>
                  <th className="py-3 px-4 font-semibold">Description</th>
                  <th className="py-3 px-4 font-semibold">Status</th>
                  <th className="py-3 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-app-border text-app-text">
                {subDepartments.map((sub) => (
                  <tr key={sub.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="py-3 px-4 font-mono font-bold text-primary">#{sub.id}</td>
                    <td className="py-3 px-4 font-semibold text-app-text">
                      <div className="flex items-center space-x-2">
                        <FolderTree className="w-4 h-4 text-primary flex-shrink-0" />
                        <span>{sub.name}</span>
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-gray-100 text-gray-800 border border-gray-200">
                        <Building2 className="w-3 h-3 mr-1 text-app-muted" />
                        {sub.main_department_name || `Main Dept #${sub.main_department_id}`}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-app-muted max-w-xs truncate">{sub.description || '—'}</td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold ${
                        sub.is_active
                          ? 'bg-green-50 text-green-700 border border-green-200'
                          : 'bg-red-50 text-red-700 border border-red-200'
                      }`}>
                        {sub.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap space-x-1.5">
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        icon={Edit2}
                        onClick={() => openEditModal(sub)}
                        className="text-[11px] py-1"
                      >
                        Edit
                      </Button>
                      <Button
                        type="button"
                        variant={sub.is_active ? 'danger' : 'action'}
                        size="sm"
                        icon={Power}
                        onClick={() => handleToggleStatus(sub)}
                        className="text-[11px] py-1"
                      >
                        {sub.is_active ? 'Deactivate' : 'Activate'}
                      </Button>
                      <Button
                        type="button"
                        variant="danger"
                        size="sm"
                        icon={Trash2}
                        onClick={() => handleDelete(sub)}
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
        title={editingSub ? 'Edit Sub-Department' : 'Add Sub-Department'}
        subtitle="Operational sub-unit associated with a parent Main Department"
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
              Parent Main Department <span className="text-red-500">*</span>
            </label>
            <select
              disabled={!!editingSub}
              required
              value={mainDeptId}
              onChange={(e) => setMainDeptId(e.target.value)}
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary disabled:bg-gray-100"
            >
              <option value="">Select Main Department</option>
              {mainDepartments.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-app-text mb-1">
              Sub-Department Full Name <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Inbound Dock"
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
              placeholder="e.g. Raw materials receiving and inspection area"
              className="block w-full px-3 py-2 text-xs rounded-lg border border-app-border bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>

          <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
            <Button type="button" variant="secondary" size="md" onClick={() => setIsModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="md" loading={submitting}>
              {editingSub ? 'Save Changes' : 'Create Sub-Department'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Modal */}
      {deletingSub && (
        <Modal
          isOpen={Boolean(deletingSub)}
          onClose={() => setDeletingSub(null)}
          title="Delete Sub-Department"
          subtitle="Operational removal and historical data protection review"
          maxWidth="max-w-md"
        >
          <div className="space-y-4 text-xs">
            <div className="p-3.5 rounded-lg bg-gray-50 border border-app-border space-y-2">
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Sub-Department:</span>
                <span className="font-bold text-app-text">{deletingSub.name}</span>
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-app-muted">Parent Main Department:</span>
                <span className="font-bold text-gray-800">{deletingSub.main_department_name}</span>
              </div>
            </div>

            <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 leading-relaxed space-y-1">
              <p className="font-semibold text-xs">Operational Removal Notice:</p>
              <p className="text-[11px]">
                This Sub-Department will be removed from active operations. All historical shift logs, KPI records and audit trails will remain preserved.
              </p>
            </div>

            <div className="flex items-center justify-end space-x-3 pt-3 border-t border-app-border">
              <Button type="button" variant="secondary" size="md" onClick={() => setDeletingSub(null)}>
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
