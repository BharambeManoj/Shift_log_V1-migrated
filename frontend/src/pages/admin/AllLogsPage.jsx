import React, { useState, useEffect, useCallback } from 'react';
import { api } from '../../services/api';
import { Button } from '../../components/common/Button';
import { OutcomeBadge, HandoverBadge, ShiftBadge } from '../../components/common/Badge';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { EmptyState } from '../../components/common/EmptyState';
import { LogDetailModal } from '../supervisor/LogDetailModal';
import { LogFormModal } from '../supervisor/LogFormModal';
import {
  Filter,
  Eye,
  Edit2,
  Mail,
  RefreshCw,
  Search,
  ChevronLeft,
  ChevronRight,
  MessageSquare,
  CheckCircle2,
  Clock,
  Building2,
  FolderTree,
} from 'lucide-react';

export function AllLogsPage() {
  const [logs, setLogs] = useState([]);
  const [mainDepartments, setMainDepartments] = useState([]);
  const [subDepartments, setSubDepartments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  // Filters
  const [mainDeptFilter, setMainDeptFilter] = useState('');
  const [subDeptFilter, setSubDeptFilter] = useState('');
  const [dateFilter, setDateFilter] = useState('');
  const [shiftFilter, setShiftFilter] = useState('');
  const [outcomeFilter, setOutcomeFilter] = useState('');

  // Selected Log for detail modal
  const [detailLogId, setDetailLogId] = useState(null);
  const [detailLog, setDetailLog] = useState(null);

  // Edit Modal State
  const [editingLog, setEditingLog] = useState(null);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);

  // Email Action state
  const [emailingLogId, setEmailingLogId] = useState(null);
  const [emailStatus, setEmailStatus] = useState('');

  useEffect(() => {
    Promise.all([
      api.getAllMainDepartments().catch(() => []),
      api.getAllSubDepartments().catch(() => []),
    ]).then(([mains, subs]) => {
      setMainDepartments(mains || []);
      setSubDepartments(subs || []);
    });
  }, []);

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getShiftLogs({
        department_id: subDeptFilter ? Number(subDeptFilter) : undefined,
        shift_date: dateFilter || undefined,
        shift_type: shiftFilter || undefined,
        target_outcome: outcomeFilter || undefined,
        page,
        page_size: 20,
      });
      setLogs(res.items || []);
      setTotalCount(res.total || 0);
      setTotalPages(res.total_pages || 1);
    } catch {
      setLogs([]);
    } finally {
      setLoading(false);
    }
  }, [subDeptFilter, dateFilter, shiftFilter, outcomeFilter, page]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  const handleOpenDetail = async (id) => {
    setDetailLogId(id);
    try {
      const fullLog = await api.getShiftLog(id);
      setDetailLog(fullLog);
    } catch {
      setDetailLog(null);
    }
  };

  const handleOpenEdit = async (logItem) => {
    try {
      const fullLog = await api.getShiftLog(logItem.id);
      setEditingLog(fullLog);
      setIsEditModalOpen(true);
    } catch {
      setEditingLog(null);
    }
  };

  const handleEmailLog = async (logId) => {
    setEmailingLogId(logId);
    setEmailStatus('');
    try {
      const res = await api.openEmailDraft(logId);
      if (res.launched_in_outlook) {
        setEmailStatus('Shift log email composed directly in Desktop Outlook.');
      } else {
        setEmailStatus('Composing shift log email via mail client.');
      }
    } catch (err) {
      console.error('Failed to open email:', err);
    } finally {
      setEmailingLogId(null);
    }
  };

  const handleCommentAdded = async (logId) => {
    const updated = await api.getShiftLog(logId);
    setDetailLog(updated);
    fetchLogs();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-app-text tracking-tight">Shift &amp; KPI Records</h2>
          <p className="text-xs text-app-muted mt-0.5">
            Audit, inspect, and manage all operational shift records and KPIs across plant operations.
          </p>
        </div>

        <Button
          type="button"
          variant="secondary"
          size="sm"
          icon={RefreshCw}
          onClick={fetchLogs}
        >
          Refresh Data
        </Button>
      </div>

      {emailStatus && (
        <div className="p-3.5 rounded-lg bg-green-50 border border-green-200 text-primary text-xs flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 text-action" />
            <span>{emailStatus}</span>
          </div>
          <button onClick={() => setEmailStatus('')} className="text-primary hover:underline text-[11px]">
            Dismiss
          </button>
        </div>
      )}

      {/* Filter Bar */}
      <div className="card p-4">
        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          <span className="font-semibold text-app-text flex items-center">
            <Filter className="w-3.5 h-3.5 mr-1 text-app-muted" />
            Filters:
          </span>

          {/* Sub-Department filter */}
          <select
            value={subDeptFilter}
            onChange={(e) => {
              setSubDeptFilter(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-1.5 rounded-lg border border-app-border text-xs bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="">All Sub-Departments</option>
            {subDepartments.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name} {s.main_department_name ? `(${s.main_department_name})` : ''}
              </option>
            ))}
          </select>

          {/* Date filter */}
          <input
            type="date"
            value={dateFilter}
            onChange={(e) => {
              setDateFilter(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-1.5 rounded-lg border border-app-border text-xs bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
          />

          {/* Shift filter */}
          <select
            value={shiftFilter}
            onChange={(e) => {
              setShiftFilter(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-1.5 rounded-lg border border-app-border text-xs bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="">All Shifts</option>
            <option value="first">First Shift (A)</option>
            <option value="second">Second Shift (B)</option>
            <option value="third">Third Shift (C)</option>
          </select>

          {/* Outcome filter */}
          <select
            value={outcomeFilter}
            onChange={(e) => {
              setOutcomeFilter(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-1.5 rounded-lg border border-app-border text-xs bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="">All Target Outcomes</option>
            <option value="achieved">Achieved</option>
            <option value="not_achieved">Not Achieved</option>
          </select>

          {(subDeptFilter || dateFilter || shiftFilter || outcomeFilter) && (
            <button
              type="button"
              onClick={() => {
                setSubDeptFilter('');
                setDateFilter('');
                setShiftFilter('');
                setOutcomeFilter('');
                setPage(1);
              }}
              className="text-xs text-status-error hover:underline px-1.5"
            >
              Reset Filters
            </button>
          )}
        </div>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-app-border bg-gray-50/50 flex items-center justify-between">
          <h3 className="font-bold text-sm text-app-text">
            Recorded Shift Logs ({totalCount})
          </h3>
          <span className="text-xs text-app-muted">Page {page} of {totalPages}</span>
        </div>

        {loading ? (
          <LoadingSpinner message="Querying shift records..." />
        ) : logs.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title="No Logs Matching Filters"
              description="Adjust your search criteria or clear active filters to inspect recorded shift logs."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-gray-50 text-app-muted border-b border-app-border uppercase tracking-wider text-[11px]">
                  <th className="py-3 px-4 font-semibold">Log ID</th>
                  <th className="py-3 px-4 font-semibold">Sub-Department</th>
                  <th className="py-3 px-4 font-semibold">Shift Date</th>
                  <th className="py-3 px-4 font-semibold">Shift</th>
                  <th className="py-3 px-4 font-semibold">Supervisor</th>
                  <th className="py-3 px-4 font-semibold">KPIs</th>
                  <th className="py-3 px-4 font-semibold">Target Outcome</th>
                  <th className="py-3 px-4 font-semibold">Acknowledge Status</th>
                  <th className="py-3 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-app-border text-app-text">
                {logs.map((log) => {
                  const isAcknowledged =
                    log.handover_status === 'acknowledged' ||
                    !!log.acknowledged_by_name;
                  const canAdminEdit = !isAcknowledged;

                  return (
                    <tr key={log.id} className="hover:bg-gray-50/80 transition-colors">
                      <td className="py-3 px-4 font-mono font-bold text-primary whitespace-nowrap">
                        {log.log_id || `#${log.id}`}
                      </td>
                      <td className="py-3 px-4 font-medium whitespace-nowrap">
                        <div>{log.sub_department_name || log.department_name}</div>
                        {log.main_department_name && (
                          <div className="text-[10px] text-app-muted">{log.main_department_name}</div>
                        )}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">{log.shift_date}</td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <ShiftBadge shift={log.shift_type} />
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap font-medium">{log.supervisor_name}</td>
                      <td className="py-3 px-4 max-w-xs">
                        <div className="flex items-center space-x-1.5">
                          {log.kpi_count > 1 || log.task_count > 1 ? (
                            <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-bold bg-primary/10 text-primary shrink-0">
                              {log.kpi_count || log.task_count} KPIs
                            </span>
                          ) : null}
                          <span className="font-semibold truncate">
                            {log.kpi_name || log.task_description}
                          </span>
                        </div>
                        {log.target_value != null && (
                          <div className="text-app-muted text-[11px] font-mono truncate">
                            Target: {log.target_value} | Actual: {log.actual_value}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <OutcomeBadge outcome={log.target_outcome} />
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        {isAcknowledged ? (
                          <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-green-50 text-green-700 border border-green-200">
                            <CheckCircle2 className="w-3 h-3 mr-1 text-action" />
                            Acknowledged
                          </span>
                        ) : (
                          <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                            <Clock className="w-3 h-3 mr-1 text-accent" />
                            Pending
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right whitespace-nowrap space-x-1.5">
                        <button
                          type="button"
                          disabled={emailingLogId === log.id}
                          onClick={() => handleEmailLog(log.id)}
                          className="p-1.5 rounded-lg text-primary hover:bg-cyan-50 transition-colors disabled:opacity-50"
                          title="Compose Outlook Email"
                        >
                          <Mail className="w-4 h-4 text-cyan-600" />
                        </button>

                        <button
                          type="button"
                          onClick={() => handleOpenDetail(log.id)}
                          className="p-1.5 rounded-lg text-primary hover:bg-green-50 transition-colors"
                          title="Inspect Shift Log"
                        >
                          <Eye className="w-4 h-4" />
                        </button>

                        {canAdminEdit && (
                          <button
                            type="button"
                            onClick={() => handleOpenEdit(log)}
                            className="p-1.5 rounded-lg text-app-muted hover:text-accent hover:bg-orange-50 transition-colors"
                            title="Admin Edit Shift Log (Before Acknowledgement)"
                          >
                            <Edit2 className="w-4 h-4" />
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination controls */}
        {totalPages > 1 && (
          <div className="px-6 py-3 border-t border-app-border flex items-center justify-between text-xs">
            <Button
              variant="secondary"
              size="sm"
              icon={ChevronLeft}
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Previous
            </Button>
            <span className="text-app-muted">Page {page} of {totalPages}</span>
            <Button
              variant="secondary"
              size="sm"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            >
              Next
              <ChevronRight className="w-4 h-4 ml-1" />
            </Button>
          </div>
        )}
      </div>

      {/* Detail Modal with Admin Comment capability */}
      <LogDetailModal
        isOpen={!!detailLogId}
        onClose={() => setDetailLogId(null)}
        log={detailLog}
        isAdmin={true}
        onCommentAdded={handleCommentAdded}
      />

      {/* Admin Edit Modal (Allowed before acknowledgement) */}
      <LogFormModal
        isOpen={isEditModalOpen}
        onClose={() => {
          setIsEditModalOpen(false);
          setEditingLog(null);
        }}
        onSuccess={fetchLogs}
        editLog={editingLog}
      />
    </div>
  );
}
