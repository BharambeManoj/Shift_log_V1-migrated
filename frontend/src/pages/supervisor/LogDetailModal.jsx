import React, { useState } from 'react';
import { Modal } from '../../components/common/Modal';
import { OutcomeBadge, ShiftBadge } from '../../components/common/Badge';
import { Button } from '../../components/common/Button';
import { api } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import {
  Calendar,
  Clock,
  User,
  AlertTriangle,
  MessageSquare,
  Send,
  CheckCircle2,
  Target,
  Mail,
  Building2,
  FolderTree,
} from 'lucide-react';

export function LogDetailModal({
  isOpen,
  onClose,
  log,
  isAdmin = false,
  onCommentAdded,
  onAcknowledged,
}) {
  const { user } = useAuth();
  const [commentText, setCommentText] = useState('');
  const [submittingComment, setSubmittingComment] = useState(false);
  const [commentError, setCommentError] = useState('');

  const [acknowledging, setAcknowledging] = useState(false);
  const [ackError, setAckError] = useState('');

  const [emailing, setEmailing] = useState(false);
  const [emailStatus, setEmailStatus] = useState('');

  if (!log) return null;

  const displayId = log.log_id || `#${log.id}`;

  const isAcknowledged =
    log.handover_status === 'acknowledged' || !!log.acknowledged_by_name;

  // STRICT RULE: Only the designated supervisor selected in "Acknowledge To" can click the button.
  const canLoggedSupervisorAcknowledge =
    !isAcknowledged &&
    !isAdmin &&
    user?.role === 'supervisor' &&
    (!log.acknowledge_to_supervisor_id || log.acknowledge_to_supervisor_id === user.id);

  const kpiList =
    Array.isArray(log.kpis) && log.kpis.length > 0
      ? log.kpis
      : Array.isArray(log.tasks) && log.tasks.length > 0
      ? log.tasks.map((t) => ({
          kpi_name: t.kpi_name || t.task_description || 'Operational Target',
          target_value: t.target_value ?? t.target_description,
          actual_value: t.actual_value ?? '—',
          measurement_direction: t.measurement_direction || 'higher_is_better',
          target_outcome: t.target_outcome,
          reason_not_achieved: t.reason_not_achieved,
          corrective_action: t.corrective_action || t.next_shift_instructions,
          responsible_person: t.responsible_person,
          target_completion_date: t.target_completion_date || 'Next Shift',
        }))
      : [
          {
            kpi_name: log.kpi_name || log.task_description || 'Operational Target',
            target_value: log.target_value ?? log.target_description,
            actual_value: log.actual_value ?? '—',
            measurement_direction: log.measurement_direction || 'higher_is_better',
            target_outcome: log.target_outcome,
            reason_not_achieved: log.reason_not_achieved,
            corrective_action: log.corrective_action || log.next_shift_instructions,
            responsible_person: log.responsible_person,
            target_completion_date: log.target_completion_date || 'Next Shift',
          },
        ];

  const handleMarkAsAcknowledge = async () => {
    setAcknowledging(true);
    setAckError('');
    try {
      await api.acknowledgeHandover(log.id, {
        notes: 'Marked as Acknowledged',
      });
      if (onAcknowledged) {
        await onAcknowledged(log.id);
      } else if (onCommentAdded) {
        await onCommentAdded(log.id);
      }
    } catch (err) {
      setAckError(err.message || 'Failed to mark shift log as acknowledged.');
    } finally {
      setAcknowledging(false);
    }
  };

  const handleEmailLog = async () => {
    setEmailing(true);
    setEmailStatus('');
    setAckError('');
    try {
      const res = await api.openEmailDraft(log.id);

      // Copy HTML template to clipboard as a companion convenience
      if (navigator.clipboard && window.ClipboardItem && res.html_body) {
        try {
          const htmlBlob = new Blob([res.html_body], { type: 'text/html' });
          const textBlob = new Blob([res.subject], { type: 'text/plain' });
          await navigator.clipboard.write([
            new window.ClipboardItem({
              'text/html': htmlBlob,
              'text/plain': textBlob,
            }),
          ]);
        } catch {
          // Ignore clipboard permission errors
        }
      }

      if (res.launched_in_outlook) {
        setEmailStatus('Shift log email composed directly in Desktop Outlook.');
      } else {
        setEmailStatus('Composing shift log email via mail client & formatted summary copied to clipboard.');
      }
    } catch (err) {
      setAckError(err.message || 'Failed to generate formatted email.');
    } finally {
      setEmailing(false);
    }
  };

  const handleAddComment = async (e) => {
    e.preventDefault();
    if (!commentText.trim()) return;

    setSubmittingComment(true);
    setCommentError('');
    try {
      await api.addAdminComment(log.id, commentText.trim());
      setCommentText('');
      if (onCommentAdded) onCommentAdded(log.id);
    } catch (err) {
      setCommentError(err.message || 'Failed to add comment.');
    } finally {
      setSubmittingComment(false);
    }
  };

  const deptTitle = log.sub_department_name
    ? `${log.sub_department_name}${log.main_department_name ? ` (${log.main_department_name})` : ''}`
    : log.department_name;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Shift Log ${displayId}`}
      subtitle={`${deptTitle} • ${log.shift_date}`}
      maxWidth="max-w-5xl"
    >
      <div className="space-y-6 text-xs">
        {ackError && (
          <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-status-error text-xs">
            {ackError}
          </div>
        )}

        {emailStatus && (
          <div className="p-3 rounded-lg bg-green-50 border border-green-200 text-primary font-medium text-xs flex items-center">
            <CheckCircle2 className="w-4 h-4 mr-1.5 text-action flex-shrink-0" />
            <span>{emailStatus}</span>
          </div>
        )}

        {/* Key Attributes Header Card */}
        <div className="p-4 bg-gray-50 rounded-xl border border-app-border space-y-4">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div>
              <div className="text-app-muted flex items-center mb-1">
                <Calendar className="w-3.5 h-3.5 mr-1 text-primary" />
                <span>Shift Date</span>
              </div>
              <div className="font-bold text-app-text">{log.shift_date}</div>
            </div>

            <div>
              <div className="text-app-muted flex items-center mb-1">
                <Clock className="w-3.5 h-3.5 mr-1 text-primary" />
                <span>Shift Period</span>
              </div>
              <ShiftBadge shift={log.shift_type} />
            </div>

            <div>
              <div className="text-app-muted flex items-center mb-1">
                <User className="w-3.5 h-3.5 mr-1 text-primary" />
                <span>Author Supervisor</span>
              </div>
              <div className="font-bold text-app-text">{log.supervisor_name}</div>
            </div>

            <div>
              <div className="text-app-muted flex items-center mb-1">
                <CheckCircle2 className="w-3.5 h-3.5 mr-1 text-primary" />
                <span>Acknowledge Status</span>
              </div>
              {isAcknowledged ? (
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-green-50 text-primary border border-green-200">
                  <CheckCircle2 className="w-3 h-3 mr-1 text-action" />
                  Acknowledged (Locked)
                </span>
              ) : (
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                  <Clock className="w-3 h-3 mr-1 text-accent" />
                  Pending Acknowledge
                </span>
              )}
            </div>
          </div>

          {/* Department Information Row */}
          <div className="pt-3 border-t border-gray-200/80 flex flex-wrap items-center gap-6">
            {log.main_department_name && (
              <div>
                <div className="text-app-muted flex items-center mb-0.5">
                  <Building2 className="w-3.5 h-3.5 mr-1 text-primary" />
                  <span>Main Department</span>
                </div>
                <div className="font-bold text-app-text">{log.main_department_name}</div>
              </div>
            )}
            <div>
              <div className="text-app-muted flex items-center mb-0.5">
                <FolderTree className="w-3.5 h-3.5 mr-1 text-primary" />
                <span>Sub-Department</span>
              </div>
              <div className="font-bold text-app-text">{log.sub_department_name || log.department_name}</div>
            </div>
          </div>

          {/* Acknowledge To + Mark as Acknowledge Button Row */}
          <div className="pt-3 border-t border-gray-200/80 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-6">
              <div>
                <div className="text-app-muted flex items-center mb-0.5">
                  <User className="w-3.5 h-3.5 mr-1 text-accent" />
                  <span>Acknowledge To</span>
                </div>
                <div className="font-bold text-app-text">
                  {log.acknowledge_to_name || 'Designated Shift Team'}
                </div>
              </div>

              {isAcknowledged && (
                <div>
                  <div className="text-app-muted flex items-center mb-0.5">
                    <CheckCircle2 className="w-3.5 h-3.5 mr-1 text-action" />
                    <span>Acknowledged By</span>
                  </div>
                  <div className="font-bold text-primary">
                    {log.acknowledged_by_name || log.acknowledge_to_name}
                    {log.acknowledged_at && (
                      <span className="font-normal text-app-muted ml-1.5 text-[11px]">
                        ({new Date(log.acknowledged_at).toLocaleString()})
                      </span>
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Mark as Acknowledge Button */}
            <div>
              {!isAcknowledged ? (
                canLoggedSupervisorAcknowledge ? (
                  <Button
                    type="button"
                    variant="action"
                    size="sm"
                    icon={CheckCircle2}
                    loading={acknowledging}
                    onClick={handleMarkAsAcknowledge}
                    className="shadow-sm"
                  >
                    Mark as Acknowledge
                  </Button>
                ) : (
                  log.acknowledge_to_name && (
                    <div className="text-[11px] text-amber-600 font-medium italic">
                      Waiting for {log.acknowledge_to_name} to acknowledge
                    </div>
                  )
                )
              ) : (
                <div className="inline-flex items-center px-3 py-1.5 rounded-lg bg-green-50 border border-green-200 text-primary font-semibold text-xs">
                  <CheckCircle2 className="w-4 h-4 mr-1.5 text-action" />
                  <span>
                    Acknowledged by {log.acknowledged_by_name || log.acknowledge_to_name}
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Overall Shift Target Outcome Pill */}
        <div className="flex items-center justify-between p-3 rounded-lg border border-app-border bg-white shadow-sm">
          <span className="font-semibold text-app-text">
            Overall Shift Outcome ({kpiList.length} KPI{kpiList.length > 1 ? 's' : ''}):
          </span>
          <OutcomeBadge outcome={log.target_outcome} />
        </div>

        {/* All KPIs in this Shift Log */}
        <div className="space-y-3">
          <div className="flex items-center space-x-2 text-xs font-bold uppercase tracking-wider text-app-muted">
            <Target className="w-4 h-4 text-primary" />
            <span>Recorded Shift KPIs ({kpiList.length})</span>
          </div>

          {kpiList.map((kpi, idx) => (
            <div
              key={kpi.id || idx}
              className="p-4 rounded-xl border border-app-border bg-white space-y-3 shadow-sm"
            >
              <div className="flex items-center justify-between border-b border-gray-100 pb-2">
                <div className="flex items-center space-x-2">
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-primary/10 text-primary">
                    KPI #{idx + 1}
                  </span>
                  <span className="font-bold text-sm text-app-text">{kpi.kpi_name}</span>
                </div>
                <OutcomeBadge outcome={kpi.target_outcome} />
              </div>

              {/* KPI Metrics */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 p-3 bg-gray-50 rounded-lg">
                <div>
                  <span className="text-[11px] uppercase tracking-wider text-app-muted block font-semibold">
                    Target
                  </span>
                  <span className="text-sm font-mono font-bold text-app-text">{kpi.target_value}</span>
                </div>
                <div>
                  <span className="text-[11px] uppercase tracking-wider text-app-muted block font-semibold">
                    Actual
                  </span>
                  <span className="text-sm font-mono font-bold text-app-text">{kpi.actual_value}</span>
                </div>
                <div>
                  <span className="text-[11px] uppercase tracking-wider text-app-muted block font-semibold">
                    Measurement Direction
                  </span>
                  <span className="text-xs font-medium text-app-text">
                    {kpi.measurement_direction === 'lower_is_better'
                      ? 'Lower Is Better (≤ Target)'
                      : 'Higher Is Better (≥ Target)'}
                  </span>
                </div>
              </div>

              {/* Conditional Failure Details */}
              {kpi.target_outcome === 'not_achieved' && (
                <div className="p-3 rounded-lg bg-orange-50/70 border border-orange-200 space-y-2">
                  <div className="flex items-center text-accent font-bold text-xs">
                    <AlertTriangle className="w-3.5 h-3.5 mr-1.5" />
                    <span>Non-Achievement Action Plan</span>
                  </div>
                  <div>
                    <span className="font-semibold text-gray-700">Reason for Not Achievement: </span>
                    <span className="text-app-text">{kpi.reason_not_achieved}</span>
                  </div>
                  <div>
                    <span className="font-semibold text-gray-700">Corrective Action: </span>
                    <span className="text-app-text">{kpi.corrective_action}</span>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                    <div className="p-2 bg-white rounded border border-orange-200">
                      <span className="font-semibold text-gray-700 block text-[11px]">
                        Responsible Person:
                      </span>
                      <span className="font-medium text-app-text">{kpi.responsible_person}</span>
                    </div>
                    <div className="p-2 bg-white rounded border border-orange-200">
                      <span className="font-semibold text-gray-700 block text-[11px]">
                        Target Completion Date:
                      </span>
                      <span className="font-medium text-app-text">{kpi.target_completion_date}</span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Overall Shift Briefing Summary */}
        <div className="p-4 rounded-xl border border-app-border bg-white">
          <h4 className="font-bold text-app-text text-xs uppercase tracking-wider text-app-muted mb-1.5">
            Shift Briefing &amp; Operational Summary
          </h4>
          <p className="text-app-text whitespace-pre-wrap leading-relaxed">
            {log.briefing_summary}
          </p>
        </div>

        {/* Administrative Comments */}
        <div className="p-4 rounded-xl bg-gray-50 border border-app-border space-y-3">
          <div className="flex items-center text-app-text font-bold text-xs">
            <MessageSquare className="w-4 h-4 mr-1.5 text-primary" />
            <span>
              Administrative Guidance &amp; Feedback ({log.comments?.length || 0})
            </span>
          </div>

          {log.comments && log.comments.length > 0 ? (
            <div className="space-y-2">
              {log.comments.map((comment) => (
                <div
                  key={comment.id}
                  className="p-3 rounded-lg bg-white border border-app-border"
                >
                  <div className="flex items-center justify-between text-[11px] text-app-muted mb-1">
                    <span className="font-bold text-app-text">
                      {comment.admin_name} ({comment.admin_username})
                    </span>
                    <span>{new Date(comment.created_at).toLocaleString()}</span>
                  </div>
                  <p className="text-app-text leading-relaxed">{comment.comment_text}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-app-muted text-[11px] italic">
              No administrative comments attached to this record.
            </p>
          )}

          {isAdmin && (
            <form onSubmit={handleAddComment} className="pt-2 border-t border-app-border">
              {commentError && (
                <div className="text-xs text-status-error mb-2">{commentError}</div>
              )}
              <div className="flex gap-2">
                <input
                  type="text"
                  required
                  value={commentText}
                  onChange={(e) => setCommentText(e.target.value)}
                  placeholder="Add administrative feedback or direction..."
                  className="flex-1 px-3 py-1.5 text-xs rounded-lg border border-app-border bg-white focus:outline-none focus:ring-2 focus:ring-primary"
                />
                <Button
                  type="submit"
                  variant="primary"
                  size="sm"
                  loading={submittingComment}
                  icon={Send}
                >
                  Post
                </Button>
              </div>
            </form>
          )}
        </div>

        {/* Footer with Close and Email Buttons */}
        <div className="flex justify-end items-center gap-2 pt-2">
          <Button
            type="button"
            variant="action"
            size="md"
            icon={Mail}
            loading={emailing}
            onClick={handleEmailLog}
            className="shadow-sm"
          >
            Email Log
          </Button>
          <Button type="button" variant="secondary" size="md" onClick={onClose}>
            Close
          </Button>
        </div>
      </div>
    </Modal>
  );
}
