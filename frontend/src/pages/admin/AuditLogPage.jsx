import React, { useState, useEffect, useCallback } from 'react';
import { api } from '../../services/api';
import { Button } from '../../components/common/Button';
import { Modal } from '../../components/common/Modal';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { EmptyState } from '../../components/common/EmptyState';
import {
  History,
  ShieldAlert,
  Filter,
  Eye,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  Code2,
} from 'lucide-react';

export function AuditLogPage() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(1);
  const [entityFilter, setEntityFilter] = useState('');

  // Inspection modal state
  const [selectedAudit, setSelectedAudit] = useState(null);

  const fetchAuditLogs = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getAuditLogs({
        entity_type: entityFilter || undefined,
        page,
        page_size: 25,
      });
      setLogs(res.items);
      setTotalCount(res.total);
    } catch {
      setLogs([]);
    } finally {
      setLoading(false);
    }
  }, [entityFilter, page]);

  useEffect(() => {
    fetchAuditLogs();
  }, [fetchAuditLogs]);

  const getActionBadge = (action) => {
    const colors = {
      CREATE: 'bg-green-100 text-primary border-green-200',
      UPDATE: 'bg-blue-100 text-blue-800 border-blue-200',
      DEACTIVATE: 'bg-red-100 text-red-800 border-red-200',
      ACTIVATE: 'bg-emerald-100 text-emerald-800 border-emerald-200',
      ACKNOWLEDGE: 'bg-indigo-100 text-indigo-800 border-indigo-200',
      LOGIN: 'bg-gray-100 text-gray-800 border-gray-200',
      LOGOUT: 'bg-gray-100 text-gray-600 border-gray-200',
      COMMENT: 'bg-purple-100 text-purple-800 border-purple-200',
    };
    return (
      <span className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-bold border ${colors[action] || 'bg-gray-100'}`}>
        {action}
      </span>
    );
  };

  const totalPages = Math.ceil(totalCount / 25) || 1;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-app-text tracking-tight">Compliance & Audit Trail Ledger</h2>
          <p className="text-xs text-app-muted mt-0.5">
            Immutable log of record creations, supervisor modifications, handovers, and security events.
          </p>
        </div>

        <Button
          type="button"
          variant="secondary"
          size="sm"
          icon={RefreshCw}
          onClick={fetchAuditLogs}
        >
          Refresh Ledger
        </Button>
      </div>

      {/* Filter Bar */}
      <div className="card p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3 text-xs">
            <span className="font-semibold text-app-text flex items-center">
              <Filter className="w-3.5 h-3.5 mr-1 text-app-muted" />
              Filter by Entity:
            </span>
            <select
              value={entityFilter}
              onChange={(e) => {
                setEntityFilter(e.target.value);
                setPage(1);
              }}
              className="px-3 py-1.5 rounded-lg border border-app-border text-xs bg-white text-app-text focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="">All Audit Entities</option>
              <option value="shift_log">Shift Logs</option>
              <option value="handover">Handover Continuity</option>
              <option value="user">User Accounts</option>
              <option value="comment">Administrative Comments</option>
              <option value="auth">Authentication Events</option>
            </select>
          </div>

          <span className="text-xs text-app-muted">Total Events Recorded: {totalCount}</span>
        </div>
      </div>

      {/* Audit Table */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-app-border bg-gray-50/50 flex items-center justify-between">
          <h3 className="font-bold text-sm text-app-text">System Audit Records</h3>
          <span className="text-xs text-app-muted">Page {page} of {totalPages}</span>
        </div>

        {loading ? (
          <LoadingSpinner message="Querying immutable audit logs..." />
        ) : logs.length === 0 ? (
          <div className="p-8">
            <EmptyState
              title="No Audit Records Found"
              description="No audit events match your active filters."
              icon={History}
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-gray-50 text-app-muted border-b border-app-border uppercase tracking-wider text-[11px]">
                  <th className="py-3 px-4 font-semibold">Event ID</th>
                  <th className="py-3 px-4 font-semibold">Action</th>
                  <th className="py-3 px-4 font-semibold">Target Entity</th>
                  <th className="py-3 px-4 font-semibold">Entity ID</th>
                  <th className="py-3 px-4 font-semibold">Actor Username</th>
                  <th className="py-3 px-4 font-semibold">IP Address</th>
                  <th className="py-3 px-4 font-semibold">Timestamp (UTC)</th>
                  <th className="py-3 px-4 font-semibold text-right">State Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-app-border text-app-text">
                {logs.map((item) => (
                  <tr key={item.id} className="hover:bg-gray-50/80 transition-colors">
                    <td className="py-3 px-4 font-mono font-bold text-primary">#{item.id}</td>
                    <td className="py-3 px-4 whitespace-nowrap">{getActionBadge(item.action)}</td>
                    <td className="py-3 px-4 uppercase tracking-wider text-[10px] font-semibold text-app-muted">
                      {item.entity_type}
                    </td>
                    <td className="py-3 px-4 font-mono">#{item.entity_id}</td>
                    <td className="py-3 px-4 font-medium">{item.actor_username}</td>
                    <td className="py-3 px-4 font-mono text-app-muted text-[11px]">{item.ip_address || '-'}</td>
                    <td className="py-3 px-4 whitespace-nowrap text-app-muted">{item.timestamp}</td>
                    <td className="py-3 px-4 text-right whitespace-nowrap">
                      {(item.previous_state || item.new_state) ? (
                        <button
                          type="button"
                          onClick={() => setSelectedAudit(item)}
                          className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-lg text-primary hover:bg-green-50 text-xs font-semibold"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          <span>View Diff</span>
                        </button>
                      ) : (
                        <span className="text-gray-400 text-[11px] italic">None</span>
                      )}
                    </td>
                  </tr>
                ))}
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

      {/* State Inspection Modal */}
      <Modal
        isOpen={!!selectedAudit}
        onClose={() => setSelectedAudit(null)}
        title={`Audit Event #${selectedAudit?.id} - ${selectedAudit?.action}`}
        subtitle={`Actor: ${selectedAudit?.actor_username} &bull; Timestamp: ${selectedAudit?.timestamp}`}
        maxWidth="max-w-2xl"
      >
        <div className="space-y-4 text-xs">
          {selectedAudit?.previous_state && (
            <div>
              <h4 className="font-bold text-app-text mb-1 flex items-center">
                <Code2 className="w-3.5 h-3.5 mr-1 text-app-muted" />
                Previous State (Snapshot Before Action)
              </h4>
              <pre className="p-3 rounded-lg bg-gray-900 text-gray-100 font-mono text-[11px] overflow-x-auto whitespace-pre-wrap">
                {JSON.stringify(JSON.parse(selectedAudit.previous_state), null, 2)}
              </pre>
            </div>
          )}

          {selectedAudit?.new_state && (
            <div>
              <h4 className="font-bold text-app-text mb-1 flex items-center">
                <Code2 className="w-3.5 h-3.5 mr-1 text-action" />
                New State (Committed Post-Action)
              </h4>
              <pre className="p-3 rounded-lg bg-gray-900 text-gray-100 font-mono text-[11px] overflow-x-auto whitespace-pre-wrap">
                {JSON.stringify(JSON.parse(selectedAudit.new_state), null, 2)}
              </pre>
            </div>
          )}

          <div className="flex justify-end pt-2">
            <Button variant="secondary" size="md" onClick={() => setSelectedAudit(null)}>
              Close
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
