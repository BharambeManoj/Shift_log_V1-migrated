import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { LogDetailModal } from '../../pages/supervisor/LogDetailModal';
import { LogFormModal } from '../../pages/supervisor/LogFormModal';
import {
  Sun,
  Sunset,
  Moon,
  Clock,
  Eye,
  Edit2,
  Mail,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  User,
  Building2,
  Layers,
  ChevronRight,
  ShieldAlert,
} from 'lucide-react';

export function TodayShiftLogsSection({
  isAdmin = false,
  subDepartmentId = null,
  filterParams = {},
  onLogUpdated = null,
  showHeader = true,
  compactDesktop = false,
}) {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Selected Log Detail Modal
  const [selectedLogId, setSelectedLogId] = useState(null);
  const [detailLog, setDetailLog] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // Edit Modal State
  const [editingLog, setEditingLog] = useState(null);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);

  // Email Action state
  const [emailingLogId, setEmailingLogId] = useState(null);
  const [emailStatus, setEmailStatus] = useState('');

  // Quick Acknowledge state
  const [acknowledgingId, setAcknowledgingId] = useState(null);

  // Compute normalized filter params
  const filterKey = JSON.stringify({
    ...filterParams,
    sub_department_id: subDepartmentId || filterParams.sub_department_id || undefined,
  });

  const fetchTodayShifts = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const activeParams = JSON.parse(filterKey);
      const res = await api.getTodayShifts(activeParams);
      setData(res);
    } catch (err) {
      setError(err.message || "Failed to load today's shift logs.");
    } finally {
      setLoading(false);
    }
  }, [filterKey]);

  useEffect(() => {
    fetchTodayShifts();
  }, [fetchTodayShifts]);

  const handleOpenDetail = async (logId) => {
    setSelectedLogId(logId);
    setDetailLoading(true);
    try {
      const fullLog = await api.getShiftLog(logId);
      setDetailLog(fullLog);
    } catch (err) {
      alert(err.message || 'Failed to fetch shift log details.');
      setSelectedLogId(null);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleCloseDetail = () => {
    setSelectedLogId(null);
    setDetailLog(null);
  };

  const handleOpenEdit = async (logId) => {
    try {
      const fullLog = await api.getShiftLog(logId);
      setEditingLog(fullLog);
      setIsEditModalOpen(true);
    } catch (err) {
      alert(err.message || 'Failed to load shift log for editing.');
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
      alert(err.message || 'Failed to prepare email draft.');
    } finally {
      setEmailingLogId(null);
    }
  };

  const handleQuickAcknowledge = async (logId) => {
    setAcknowledgingId(logId);
    try {
      await api.acknowledgeHandover(logId, {
        notes: 'Handover acknowledged directly from Today Shift dashboard',
      });
      fetchTodayShifts();
      if (onLogUpdated) onLogUpdated();
    } catch (err) {
      alert(err.message || 'Failed to acknowledge handover.');
    } finally {
      setAcknowledgingId(null);
    }
  };

  const getShiftIcon = (code) => {
    switch (code) {
      case 'A':
        return <Sun className="w-5 h-5 text-amber-500" />;
      case 'B':
        return <Sunset className="w-5 h-5 text-orange-500" />;
      case 'C':
        return <Moon className="w-5 h-5 text-indigo-500" />;
      default:
        return <Clock className="w-5 h-5 text-primary" />;
    }
  };

  const getOutcomeBadge = (outcome) => {
    if (outcome === 'Achieved') {
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
          <CheckCircle2 className="w-3 h-3 mr-1 text-emerald-600" />
          Achieved
        </span>
      );
    }
    if (outcome === 'Not Achieved') {
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
          <AlertTriangle className="w-3 h-3 mr-1 text-rose-600" />
          Not Achieved
        </span>
      );
    }
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-gray-100 text-gray-600 border border-gray-200">
        No Logs
      </span>
    );
  };

  const getAckBadge = (status) => {
    if (status === 'Acknowledged') {
      return (
        <span
          className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-200"
          title="Handover Accepted"
        >
          <CheckCircle2 className="w-3 h-3 mr-1 text-emerald-600" />
          Handover Accepted
        </span>
      );
    }
    if (status === 'Pending') {
      return (
        <span
          className="inline-flex items-center px-2 py-0.5 rounded-full text-[10.5px] font-bold bg-amber-50 text-amber-900 border border-amber-300"
          title="Handover Pending"
        >
          <Clock className="w-3 h-3 mr-1 text-amber-600" />
          Handover Pending
        </span>
      );
    }
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-medium bg-gray-100 text-gray-500 border border-gray-200">
        No Handover
      </span>
    );
  };

  return (
    <div className={compactDesktop ? "h-full flex flex-col min-h-0" : "space-y-4"}>
      {/* Section Header */}
      {showHeader && (
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-white p-4 rounded-xl border border-app-border shadow-sm flex-shrink-0">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-lg bg-primary/10 text-primary">
              <Layers className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="text-base sm:text-lg font-bold text-app-text tracking-tight">Today's Shift Logs</h3>
                {data?.date && (
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-primary/10 text-primary border border-primary/20">
                    {data.date}
                  </span>
                )}
              </div>
              <p className="text-xs text-app-muted mt-0.5">
                Fixed 3-shift operational performance, KPI measurement direction, and handover traceability.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={fetchTodayShifts}
            disabled={loading}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg border border-app-border bg-gray-50 hover:bg-gray-100 text-app-text transition-colors disabled:opacity-50 self-start sm:self-center"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh Shifts</span>
          </button>
        </div>
      )}

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-status-error text-xs flex items-center justify-between flex-shrink-0 mb-2">
          <span>{error}</span>
          <button onClick={fetchTodayShifts} className="underline font-semibold ml-2">Retry</button>
        </div>
      )}

      {emailStatus && (
        <div className="p-2 sm:p-2.5 rounded-lg bg-green-50 border border-green-200 text-primary text-xs flex items-center justify-between flex-shrink-0 mb-2">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 text-action shrink-0" />
            <span>{emailStatus}</span>
          </div>
          <button
            onClick={() => setEmailStatus('')}
            className="text-primary hover:underline text-[11px] font-medium ml-2"
          >
            Dismiss
          </button>
        </div>
      )}

      {loading && !data && (
        <div className="flex-1 flex items-center justify-center py-12">
          <LoadingSpinner message="Querying live shift logs across production lines..." />
        </div>
      )}

      {/* Exactly THREE Main Cards: A, B, C */}
      {data && (
        <div className={compactDesktop ? "grid grid-cols-1 lg:grid-cols-3 gap-3 flex-1 min-h-0 h-full" : "grid grid-cols-1 lg:grid-cols-3 gap-6"}>
          {data.shifts.map((shift) => {
            const hasLogs = shift.records && shift.records.length > 0;
            const summary = shift.performance_summary;

            return (
              <div
                key={shift.shift_code}
                className={`card flex flex-col h-full min-h-0 overflow-hidden border transition-all shadow-sm ${
                  summary.overall_outcome === 'Achieved'
                    ? 'border-t-4 border-t-emerald-500'
                    : summary.overall_outcome === 'Not Achieved'
                    ? 'border-t-4 border-t-rose-500'
                    : 'border-t-4 border-t-gray-300'
                }`}
              >
                {/* Card Header: Shift Info & Timings */}
                <div className="p-2.5 sm:px-3 sm:py-2 border-b border-app-border bg-gray-50/80 flex-shrink-0">
                  <div className="flex items-start justify-between gap-1.5">
                    <div className="flex items-center space-x-2">
                      <div className="p-1.5 rounded-lg bg-white shadow-sm border border-app-border">
                        {getShiftIcon(shift.shift_code)}
                      </div>
                      <div>
                        <div className="flex items-center space-x-1.5">
                          <h4 className="font-bold text-xs sm:text-sm text-app-text">{shift.shift_name}</h4>
                          <span className="font-mono text-[10px] font-extrabold px-1.5 py-0.2 rounded bg-gray-200 text-gray-800">
                            {shift.shift_code}
                          </span>
                        </div>
                        <div className="flex items-center space-x-1 text-[10.5px] text-app-muted mt-0.5">
                          <Clock className="w-3 h-3 text-app-muted" />
                          <span className="font-mono font-medium">{shift.start_time} &ndash; {shift.end_time}</span>
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-1 flex-shrink-0">
                      {getOutcomeBadge(summary.overall_outcome)}
                      {getAckBadge(summary.acknowledgement_status, summary.next_supervisor_name)}
                    </div>
                  </div>

                  {/* Summary KPI Strip */}
                  <div className="grid grid-cols-3 gap-1.5 mt-2 pt-1.5 border-t border-app-border/60 text-center">
                    <div className="bg-white py-0.5 px-1.5 rounded border border-app-border/80">
                      <span className="block text-[9px] text-app-muted font-medium uppercase tracking-wider">KPIs</span>
                      <span className="text-[11px] font-bold text-app-text">{summary.total_kpis}</span>
                    </div>
                    <div className="bg-emerald-50/60 py-0.5 px-1.5 rounded border border-emerald-200/80">
                      <span className="block text-[9px] text-emerald-800 font-medium uppercase tracking-wider">Achieved</span>
                      <span className="text-[11px] font-bold text-emerald-700">{summary.achieved_kpis}</span>
                    </div>
                    <div className="bg-rose-50/60 py-0.5 px-1.5 rounded border border-rose-200/80">
                      <span className="block text-[9px] text-rose-800 font-medium uppercase tracking-wider">Missed</span>
                      <span className="text-[11px] font-bold text-rose-700">{summary.unachieved_kpis}</span>
                    </div>
                  </div>
                </div>

                {/* Card Content: Scrollable Shift Records */}
                <div className="flex-1 overflow-y-auto p-2 sm:p-2.5 space-y-2 min-h-0">
                  {!hasLogs ? (
                    <div className="h-full flex flex-col items-center justify-center py-6 px-3 text-center">
                      <Clock className="w-6 h-6 text-gray-300 mx-auto mb-1.5" />
                      <p className="text-xs font-semibold text-gray-500">No shift logs recorded today</p>
                      <p className="text-[10.5px] text-gray-400 mt-0.5">Logs submitted for Shift {shift.shift_code} will appear here.</p>
                    </div>
                  ) : (
                    shift.records.map((rec) => {
                      const isAcknowledged = rec.handover_status === 'acknowledged' || !!rec.acknowledged_by_name;
                      const canEdit = isAdmin || !isAcknowledged;
                      const canAcknowledge =
                        !isAcknowledged &&
                        (isAdmin ||
                          (user?.role === 'supervisor' &&
                            (!rec.acknowledge_to_supervisor_id || rec.acknowledge_to_supervisor_id === user?.id)));

                      return (
                        <div
                          key={rec.id}
                          className="rounded-lg border border-app-border bg-white p-2 sm:p-2.5 space-y-2 text-xs shadow-none"
                        >
                          {/* Supervisor & Sub-Department Details + Action Buttons */}
                          <div className="flex items-center justify-between gap-1 pb-1.5 border-b border-app-border/70">
                            <div className="min-w-0 flex-1">
                              <div className="flex items-center space-x-1 font-bold text-app-text truncate">
                                <Building2 className="w-3.5 h-3.5 text-primary flex-shrink-0" />
                                <span className="truncate text-xs">{rec.sub_department_name || rec.department_name || 'Sub-Department'}</span>
                              </div>
                              <div className="flex items-center space-x-1 text-[10.5px] text-app-muted truncate mt-0.5">
                                <User className="w-3 h-3 text-app-muted flex-shrink-0" />
                                <span className="truncate">Supervisor: <strong className="text-app-text">{rec.supervisor_name}</strong></span>
                                {rec.responsible_person && (
                                  <span className="text-gray-400 truncate">&bull; PIC: {rec.responsible_person}</span>
                                )}
                              </div>
                            </div>

                            {/* Aligned Action Buttons: Mail, View, Edit */}
                            <div className="flex items-center space-x-1 flex-shrink-0">
                              {/* Mail Button */}
                              <button
                                type="button"
                                disabled={emailingLogId === rec.id}
                                onClick={() => handleEmailLog(rec.id)}
                                className="inline-flex items-center justify-center p-1.5 rounded-md text-cyan-700 bg-cyan-50/80 hover:bg-cyan-100 border border-cyan-200 transition-colors disabled:opacity-50"
                                title="Compose Outlook Email"
                              >
                                <Mail className={`w-3.5 h-3.5 ${emailingLogId === rec.id ? 'animate-pulse' : ''}`} />
                              </button>

                              {/* View Button */}
                              <button
                                type="button"
                                onClick={() => handleOpenDetail(rec.id)}
                                className="inline-flex items-center justify-center space-x-1 px-2 py-1 rounded-md text-xs font-semibold bg-gray-50 hover:bg-primary/10 hover:text-primary text-app-text border border-app-border transition-colors"
                                title="View Details & Handover"
                              >
                                <Eye className="w-3.5 h-3.5 text-primary" />
                                <span>View</span>
                              </button>

                              {/* Edit Button */}
                              {canEdit && (
                                <button
                                  type="button"
                                  onClick={() => handleOpenEdit(rec.id)}
                                  className="inline-flex items-center justify-center p-1.5 rounded-md text-amber-700 bg-amber-50/80 hover:bg-amber-100 border border-amber-200 transition-colors"
                                  title="Edit Shift Log / KPIs"
                                >
                                  <Edit2 className="w-3.5 h-3.5" />
                                </button>
                              )}
                            </div>
                          </div>

                          {/* Handover & Next Supervisor Traceability (Clean, Non-Colliding Layout) */}
                          <div className="rounded-lg bg-slate-50 border border-slate-200/90 p-2 text-xs space-y-1.5">
                            <div className="flex items-center justify-between gap-1 flex-wrap">
                              <div className="flex items-center space-x-1 min-w-0">
                                <span className="text-[10px] font-bold text-app-muted uppercase tracking-wider flex-shrink-0">Next Handover:</span>
                                <span className="font-bold text-slate-800 truncate text-[11px] flex items-center">
                                  <User className="w-3 h-3 mr-1 text-primary shrink-0" />
                                  <span className="truncate">{rec.next_supervisor_name || rec.acknowledge_to_name || rec.acknowledged_by_name || 'Unassigned'}</span>
                                </span>
                              </div>

                              <div className="shrink-0">
                                {rec.handover_status === 'acknowledged' ? (
                                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-300">
                                    <CheckCircle2 className="w-3 h-3 mr-1 text-emerald-600" />
                                    Accepted
                                  </span>
                                ) : rec.handover_status === 'pending' ? (
                                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-900 border border-amber-300">
                                    <Clock className="w-3 h-3 mr-1 text-amber-600" />
                                    Pending
                                  </span>
                                ) : (
                                  <span className="text-[10px] text-gray-500 font-medium">Standard Log</span>
                                )}
                              </div>
                            </div>

                            {/* Direct Acknowledge Action Strip when Eligible */}
                            {rec.handover_status === 'pending' && canAcknowledge && (
                              <div className="pt-1.5 border-t border-slate-200/80 flex items-center justify-between gap-2">
                                <span className="text-[10.5px] text-amber-800 font-medium">
                                  Awaiting your acknowledgement
                                </span>
                                <button
                                  type="button"
                                  disabled={acknowledgingId === rec.id}
                                  onClick={() => handleQuickAcknowledge(rec.id)}
                                  className="inline-flex items-center px-2.5 py-1 rounded-md text-[11px] font-bold bg-emerald-600 hover:bg-emerald-700 text-white shadow-sm transition-colors shrink-0"
                                  title="Acknowledge handover of this shift"
                                >
                                  <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                                  {acknowledgingId === rec.id ? 'Saving...' : 'Acknowledge'}
                                </button>
                              </div>
                            )}
                          </div>

                        {/* Briefing Snippet if Available */}
                        {rec.briefing_summary && (
                          <p className="text-[10px] text-gray-600 italic bg-gray-50 px-2 py-1 rounded border border-app-border/50 line-clamp-2">
                            "{rec.briefing_summary}"
                          </p>
                        )}

                        {/* Complete KPI Table */}
                        {rec.kpis && rec.kpis.length > 0 && (
                          <div className="overflow-x-auto rounded border border-app-border/80">
                            <table className="w-full text-left text-[10.5px]">
                              <thead>
                                <tr className="bg-gray-50 text-app-muted font-semibold uppercase tracking-wider text-[9px] border-b border-app-border/80">
                                  <th className="py-1 px-2">KPI Name</th>
                                  <th className="py-1 px-1.5 text-right">Target</th>
                                  <th className="py-1 px-1.5 text-right">Actual</th>
                                  <th className="py-1 px-2 text-center">Outcome</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-app-border/60 text-app-text font-medium">
                                {rec.kpis.map((kpi, kIdx) => {
                                  const isAchieved = kpi.outcome === 'achieved';
                                  return (
                                    <tr key={kpi.id || kIdx} className="hover:bg-gray-50/60 transition-colors">
                                      <td className="py-1 px-2 font-semibold text-app-text truncate max-w-[120px]">
                                        {kpi.kpi_name}
                                      </td>
                                      <td className="py-1 px-1.5 text-right font-mono text-gray-600">
                                        {kpi.target_value}
                                      </td>
                                      <td className="py-1 px-1.5 text-right font-mono font-bold text-gray-900">
                                        {kpi.actual_value}
                                      </td>
                                      <td className="py-1 px-2 text-center">
                                        <span
                                          className={`inline-flex items-center px-1.5 py-0.2 rounded text-[9px] font-bold ${
                                            isAchieved
                                              ? 'bg-emerald-100/90 text-emerald-800'
                                              : 'bg-rose-100/90 text-rose-800'
                                          }`}
                                        >
                                          {isAchieved ? 'Achieved' : 'Not Achieved'}
                                        </span>
                                      </td>
                                    </tr>
                                  );
                                })}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </div>
                    );
                  })
                  )}
                </div>

                {/* Card Footer: Fixed Shift indicator */}
                <div className="px-3 py-1.5 bg-gray-50/70 border-t border-app-border text-[10px] text-app-muted flex items-center justify-between flex-shrink-0">
                  <span>Shift Records: <strong className="text-app-text">{shift.records.length}</strong></span>
                  <span className="font-mono uppercase font-bold text-gray-600">Shift {shift.shift_code}</span>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Log Detail Modal */}
      {selectedLogId && detailLog && (
        <LogDetailModal
          isOpen={Boolean(selectedLogId)}
          onClose={handleCloseDetail}
          log={detailLog}
          isAdmin={isAdmin}
          onCommentAdded={() => {
            fetchTodayShifts();
            if (onLogUpdated) onLogUpdated();
          }}
          onAcknowledged={() => {
            fetchTodayShifts();
            if (onLogUpdated) onLogUpdated();
          }}
        />
      )}

      {/* Log Form Modal for Edit */}
      {isEditModalOpen && editingLog && (
        <LogFormModal
          isOpen={isEditModalOpen}
          onClose={() => {
            setIsEditModalOpen(false);
            setEditingLog(null);
          }}
          onSuccess={() => {
            setIsEditModalOpen(false);
            setEditingLog(null);
            fetchTodayShifts();
            if (onLogUpdated) onLogUpdated();
          }}
          editLog={editingLog}
        />
      )}
    </div>
  );
}
