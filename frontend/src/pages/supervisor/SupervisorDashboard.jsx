import React, { useState, useEffect, useCallback } from 'react';
import { useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import { Button } from '../../components/common/Button';
import { OutcomeBadge, ShiftBadge } from '../../components/common/Badge';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { EmptyState } from '../../components/common/EmptyState';
import { LogFormModal } from './LogFormModal';
import { LogDetailModal } from './LogDetailModal';
import { TodayShiftLogsSection } from '../../components/dashboard/TodayShiftLogsSection';
import {
  Plus,
  Filter,
  Eye,
  Edit2,
  Mail,
  RefreshCw,
  Building2,
  FolderTree,
  ChevronLeft,
  ChevronRight,
  CheckCircle2,
  Clock,
  Target,
  Calendar,
  ClipboardList,
} from 'lucide-react';

export function SupervisorDashboard({ mode }) {
  const { user } = useAuth();
  const location = useLocation();

  const isPreviousView =
    mode === 'previous' || location.pathname.includes('previous-logs');

  const getTodayDate = () => {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };

  const todayDate = getTodayDate();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  // Sub-departments for Today's shift filtering
  const [subDepartments, setSubDepartments] = useState([]);
  const [subDeptFilter, setSubDeptFilter] = useState('');

  // Filters (ONLY used in Previous Shift Logs view)
  const [dateFilter, setDateFilter] = useState('');
  const [shiftFilter, setShiftFilter] = useState('');
  const [outcomeFilter, setOutcomeFilter] = useState('');

  // Modals state
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingLog, setEditingLog] = useState(null);
  const [detailLogId, setDetailLogId] = useState(null);
  const [detailLog, setDetailLog] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [emailingLogId, setEmailingLogId] = useState(null);
  const [emailStatus, setEmailStatus] = useState('');
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const deptId = user?.main_department_id || user?.department_id;
    if (deptId) {
      api.getSubDepartments(deptId)
        .then((subs) => setSubDepartments(Array.isArray(subs) ? subs : []))
        .catch(() => setSubDepartments([]));
    }
  }, [user]);

  useEffect(() => {
    setPage(1);
  }, [isPreviousView]);

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    try {
      if (!isPreviousView) {
        const res = await api.getShiftLogs({
          shift_date: todayDate,
          page: 1,
          page_size: 15,
        });
        setLogs(res.items || []);
        setTotalCount(res.total || 0);
        setTotalPages(1);
      } else {
        const res = await api.getShiftLogs({
          shift_date: dateFilter || undefined,
          before_date: todayDate,
          shift_type: shiftFilter || undefined,
          target_outcome: outcomeFilter || undefined,
          page,
          page_size: 15,
        });
        setLogs(res.items || []);
        setTotalCount(res.total || 0);
        setTotalPages(res.total_pages || 1);
      }
    } catch {
      setLogs([]);
      setTotalCount(0);
      setTotalPages(1);
    } finally {
      setLoading(false);
    }
  }, [
    isPreviousView,
    todayDate,
    dateFilter,
    shiftFilter,
    outcomeFilter,
    page,
  ]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  const handleOpenDetail = async (id) => {
    setDetailLogId(id);
    setDetailLoading(true);
    try {
      const fullLog = await api.getShiftLog(id);
      setDetailLog(fullLog);
    } catch {
      setDetailLog(null);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleOpenEdit = async (logItem) => {
    try {
      const fullLog = await api.getShiftLog(logItem.id);
      setEditingLog(fullLog);
      setIsFormOpen(true);
    } catch {
      setEditingLog(null);
    }
  };

  const handleEmailLog = async (logId) => {
    if (emailingLogId === logId) return;
    setEmailingLogId(logId);
    setEmailStatus('');
    try {
      await api.downloadShiftLogEml(logId);
      setEmailStatus('Bosch Shift Log email generated successfully. Open the downloaded EML file in Outlook to review and send.');
    } catch (error) {
      alert(error.message || 'Failed to generate Bosch Shift Log EML file.');
    } finally {
      setEmailingLogId(null);
    }
  };

  const handleRefreshLogAndList = async (logId) => {
    const updated = await api.getShiftLog(logId);
    setDetailLog(updated);
    fetchLogs();
    setRefreshKey((k) => k + 1);
  };

  const handleRefreshAll = useCallback(() => {
    fetchLogs();
    setRefreshKey((k) => k + 1);
  }, [fetchLogs]);

  const allThreeTodayShiftsLogged = !isPreviousView && logs.length >= 3;

  // Single Unified Today's Shift Logs Dashboard for Supervisor
  if (!isPreviousView) {
    const todayFormatted = new Date().toLocaleDateString(undefined, {
      weekday: 'short',
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    });

    return (
      <div className="flex flex-col h-[calc(100vh-80px)] space-y-2.5">
        {/* Sleek, Single-Line Desktop Top Toolbar */}
        <div className="flex flex-wrap items-center justify-between gap-2 bg-white px-3.5 py-2 rounded-xl border border-app-border shadow-sm flex-shrink-0">
          {/* Left: Section Title, Date Badge & Department */}
          <div className="flex items-center space-x-2.5">
            <div className="p-1.5 rounded-lg bg-primary/10 text-primary">
              <ClipboardList className="w-4 h-4" />
            </div>
            <div className="flex items-center space-x-2">
              <h2 className="text-sm sm:text-base font-extrabold text-app-text tracking-tight flex items-center space-x-2">
                <span>Today's Shift Logs</span>
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold bg-primary/10 text-primary border border-primary/20">
                  <Calendar className="w-3 h-3 mr-1" />
                  {todayFormatted}
                </span>
                <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold bg-green-50 text-emerald-800 border border-green-200">
                  <Building2 className="w-3 h-3 mr-1 text-emerald-600" />
                  {user?.main_department_name || user?.department_name || 'My Department'}
                </span>
              </h2>
            </div>
          </div>

          {/* Right: Sub-Department, Register Shift Log & Refresh */}
          <div className="flex items-center space-x-2">
            {subDepartments.length > 0 && (
              <div className="relative">
                <select
                  value={subDeptFilter}
                  onChange={(e) => setSubDeptFilter(e.target.value)}
                  className="pl-7 pr-3 py-1.5 rounded-lg border border-app-border text-xs bg-gray-50/80 hover:bg-white text-app-text font-medium focus:outline-none focus:ring-1 focus:ring-primary transition-colors"
                >
                  <option value="">All Sub-Depts</option>
                  {subDepartments.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
                <FolderTree className="w-3.5 h-3.5 text-app-muted absolute left-2 top-2 pointer-events-none" />
              </div>
            )}

            {/* Register New Shift Log Action Button */}
            <Button
              type="button"
              variant="action"
              size="sm"
              icon={allThreeTodayShiftsLogged ? CheckCircle2 : Plus}
              disabled={allThreeTodayShiftsLogged}
              onClick={() => {
                setEditingLog(null);
                setIsFormOpen(true);
              }}
              className="text-xs shadow-sm font-bold"
            >
              {allThreeTodayShiftsLogged
                ? 'All 3 Logged'
                : 'Register Shift Log'}
            </Button>

            {/* Refresh button */}
            <button
              type="button"
              onClick={handleRefreshAll}
              title="Refresh Shifts"
              className="inline-flex items-center p-1.5 rounded-lg bg-gray-100 hover:bg-gray-200 text-app-text border border-app-border transition-colors"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* 3 Main Shift Cards Fills Viewport */}
        <div className="flex-1 min-h-0">
          <TodayShiftLogsSection
            onLogUpdated={fetchLogs}
            showHeader={false}
            compactDesktop={true}
            refreshTrigger={refreshKey}
            filterParams={subDeptFilter ? { sub_department_id: Number(subDeptFilter) } : {}}
          />
        </div>

        {/* Create / Edit Form Modal */}
        <LogFormModal
          isOpen={isFormOpen}
          onClose={() => {
            setIsFormOpen(false);
            setEditingLog(null);
          }}
          onSuccess={handleRefreshAll}
          editLog={editingLog}
          assignedDeptId={user?.main_department_id || user?.department_id}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Banner with Bosch Supergraphic Spectrum */}
      <div className="card relative overflow-hidden p-6 text-white shadow-lg border-0 bg-slate-900">
        <div
          className="absolute inset-0 bg-cover bg-center opacity-35"
          style={{ backgroundImage: `url('${import.meta.env.BASE_URL}bosch-supergraphic.png')` }}
        />
        <div className="absolute inset-0 bg-gradient-to-r from-slate-950/95 via-slate-900/80 to-slate-900/30 pointer-events-none" />
        <div className="absolute top-0 left-0 right-0 h-1 bosch-spectrum-bar" />

        <div className="relative z-10 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-cyan-300 text-xs font-semibold mb-1">
              <Building2 className="w-4 h-4 text-cyan-400" />
              <span>
                {user?.main_department_name || user?.department_name}
              </span>
            </div>
            <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-white">
              {isPreviousView
                ? 'Previous Shift Logs History'
                : "Today's Shift Operations Dashboard"}
            </h2>
            <p className="text-xs text-gray-300 mt-1">
              {isPreviousView ? (
                'Historical shift log records and past target outcomes for your department'
              ) : (
                <>
                  {new Date().toLocaleDateString(undefined, {
                    weekday: 'long',
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric',
                  })}
                </>
              )}
            </p>
          </div>

          {!isPreviousView && (
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="action"
                size="md"
                icon={allThreeTodayShiftsLogged ? CheckCircle2 : Plus}
                disabled={allThreeTodayShiftsLogged}
                onClick={() => {
                  setEditingLog(null);
                  setIsFormOpen(true);
                }}
                className="w-full sm:w-auto shadow-md"
              >
                {allThreeTodayShiftsLogged
                  ? 'All 3 Shifts Logged Today'
                  : 'Register New Shift Log'}
              </Button>
            </div>
          )}
        </div>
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

      {/* Today's Shift Logs Section — Fixed 3 Cards (First A, Second B, Third C) */}
      {!isPreviousView && (
        <TodayShiftLogsSection onLogUpdated={fetchLogs} refreshTrigger={refreshKey} />
      )}

      {/* Filters Card — ONLY shown in Previous Shift Logs view */}
      {isPreviousView && (
        <div className="card p-4">
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2.5 text-xs flex-1">
              <span className="font-semibold text-app-text flex items-center text-xs">
                <Filter className="w-3.5 h-3.5 mr-1 text-app-muted" />
                Filter Previous Logs:
              </span>

              <input
                type="date"
                max={todayDate}
                value={dateFilter}
                onChange={(e) => {
                  setDateFilter(e.target.value);
                  setPage(1);
                }}
                className="px-2.5 py-1.5 rounded-lg border border-app-border text-xs bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
              />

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

              {(dateFilter || shiftFilter || outcomeFilter) && (
                <button
                  type="button"
                  onClick={() => {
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

            <Button
              type="button"
              variant="secondary"
              size="sm"
              icon={RefreshCw}
              onClick={fetchLogs}
            >
              Refresh
            </Button>
          </div>
        </div>
      )}

      {/* Historical Logs Table Card — ONLY shown in Previous Shift Logs view */}
      {isPreviousView && (
        <div className="card overflow-hidden">
          <div className="px-6 py-4 border-b border-app-border bg-gray-50/50 flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <h3 className="font-bold text-sm text-app-text">
                Historical Shift Logs ({totalCount})
              </h3>
            </div>
            <span className="text-xs text-app-muted">
              Page {page} of {totalPages}
            </span>
          </div>

        {loading ? (
          <LoadingSpinner message="Loading department shift logs..." />
        ) : logs.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title={
                isPreviousView
                  ? 'No Previous Shift Logs Found'
                  : 'No Shift Logs Recorded Today'
              }
              description={
                isPreviousView
                  ? 'No historical shift logs match your selected filter criteria for this department.'
                  : "No shift logs have been registered for today yet. Register a new shift log to begin recording today's operations."
              }
              action={
                !isPreviousView ? (
                  <Button
                    variant="primary"
                    size="sm"
                    icon={Plus}
                    onClick={() => {
                      setEditingLog(null);
                      setIsFormOpen(true);
                    }}
                  >
                    Register New Shift Log
                  </Button>
                ) : null
              }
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
                  <th className="py-3 px-4 font-semibold">Logged By</th>
                  <th className="py-3 px-4 font-semibold">KPIs</th>
                  <th className="py-3 px-4 font-semibold">Target Outcome</th>
                  <th className="py-3 px-4 font-semibold">Acknowledge</th>
                  <th className="py-3 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-app-border text-app-text">
                {logs.map((log) => {
                  const isAcknowledged =
                    log.handover_status === 'acknowledged' ||
                    !!log.acknowledged_by_name;
                  const canEdit = !isAcknowledged;

                  return (
                    <tr
                      key={log.id}
                      className="hover:bg-gray-50/80 transition-colors"
                    >
                      <td className="py-3 px-4 font-mono font-bold text-primary whitespace-nowrap">
                        {log.log_id || `#${log.id}`}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap font-medium text-app-text">
                        {log.sub_department_name || log.department_name}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        {log.shift_date}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <ShiftBadge shift={log.shift_type} />
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap font-medium">
                        {log.supervisor_name}
                      </td>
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
                          <div className="text-app-muted text-[11px] font-mono">
                            Target: {log.target_value} | Actual: {log.actual_value}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <OutcomeBadge outcome={log.target_outcome} />
                      </td>

                      {/* ACKNOWLEDGE COLUMN */}
                      <td className="py-3 px-4 whitespace-nowrap">
                        {isAcknowledged ? (
                          <div className="inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-semibold bg-green-50 text-primary border border-green-200">
                            <CheckCircle2 className="w-3.5 h-3.5 mr-1.5 text-action shrink-0" />
                            <span>
                              {log.acknowledged_by_name ||
                                log.acknowledge_to_name ||
                                'Acknowledged'}
                            </span>
                          </div>
                        ) : (
                          <div>
                            <span className="inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                              <Clock className="w-3.5 h-3.5 mr-1.5 text-accent shrink-0" />
                              Pending Acknowledge
                            </span>
                            {log.acknowledge_to_name && (
                              <div className="text-[10px] text-app-muted mt-0.5 pl-1">
                                Assigned to:{' '}
                                <span className="font-semibold text-app-text">
                                  {log.acknowledge_to_name}
                                </span>
                              </div>
                            )}
                          </div>
                        )}
                      </td>

                      <td className="py-3 px-4 text-right whitespace-nowrap">
                        <div className="inline-flex items-center space-x-1.5">
                          <button
                            type="button"
                            disabled={emailingLogId === log.id}
                            onClick={() => handleEmailLog(log.id)}
                            className="p-1.5 rounded-lg text-primary hover:bg-cyan-50 transition-colors disabled:opacity-50"
                            title="Download Bosch EML for Outlook"
                          >
                            <Mail className="w-4 h-4 text-cyan-600" />
                          </button>

                          <button
                            type="button"
                            onClick={() => handleOpenDetail(log.id)}
                            className="p-1.5 rounded-lg text-primary hover:bg-green-50 transition-colors"
                            title="View Log & Mark as Acknowledge"
                          >
                            <Eye className="w-4 h-4" />
                          </button>

                          {canEdit && (
                            <button
                              type="button"
                              onClick={() => handleOpenEdit(log)}
                              className="p-1.5 rounded-lg text-app-muted hover:text-accent hover:bg-orange-50 transition-colors"
                              title="Edit Shift Log / KPIs"
                            >
                              <Edit2 className="w-4 h-4" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination controls */}
        {isPreviousView && totalPages > 1 && (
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
            <span className="text-app-muted">
              Page {page} of {totalPages}
            </span>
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
      )}

      {/* Detail Modal */}
      <LogDetailModal
        isOpen={!!detailLogId}
        onClose={() => setDetailLogId(null)}
        log={detailLog}
        isAdmin={false}
        onAcknowledged={handleRefreshLogAndList}
      />

      {/* Create / Edit Form Modal */}
      <LogFormModal
        isOpen={isFormOpen}
        onClose={() => {
          setIsFormOpen(false);
          setEditingLog(null);
        }}
        onSuccess={handleRefreshAll}
        editLog={editingLog}
        assignedDeptId={user?.main_department_id || user?.department_id}
      />
    </div>
  );
}
